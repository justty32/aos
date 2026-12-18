# llmklimit.py: the llm kernel's limit table (D/limits.json, D = L/llm): reading and checking it, the readings, judging one call, limit ls and limit set.
# "limits.json", "Judging", "Blocked by a limit", "A broken table lets nothing through" in aos-spec/impl/std/limit;
# "llm limit", "Readings of the llm kernel", "When the llm kernel judges" in aos-spec/llm/kernel/impl. No kernel class
# here: Limits takes the folder, a callback for the calls being sent now, the call's words and the time. Used readings
# come from the ledger files D/ledger/<UTC date> (llmksend.ledger), each read on from where it was read last.
import json, os, re, tempfile, threading, time

from llmkbase import num, to_num      # a finite number (not NaN, inf, nor an int too big for a float); a word as one

NAME = 'limits.json'
KIND = {'running': 'held', 'calls': 'used', 'in': 'used', 'out': 'used', 'sec': 'used', 'stdin': 'call'}
PER = {'held': ('now',), 'used': ('day', 'run', 'total'), 'call': ('call',)}
THEN = {'held': ('wait', 'refuse', 'warn'), 'used': ('refuse', 'warn'), 'call': ('refuse', 'warn')}
KEYS = ('cost', 'who', 'per', 'max', 'then')
MORE = ('model',)              # ours, listed in aos-spec/llm/kernel/impl: count only that model's calls
DAY_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
HELP_ROWS = [('ls', 'list the limits: number TAB the limit as one JSON line'),
             ('set <number> <max>', 'change one limit\'s "max" in limits.json; counts from the next judged call')]


class Broken(Exception):
    """limits.json cannot be used: every llm call answers 1 with this text until it is fixed."""


def fmt(v):
    """A number as the refusal line shows it: 1000213, 0.5 (never 1e+06)."""
    return str(int(v)) if float(v).is_integer() else repr(float(v))


def row_why(row, models=None):
    """'' when one row is well formed, else why not (English)."""
    if not isinstance(row, dict):
        return 'not a JSON object'
    extra = [k for k in row if k not in KEYS + MORE]
    missing = [k for k in KEYS if k not in row]
    if extra or missing:
        return (f'needs the keys {", ".join(KEYS)} (and may have {", ".join(MORE)})'
                + (f'; unknown: {", ".join(extra)}' if extra else '') + (f'; missing: {", ".join(missing)}' if missing else ''))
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


