# llmklimit.py: the llm kernel's limit table (D/limits.json, D = L/llm): its rows' check, judging one call, the queue's limit; the rest is aos_limit.LimitTable.
# "limits.json", "Judging", "Blocked by a limit", "A broken table lets nothing through" in aos-spec/impl/std/limit;
# "llm limit", "Readings of the llm kernel", "When the llm kernel judges" in aos-spec/llm/kernel/impl. No kernel class
# here: Limits takes the folder, callbacks for the calls being sent now, the call's words and the time. Used readings
# are llmkused.UsedMixin (the ledger files D/ledger/<UTC date>).
import json, os, time

from aos_limit import Broken, LimitTable, fmt, keys_why, num      # the table itself: aos-spec/impl/std/limit
from llmkused import UsedMixin

KIND = {'running': 'held', 'calls': 'used', 'in': 'used', 'out': 'used', 'sec': 'used', 'stdin': 'call'}
PER = {'held': ('now',), 'used': ('day', 'run', 'total'), 'call': ('call',)}
THEN = {'held': ('wait', 'refuse', 'warn'), 'used': ('refuse', 'warn'), 'call': ('refuse', 'warn')}
KNOWN = ('calls',)             # used readings whose increase by this call is known beforehand (it adds 1): judged including it
MORE = ('model',)              # ours, listed in aos-spec/llm/kernel/impl: count only that model's calls
HELP_ROWS = [('ls', 'list the limits: number TAB the limit as one JSON line'),
             ('set <number> <max>', 'change one limit\'s "max" in limits.json; counts from the next judged call')]


def row_why(row, models=None):
    """'' when one row is well formed, else why not (English)."""
    if why := keys_why(row, MORE):
        return why
    kind = KIND.get(row['cost']) if isinstance(row['cost'], str) else None
    if kind is None:
        return f'"cost" {json.dumps(row["cost"])} is not a reading measured here ({", ".join(KIND)})'
    if not isinstance(row['who'], str) or not row['who']:
        return '"who" must be "all", "each" or one name (as given with --from)'
    if row['per'] not in PER[kind]:
        return f'"per" {json.dumps(row["per"])} does not fit {row["cost"]} (a {kind} reading takes {" or ".join(PER[kind])})'
    if not num(row['max']) or row['max'] < 0:
        return '"max" must be a number, 0 or more'
    if row['cost'] == 'running' and row['max'] < 1:
        return '"max" of running must be at least 1 (to stop sending, use hold)'
    if row['then'] not in THEN[kind]:
        return f'"then" {json.dumps(row["then"])} does not fit {row["cost"]} (a {kind} reading takes {" or ".join(THEN[kind])})'
    if 'model' in row and not (isinstance(row['model'], str) and (models is None or row['model'] in models)):
        return f'"model" {json.dumps(row["model"])} is not a model of this llm kernel'
    return ''


def label(i, row):
    return f'limit {i} ({row["cost"]} {row["who"]} {row["per"]}' + (f' model {row["model"]}' if 'model' in row else '') + ')'


