# topuse.py: aos-top --live's records of use: who uses what, since when, how much of which limit; from the kernels' answer and the agents' files.
"""A record is a dict: src (its SOURCES key: the tick), what (the thing used), who (a proc's root, or the name as the kernel gives it), state,
since (epoch seconds or None), used, max, unit ('' a count, 'B' bytes, 'tok'), warn (a lower max that only warns), note. who ALL is the
thing's own line, as its kernel sums it. told: what the kernels answered; Today: an llm kernel's use by day; Doing: the agents' own files.
Something new to see is one more function that gives records, and its row in SOURCES; no view changes."""
import calendar
import collections
import json
import os
import re
import time

import aos_req

ALL = 'all'
SOURCES = {'llm': 'calls at an llm kernel now, and who waits', 'slot': 'eca slots, and who waits',
           'day': 'use today of an llm kernel, where a limit counts it', 'box': 'memory of what runs in eca slots, and its limit', 'tool': 'tools and model calls going on now'}
NOW = ('tool', 'llm', 'slot')      # these say that someone is doing something now
ROUND = re.compile(r'(round|background|yielded): (?:\S+ )?(llm|tool .*?|hook .*?|.*?) since (\d{4}-\S+Z)(?: step \d+)?(.*)')
STEPS_TAIL = 256 * 1024      # bytes of an eca's steps file to read
NOTE = 160


def record(src, what, who, **more):
    return {'src': src, 'what': what, 'who': who, 'state': '', 'since': None, 'used': None, 'max': None, 'unit': '', 'warn': None, 'note': '', **more}


def epoch(text):
    try:
        return calendar.timegm(time.strptime(text[:19], '%Y-%m-%dT%H:%M:%S'))
    except ValueError:
        return None


# ----- the lines of eca and llm kernels in the answer of the top kernel -----
def told(answer):
    """-> (a line about the slots, the callers waiting for one, records). A line's thing is its kernel and what; the one of who null is its ALL
    record. A slot's memory is told on a line of its own, with the same number behind kernel, who and what in the series."""
    things, memory = collections.OrderedDict(), {}
    for d in answer:
        v = d['value']
        word, _, cli = v['what'].partition(' ')
        if word not in ('slot', 'call') and v.get('sum') != 'held':
            continue
        n = (json.loads(d['series']) + [None] * 4)[3]
        things.setdefault((v['kernel'], word, cli), []).append((n, v))
        if word == 'mem':
            memory[v['kernel'], n] = v.get('used')
    out, heads, callers = [], collections.OrderedDict(), set()
    for (kernel, word, cli), lines in things.items():
        what = os.path.basename(kernel) + ': ' + {'slot': f'{cli} slots'.strip(), 'call': 'calls now', 'mem': 'memory in slots'}[word]
        src, mine = {'slot': 'slot', 'call': 'llm', 'mem': 'box'}[word], [v for n, v in lines if v.get('who') is not None]
        if word == 'slot' and not cli:      # a limit over all CLIs: their holders are at each CLI's own line
            mine = [v for (k, w, c), some in things.items() if (k, w) == (kernel, word) and c for _, v in some if v.get('who') is not None]
        waiting = sum(v.get('state') == 'waiting' for v in mine)
        head = heads.setdefault(kernel, {'held': 0, 'max': '', 'waiting': 0, 'clis': ''}) if word != 'call' else None
        if word == 'slot' and cli:
            head['held'] += len(mine) - waiting
            head['waiting'] += waiting
            callers |= {os.path.realpath(v['who']) for v in mine if v.get('state') == 'waiting'}
        for n, v in lines:
            used, most, note = v.get('used'), v.get('max'), v.get('note') or ''
            if v.get('who') is None:
                state = f'{waiting} waiting' if word != 'mem' else 'not measured' if used is None else ''
                out.append(record(src, what, ALL, used=used, max=most, state=state, unit='B' if word == 'mem' else ''))
                if word == 'slot' and most is not None:
                    head['clis' if cli else 'max'] += f'; {cli} {used}/{most}' if cli else f'/{most}'
            else:
                out.append(record(src, what, v['who'], used=memory.get((kernel, n)) if word == 'slot' else used, state=v.get('state', ''), since=v.get('since'),
                                  unit='' if word == 'call' else 'B', note=note))
    return '  '.join(f"{h['held']}{h['max']} held, {h['waiting']} waiting{h['clis']}" for h in heads.values()), callers, out


