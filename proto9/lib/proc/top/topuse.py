# topuse.py: aos-top --live's records of use: who uses what, since when, how much of which limit; one function for each source of them.
"""A record is a dict: src (its SOURCES key: the tick), what (the thing used), who (a proc's root, or the name as the kernel gives it), state,
since (epoch seconds or None), used, max, unit ('' a count, 'B' bytes, 'tok'), then (what comes at max), warn (a lower max that only
warns), note. who ALL is the thing's own line, as its kernel sums it; without one the thing has no limit for everyone together.
Something new to see is one more function that gives records, called in Sources, and its row in SOURCES; no view changes."""
import calendar
import collections
import json
import os
import re
import time

import aos_cgcap
import aos_req

ALL = 'all'
SOURCES = {'llm': 'calls at an llm kernel now, and who waits', 'slot': 'eca slots, and who waits',
           'day': 'use today of an llm kernel, where a limit counts it', 'box': 'memory and CPU of what runs under a cap', 'tool': 'tools and model calls going on now'}
NOW = ('tool', 'llm', 'slot')      # these say that someone is doing something now
ROUND = re.compile(r'(round|background|yielded): (?:\S+ )?(llm|tool .*?|hook .*?|.*?) since (\d{4}-\S+Z)(?: step \d+)?(.*)')
STEPS_TAIL = 256 * 1024      # bytes of an eca's steps file to read
NOTE = 160


def record(src, what, who, **more):
    return {'src': src, 'what': what, 'who': who, 'state': '', 'since': None, 'used': None, 'max': None, 'unit': '', 'then': '', 'warn': None, 'note': '', **more}


def epoch(text):
    try:
        return calendar.timegm(time.strptime(text[:19], '%Y-%m-%dT%H:%M:%S'))
    except ValueError:
        return None


def ask(kernel, words, wait):
    """The lines a kernel answers, or None."""
    code, text = aos_req.capture(kernel, words, timeout=wait)
    return text.splitlines() if code == 0 else None


# ----- the limits of a kernel (its limits.json as "limit ls" gives it) -----
def limits(kernel, domain, wait):
    out = []
    for line in ask(kernel, [domain, 'limit', 'ls'], wait) or ():
        try:
            row = json.loads(line.partition('\t')[2])
        except ValueError:
            continue
        if isinstance(row, dict) and type(row.get('max')) in (int, float) and isinstance(row.get('cost'), str):
            out.append(row)
    return out


def put_max(at, row):
    """The max of row into the records of one thing: the lowest that stops, and apart from it the lowest that only warns."""
    key = 'warn' if row.get('then') == 'warn' else 'max'
    if at[key] is None or row['max'] < at[key]:
        at[key] = row['max']
        if key == 'max':
            at['then'] = str(row.get('then', ''))


def held(src, name, words, calls, rows, kind, first):
    """Records of what is held now. calls: records by who holds or waits, each with 'kind' (the CLI or the model); rows: the kernel's limits;
    kind: the limit's key for it. first: the first line of the queue, which has the limit for all when no row says it. One thing for each
    limit with a kind of its own, one for the rest."""
    now = [r for r in rows if r['cost'] == 'running']
    most = re.match(r'running \d+/(\d+) ', first)
    if most and not now:
        now = [{'cost': 'running', 'who': ALL, 'max': int(most[1]), 'then': 'wait'}]
    kinds = {r[kind] for r in now if r.get(kind)}
    things = collections.OrderedDict((k, []) for k in [*sorted(kinds), None])
    for c in calls:
        things[c['kind'] if c['kind'] in kinds else None].append(c)
    out = []
    for k, mine in things.items():
        limit = [r for r in now if r.get(kind) == k]
        if k is None and not mine and not limit and kinds:
            continue
        total = record(src, f'{name}: {k + " " if k else ""}{words}', ALL, used=sum(c['state'] != 'waiting' for c in mine), state=f"{sum(c['state'] == 'waiting' for c in mine)} waiting")
        for r in limit:
            if r.get('who') == ALL:
                put_max(total, r)
        out.append(total)
        for c in mine:
            c = {**c, 'what': total['what']}
            for r in limit:
                if r.get('who') in ('each', c['who']):
                    put_max(c, r)
            out.append(c)
    return out