def next_day(now):      # the ISO time a "day" window ends: the next 00:00:00 UTC
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime((int(now) // 86400 + 1) * 86400))


class Verdict:
    """One call judged. action: 'pass' | 'wait' | 'refuse' | 'broken'. rc: 0 (pass), None (wait), 5 (refuse),
    1 (broken). line: for refuse and broken, the first stdout line ('' otherwise). hit: (number, row, used, max) of the
    limit named, or None. warns: the warn limits over, {their label: a line for the log} (one each)."""

    def __init__(self, action, line='', hit=None, warns=()):
        self.action, self.line, self.hit, self.warns = action, line, hit, dict(warns)
        self.rc = {'pass': 0, 'wait': None, 'refuse': 5, 'broken': 1}[action]


class Limits(UsedMixin, LimitTable):
    """The limit table of one llm domain folder D (L/llm): D/limits.json and the ledger D/ledger/.
    running(model, who) -> how many calls are being sent now, of that model (None: any) from that --from name
    (None: anyone); unbooked(model, who) -> those of them that are not in the ledger yet (None: running).
    started: when L last started (epoch seconds), the start of the "run" window. models: the names of
    L's models (a row naming another one makes the table broken); None = not checked."""
    NOT_OBJ = 'limit {i} is not a JSON object; fix the file by hand'
    RUN_ONE = 'the max of running is at least 1; to stop sending, use hold'

    def __init__(self, folder, running, started=None, models=None, unbooked=None):
        self.running, self.models, self.unbooked = running, models, unbooked or running
        self.started = time.time() if started is None else started
        self.run_t = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(self.started))
        super().__init__(folder)           # self.lock: limit set, and the ledger cache
        self.ledger_dir = os.path.join(folder, 'ledger')
        self.cache = {}                    # ledger file name -> {'ino', 'off', 'all': {(model, from): [calls, in, out, sec]}, 'run': {...}}

    def row_why(self, row):
        return row_why(row, self.models)

    def queue_limit(self, fallback):
        """-> (what "llm queue" prints after running N/, the table read well). N: the smallest max of the rows for running
        by everyone together (who all, no model, then wait or refuse), else fallback (the model list's "limit");
        fallback too when broken (then False: the head kept out by it tells that, llmkline.my_turn)."""
        try:
            rows = self.table()
        except Broken:
            return fallback, False
        ms = [r['max'] for r in rows if r['cost'] == 'running' and r['who'] == 'all' and 'model' not in r
              and r['then'] != 'warn']
        return (min(ms) if ms else fallback), True

    # ----- judging -----
    def judge(self, model, frm, stdin_size, now=None, rows=None):
        """One call: model (the one chosen), frm (--from, '-' when not given), stdin_size (bytes). -> Verdict.
        Used readings: what the ledger already holds (this call not in it), and for those in KNOWN also the calls
        being sent that are not in it yet and this one (under the same lock as the ledger writes, so none twice or missed); held: the calls being sent now plus this
        one; per call: this call. The first refusing limit over, in file order, is named; else wait; else pass.
        rows: a snapshot() (None: read now); now: the time (None: now)."""
        now = time.time() if now is None else now
        rows = self.snapshot() if rows is None else rows
        if isinstance(rows, Broken):
            return Verdict('broken', f'limit table broken, nothing passes until it is fixed: {rows}')
        hit, waits, warns = None, [], {}
        for i, row in enumerate(rows, 1):
            if ('model' in row and row['model'] != model) or row['who'] not in ('all', 'each', frm):
                continue
            who = None if row['who'] == 'all' else frm
            kind = KIND[row['cost']]
            used = (self.running(row.get('model'), who) + 1 if kind == 'held' else stdin_size if kind == 'call'
                    else self.used(row, who, now))
            if row['cost'] in KNOWN:
                used += self.unbooked(row.get('model'), who) + 1
            if used <= row['max']:
                continue
            if row['then'] == 'warn':
                warns[label(i, row)] = f'warn: {label(i, row)}: {fmt(used)} > max {fmt(row["max"])} (call from {frm}, model {model})'
            elif row['then'] == 'refuse' and hit is None:
                hit = (i, row, used, row['max'])
            elif row['then'] == 'wait':
                waits.append((i, row, used, row['max']))
        if hit:
            return Verdict('refuse', self.over_text(hit, now), hit, warns)
        if waits:
            return Verdict('wait', '', waits[0], warns)
        return Verdict('pass', '', None, warns)

    @staticmethod
    def over_text(hit, now):
        """The first stdout line of a refused call ("Blocked by a limit" in aos-spec/impl/std/limit)."""
        i, row, used, mx = hit
        s = f'over {label(i, row)}: used {fmt(used)}, max {fmt(mx)}'
        return s + (f', resets {next_day(now)}' if row['per'] == 'day' else '')