class Limits:
    """The limit table of one llm domain folder D (L/llm): D/limits.json and the ledger D/ledger/.
    running(model, who) -> how many calls are being sent now, of that model (None: any) from that --from name
    (None: anyone). started: when L last started (epoch seconds), the start of the "run" window. models: the names of
    L's models (a row naming another one makes the table broken); None = not checked."""

    def __init__(self, folder, running, started=None, models=None):
        self.running, self.models = running, models
        self.started = time.time() if started is None else started
        self.run_t = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(self.started))
        self.path = os.path.join(folder, NAME)
        self.ledger_dir = os.path.join(folder, 'ledger')
        self.lock = threading.Lock()       # limit set, and the ledger cache
        self.cache = {}                    # ledger file name -> {'ino', 'off', 'all': {(model, from): [calls, in, out, sec]}, 'run': {...}}

    # ----- the table -----
    def raw(self):
        """-> the parsed file (None when there is none); Broken when it is not JSON."""
        try:
            with open(self.path, encoding='utf-8') as fh:
                text = fh.read()
        except FileNotFoundError:
            return None
        except OSError as e:
            raise Broken(f'{self.path}: cannot read it ({e.strerror or e})')
        try:
            return json.loads(text, parse_constant=lambda c: float('nan'))
        except (ValueError, RecursionError) as e:
            raise Broken(f'{self.path}: not JSON ({e})')

    def table(self):
        """-> the limits in force, in file order ([] when there is no file); Broken with the file and the reason.
        Read again at every call: a change (limit set, or by hand) counts from the next judged call."""
        doc = self.raw()
        if doc is None:
            return []
        if not isinstance(doc, list):
            raise Broken(f'{self.path}: not a JSON array of limits')
        for i, row in enumerate(doc, 1):
            if why := row_why(row, self.models):
                raise Broken(f'{self.path}: limit {i}: {why}')
        return doc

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
    def snapshot(self):
        """-> one reading of the table (table()), or the Broken it raised: one choice among a call's models judges
        them all on it, so a file swapped between two of them is not half the old one and half the new."""
        try:
            return self.table()
        except Broken as e:
            return e

    def judge(self, model, frm, stdin_size, now=None, rows=None):
        """One call: model (the one chosen), frm (--from, '-' when not given), stdin_size (bytes). -> Verdict.
        Used readings: what the ledger already holds (this call not in it); held: the calls being sent now plus this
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

    # ----- the used readings, from the ledger -----
    def used(self, row, who, now):
        d = self.ledger_dir
        names = [time.strftime('%Y-%m-%d', time.gmtime(now))] if row['per'] == 'day' else \
            [n for n in (os.listdir(d) if os.path.isdir(d) else ()) if DAY_RE.match(n) and (row['per'] == 'total' or n >= self.run_t[:10])]
        k = {'calls': 0, 'in': 1, 'out': 2, 'sec': 3}[row['cost']]
        part = 'run' if row['per'] == 'run' else 'all'
        total = 0
        with self.lock:
            for n in names:
                for (m, f), v in self.sums(n)[part].items():
                    if ('model' not in row or m == row['model']) and (who is None or f == who):
                        total += v[k]
        return total

    def sums(self, name):
        """cv: self.lock. One ledger file's sums by (model, from), read on from where it was read last."""
        p = os.path.join(self.ledger_dir, name)
        try:
            st = os.stat(p)
        except OSError:
            self.cache.pop(name, None)
            return {'all': {}, 'run': {}}
        c = self.cache.get(name)
        if c is None or c['ino'] != st.st_ino or st.st_size < c['off']:
            c = self.cache[name] = {'ino': st.st_ino, 'off': 0, 'all': {}, 'run': {}}
        if st.st_size > c['off']:
            with open(p, 'rb') as fh:
                fh.seek(c['off'])
                data = fh.read(st.st_size - c['off'])
            end = data.rfind(b'\n') + 1          # a line still being written is read next time
            c['off'] += end
            for x in data[:end].splitlines():
                self.add_line(c, x)
        return c

    def add_line(self, c, x):
        try:
            d = json.loads(x)
        except ValueError:
            return
        ok = lambda v: v is None or (isinstance(v, int) and not isinstance(v, bool) and v >= 0)
        if not (isinstance(d, dict) and isinstance(d.get('model'), str) and isinstance(d.get('from'), str)
                and ok(d.get('in')) and ok(d.get('out'))):
            return                               # the lines llm tokens skips are skipped here too
        v = (1, d['in'] or 0, d['out'] or 0, d['sec'] if num(d.get('sec')) else 0)
        parts = ['all'] + (['run'] if isinstance(d.get('t'), str) and d['t'] >= self.run_t else [])
        for part in parts:
            k = (d['model'], d['from'])
            c[part][k] = [a + b for a, b in zip(c[part].get(k, (0, 0, 0, 0)), v)]

    # ----- limit ls, limit set -----
    def ls_text(self):
        """limit ls: one limit a line, its number TAB its JSON on one line. A broken table still answers: the rows as
        far as the file parses, then "(broken: <why>)". -> the text (exit 0)."""
        try:
            doc = self.raw()
        except Broken as e:
            return f'(broken: {e})\n'
        if doc is None:
            return ''
        s = ''.join(f'{i}\t{json.dumps(r, ensure_ascii=False)}\n' for i, r in enumerate(doc if isinstance(doc, list) else [], 1))
        try:
            self.table()
        except Broken as e:
            s += f'(broken: {e})\n'
        return s

    def set_max(self, number, value):
        """limit set <number> <max>: rewrite that row's "max" in limits.json (a temp file, then renamed over the real
        file; the other rows and keys as they parse, one row a line). -> (exit code, text): 0 and one line; 2 when
        number or max is not a number, or the max is not allowed for that row (running below 1); 1 when there is no
        such row or the file cannot be read or written. A table broken elsewhere is still rewritten, and says so."""
        if not (number.isdigit() and number.isascii() and int(number) >= 1):
            return 2, f'limit set: <number> is a limit\'s number from limit ls (1, 2, ...), not "{number}"\n'
        i = int(number)
        mx = to_num(value)
        if mx is None or mx < 0:
            return 2, f'limit set: <max> is a number, 0 or more, not "{value}"\n'
        with self.lock:
            try:
                doc = self.raw()
            except Broken as e:
                return 1, f'limit set: {e}; nothing changed\n'
            if not isinstance(doc, list) or not 1 <= i <= len(doc):
                n = len(doc) if isinstance(doc, list) else 0
                return 1, f'limit set: there is no limit {i} (the table has {n}); nothing changed\n'
            row = doc[i - 1]
            if not isinstance(row, dict):
                return 1, f'limit set: limit {i} is not a JSON object; fix the file by hand; nothing changed\n'
            if row.get('cost') == 'running' and mx < 1:
                return 2, 'limit set: the max of running is at least 1; to stop sending, use hold; nothing changed\n'
            old = row.get('max')
            row['max'] = mx
            try:
                write_atomic(self.path, '[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in doc) + '\n]\n')
            except OSError as e:
                return 1, f'limit set: cannot write {self.path} ({e.strerror or e}); nothing changed\n'
        s = f'limit {i} max {fmt(mx)} (was {json.dumps(old)})\n'
        try:
            self.table()
        except Broken as e:
            s += f'(still broken: {e})\n'
        return 0, s


def write_atomic(path, text):
    """Write the real file behind path (a link is followed and kept) through a temp file in its folder."""
    real = os.path.realpath(path)
    mode = os.stat(real).st_mode & 0o777 if os.path.exists(real) else 0o644
    fd, tmp = tempfile.mkstemp(prefix='.limits.', dir=os.path.dirname(real))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, real)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