# ----- the sources -----
def slots(kernel, name, wait):
    """An eca kernel: -> (its first line, records, the callers waiting). A slot's holder is named by the kernel."""
    lines = ask(kernel, ['eca-kernel', 'queue'], wait)
    if not lines:
        return '', [record('slot', f'{name}: slots', ALL, state='no reply')], set()
    now, calls, memory = time.time(), [], 0
    for line in lines[1:]:
        p = line.split('\t')
        if len(p) == 8 and p[1] in ('held', 'orphan', 'waiting') and p[2].isdigit():
            mem = int(p[6]) if p[6].isdigit() else None
            memory += mem or 0
            calls.append({**record('slot', '', p[5], state=p[1], since=now - int(p[2]), used=mem, unit='B', note=p[4]), 'kind': p[3]})
    rows = limits(kernel, 'eca-kernel', wait)
    out = held('slot', name, 'slots', calls, rows, 'cli', lines[0])
    for r in rows:
        if r['cost'] == 'mem' and r.get('who') == ALL:
            total = record('box', f'{name}: memory of all slots', ALL, used=memory, unit='B')
            put_max(total, r)
            out.append(total)
    return lines[0], out, {os.path.realpath(c['who']) for c in calls if c['state'] == 'waiting'}


def calls(kernel, name, wait, kept):
    """An llm kernel's calls now, and today's use where a limit counts it. Who is the name the caller gave itself. kept: limits and today's
    totals, asked once in 30 s."""
    lines = ask(kernel, ['llm', 'queue'], wait)
    if not lines:
        return [record('llm', f'{name}: calls now', ALL, state='no reply')]
    now, mine = time.time(), []
    for line in lines[1:]:
        p = line.split('\t')
        if len(p) == 7 and p[2].isdigit():
            mine.append({**record('llm', '', p[4], state=p[1], since=now - int(p[2]), used=1, note=p[3]), 'kind': p[3]})
    if now - kept.get('at', 0) > 30:
        kept.update(at=now, rows=limits(kernel, 'llm', wait), today=ask(kernel, ['llm', 'tokens'], wait) or [])
    out = held('llm', name, 'calls now', mine, kept['rows'], 'model', lines[0])
    today = [p for p in (x.split('\t') for x in kept['today']) if len(p) == 5 and p[0] != 'total' and all(x.isdigit() for x in p[2:])]
    for cost, words, at in (('calls', 'calls today', 2), ('in', 'tokens in today', 3), ('out', 'tokens out today', 4)):
        for model in sorted({r.get('model') or '' for r in kept['rows'] if r['cost'] == cost and r.get('per') == 'day'}):
            rows = [r for r in kept['rows'] if r['cost'] == cost and r.get('per') == 'day' and (r.get('model') or '') == model]
            who = collections.Counter()
            for p in today:
                if not model or p[0] == model:
                    who[p[1]] += int(p[at])
            unit = '' if cost == 'calls' else 'tok'
            total = record('day', f'{name}: {model + " " if model else ""}{words}', ALL, used=sum(who.values()), unit=unit)
            each = record('day', '', 'each')
            for r in rows:
                if r.get('who') in (ALL, 'each'):
                    put_max(total if r['who'] == ALL else each, r)
            most = each['warn'] if each['max'] is None else each['max']
            total['note'] = '' if most is None else f'at most {most:,} each'
            out.append(total)
            for w, used in who.most_common():
                one = record('day', total['what'], w, used=used, unit=unit, **{k: each[k] for k in ('max', 'warn', 'then')})
                for r in rows:
                    if r.get('who') == w:
                        put_max(one, r)
                out.append(one)
    return out