# ----- what no kernel tells in that answer: today's use where a limit counts it -----
class Today:
    """An llm kernel's use today, by caller, beside its limits by day: `llm limit ls` and `llm tokens`, asked once in 30 s."""

    def __init__(self, wait):
        self.wait, self.kept = wait, {}

    def ask(self, kernel, *words):
        code, text = aos_req.capture(kernel, ['llm', *words], timeout=self.wait)
        return text.splitlines() if code == 0 else []

    def limits(self, kernel):
        """The rows of its limits.json that count by day."""
        for line in self.ask(kernel, 'limit', 'ls'):
            try:
                row = json.loads(line.partition('\t')[2])
            except ValueError:
                continue
            if isinstance(row, dict) and type(row.get('max')) in (int, float) and row.get('per') == 'day':
                yield row

    def records(self, kernel):
        if time.time() - self.kept.get(kernel, (0,))[0] > 30:
            self.kept[kernel] = time.time(), list(self.limits(kernel)), [x.split('\t') for x in self.ask(kernel, 'tokens')]
        _, limits, lines = self.kept[kernel]
        today = [p for p in lines if len(p) == 5 and p[0] != 'total' and all(x.isdigit() for x in p[2:])]
        out = []
        for cost, words, at in (('calls', 'calls today', 2), ('in', 'tokens in today', 3), ('out', 'tokens out today', 4)):
            for model in sorted({r.get('model') or '' for r in limits if r.get('cost') == cost}):
                rows = [r for r in limits if r.get('cost') == cost and (r.get('model') or '') == model]
                who = collections.Counter()
                for p in today:
                    if not model or p[0] == model:
                        who[p[1]] += int(p[at])
                unit = '' if cost == 'calls' else 'tok'
                total = record('day', f'{os.path.basename(kernel)}: {model + " " if model else ""}{words}', ALL, used=sum(who.values()), unit=unit)
                each = record('day', '', 'each')
                for r in rows:
                    if r.get('who') in (ALL, 'each'):
                        put_max(total if r['who'] == ALL else each, r)
                most = each['warn'] if each['max'] is None else each['max']
                total['note'] = '' if most is None else f'at most {most:,} each'
                out.append(total)
                for w, used in who.most_common():
                    one = record('day', total['what'], w, used=used, unit=unit, **{k: each[k] for k in ('max', 'warn')})
                    for r in rows:
                        if r.get('who') == w:
                            put_max(one, r)
                    out.append(one)
        return out


def put_max(at, row):
    """The max of row into a record: the lowest that stops, and apart from it the lowest that only warns."""
    key = 'warn' if row.get('then') == 'warn' else 'max'
    if at[key] is None or row['max'] < at[key]:
        at[key] = row['max']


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
            steps = self.read(os.path.join(who, 'eca', 'steps', 'events.jsonl'), self.steps, STEPS_TAIL) if row.get('eca_cli') or row.get('how') else None
            for s in steps or ():
                if s['actor'] or row['busy']:      # the main one's step is over when its turn is; a subagent works on
                    mine.append(record('tool', s['tool'], who, state='sub' if s['actor'] else 'main', since=s['at'], note=s['note']))
            for kind, phase, since, rest in self.read(os.path.join(who, 'agent', 'status'), self.status) or ():
                if kind == 'round' and phase == 'llm' and not mine:
                    told = 'tools not told' if row.get('eca_cli') and (steps is None or row.get('how') == 'turn') else ''
                    mine.append(record('tool', 'CLI turn' if row.get('eca_cli') else 'model call', who, state='main', since=since, note=told))
                elif kind == 'round' and phase != 'llm':
                    mine.append(record('tool', phase.removeprefix('tool '), who, state='main', since=since))
                elif kind == 'background':
                    mine.append(record('tool', 'background', who, state='back', since=since, note=rest))
            out += mine
        return out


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