def boxes(rows, scopes, last):
    """What runs under a cap of its own: the procs with a namespace list, and the scopes of the ecas' CLIs. last: CPU at the last look."""
    out, now = [], time.monotonic()
    for who, proc in [(r['path'], r.get('real_pid')) for r in rows if r.get('ns')]:
        folder = aos_cgcap.capped(f'/proc/{proc}/cgroup') if proc else None
        if folder:
            scopes = {**scopes, folder: who}
    for folder, who in scopes.items():
        got = {}
        for name in ('memory.max', 'memory.current', 'cpu.max', 'cpu.stat'):
            try:
                with open(os.path.join(folder, name), encoding='ascii') as fh:
                    got[name] = fh.read().split()
            except (OSError, ValueError):
                got[name] = ['']
        if got['memory.max'][0].isdigit() and got['memory.current'][0].isdigit():
            out.append(record('box', 'memory caps', who, used=int(got['memory.current'][0]), max=int(got['memory.max'][0]), unit='B', then='kill'))
        if len(got['cpu.max']) == 2 and got['cpu.max'][0].isdigit() and len(got['cpu.stat']) > 1:
            before, last[folder] = last.get(folder), (now, int(got['cpu.stat'][1]))
            used = (last[folder][1] - before[1]) / 1e6 / (now - before[0]) if before and now > before[0] else 0
            out.append(record('box', 'CPU caps (cores)', who, used=round(used, 1), max=int(got['cpu.max'][0]) / int(got['cpu.max'][1]), then='slow'))
    return out


class Doing:
    """What each agent does now: its round's phase (agent/status), and for an eca the CLI's steps not yet ended (eca/steps/events.jsonl)."""

    def __init__(self):
        self.kept = {}      # path of a file -> (its mtime and size, what was read out of it)

    def read(self, path, parse, tail=65536):
        try:
            st = os.stat(path)
            mark = st.st_mtime_ns, st.st_size
            if self.kept.get(path, (None,))[0] != mark:
                with open(path, 'rb') as fh:
                    fh.seek(max(0, st.st_size - tail))
                    self.kept[path] = mark, parse(fh.read(tail).decode('utf-8', 'replace').splitlines())
        except OSError:
            self.kept.pop(path, None)
            return None
        return self.kept[path][1]

    @staticmethod
    def status(lines):
        """-> [(phase, since, the rest)] of the lines after the first"""
        return [(m[1], m[2], epoch(m[3]), m[4].strip(' :')) for m in map(ROUND.match, lines[1:]) if m]

    @staticmethod
    def steps(lines):
        """The steps begun and not ended. A CLI that is cut off says no end: a step is taken as over when the same actor (the main one or a
        subagent) began another after it had ended one that began later, or when the conversation is another one."""
        begun, session = collections.OrderedDict(), None
        for line in lines:
            try:
                e = json.loads(line)
                key, actor = e['tool_use_id'], e.get('agent_id')
            except (ValueError, KeyError, TypeError):
                continue
            if e.get('session_id') != session:
                session = e.get('session_id')
                begun.clear()
            if e.get('hook') == 'PreToolUse':
                for k in [k for k, x in begun.items() if x['actor'] == actor and x.get('past')]:
                    del begun[k]
                given = e.get('tool_input') if isinstance(e.get('tool_input'), dict) else {}
                said = next((given[k] for k in ('description', 'file_path', 'command', 'pattern', 'query', 'url', 'prompt') if isinstance(given.get(k), str)), '')
                said = os.path.basename(said) if said and 'file_path' in given and said == given['file_path'] else said
                begun[key] = {'tool': str(e.get('tool_name')), 'at': e.get('at') if type(e.get('at')) in (int, float) else None, 'actor': actor, 'note': ' '.join(said[:NOTE].split())}
            elif key in begun:
                done = list(begun).index(key)
                for k in list(begun)[:done]:
                    begun[k]['past'] = begun[k].get('past') or begun[k]['actor'] == actor
                del begun[key]
        return list(begun.values())

    def records(self, rows):
        out = []
        for row in rows:
            if not row.get('agent') or row.get('status') != 'running':
                continue
            who, mine = row['path'], []
            steps = self.read(os.path.join(who, 'eca', 'steps', 'events.jsonl'), self.steps, STEPS_TAIL) if row.get('eca_cli') or row.get('slot') else None
            for s in steps or ():
                if s['actor'] or row['busy']:      # the main one's step is over when its turn is; a subagent works on
                    mine.append(record('tool', s['tool'], who, state='sub' if s['actor'] else 'main', since=s['at'], note=s['note']))
            for kind, phase, since, rest in self.read(os.path.join(who, 'agent', 'status'), self.status) or ():
                if kind == 'round' and phase == 'llm' and not mine:
                    told = 'tools not told' if row.get('eca_cli') and (steps is None or row['slot'].get('how') == 'turn') else ''
                    mine.append(record('tool', 'CLI turn' if row.get('eca_cli') else 'model call', who, state='main', since=since, note=told))
                elif kind == 'round' and phase != 'llm':
                    mine.append(record('tool', phase.removeprefix('tool '), who, state='main', since=since))
                elif kind == 'background':
                    mine.append(record('tool', 'background', who, state='back', since=since, note=rest))
            out += mine
        return out


class Sources:
    """The one place that knows where records come from. asked: what kernels answer (on the thread of topdata.Tree); seen: what is read
    from files, at each refresh. One answer of the top kernel could take the place of both."""

    def __init__(self, wait):
        self.wait, self.kept, self.doing, self.cpu = wait, {}, Doing(), {}

    def asked(self, eca_kernels, llm_kernels):
        """-> (the first lines of the slot queues, the callers waiting there, records)"""
        firsts, waiting, out = [], set(), []
        for kernel in eca_kernels:
            first, some, callers = slots(kernel, os.path.basename(kernel), self.wait)
            firsts += [first] if first else []
            waiting |= callers
            out += some
        for kernel in llm_kernels:
            out += calls(kernel, os.path.basename(kernel), self.wait, self.kept.setdefault(kernel, {}))
        return firsts, waiting, out

    def seen(self, rows, scopes, caps_too):
        return self.doing.records(rows) + (boxes(rows, scopes, self.cpu) if caps_too else [])


# ----- the views: a view only groups, filters and sorts the records -----
def group(records, by):
    """-> [(head, items)]. by 'resource': head is the thing's ALL record, or one made of its items' count; items are who uses it. by 'agent': head is the
    root of the proc, items what it uses. by 'kernel': the same for each kernel above it, the records of one thing below it summed."""
    groups = collections.OrderedDict()
    if by == 'resource':
        for r in records:
            what = r['what'] if r['src'] != 'tool' else 'tools and model calls now'
            head, items = groups.setdefault(what, [None, []])
            if r['who'] == ALL:
                groups[what][0] = r
            else:
                items.append(r)
        order = list(SOURCES)
        return [(head or record(items[0]['src'], what, ALL, state=f'{len(items)} now'), items)
                for what, (head, items) in sorted(groups.items(), key=lambda g: order.index((g[1][0] or g[1][1][0])['src']))]
    for r in records:
        if r['who'] == ALL:
            continue
        above, at = [r['who']] if by == 'agent' else [], r['who']
        while by == 'kernel' and '/kernel/procs/' in at:
            at = at.rpartition('/kernel/procs/')[0]
            above.append(at)
        for who in above:
            items = groups.setdefault(who, {})
            key = len(items) if by == 'agent' else r['what']
            if key not in items:
                items[key] = {**r, 'n': 1, 'max': r['max'] if by == 'agent' else None, 'warn': None if by == 'kernel' else r['warn']}
                continue
            one = items[key]
            one.update(n=one['n'] + 1, used=None if one['used'] is None else one['used'] + (r['used'] or 0), since=min((x for x in (one['since'], r['since']) if x), default=None))
    return [(who, list(items.values())) for who, items in groups.items()]
