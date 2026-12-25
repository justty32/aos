# topdata.py: what aos-top --live shows, asked on a thread: one request to the top kernel, turned into the rows of the tree with their CPU and memory.
"""It only reads, and starts no process. The kernels tell who runs and what is used (aos_use.FORMAT; the top one passes on what those below it say).
What an agent does inside (busy, tokens, goal) is in its own files (procview.proc_facts). A top kernel that does not know the word runs old code:
then the rows are those of plain aos-top, without numbers. A number nobody told is None, never 0; 'short' names what a row's sum lacks."""
import collections
import json
import os
import threading
import time
from datetime import datetime

import aos_req
import aos_use
import procview
import topuse

TREE_EVERY = 5.0      # seconds between two looks at the tree: each kernel measures for each
SOON = 1.0            # seconds to the second look, which gives the first CPU numbers; also the least between two looks (key r held down)
ASK = 1.0             # seconds the top kernel has for its answer; we wait half as long again
RATE_SPAN = 300       # seconds the TOK/m column looks back
OLD = 'Restart this tree on the new version: it cannot tell CPU, memory, slots yet'
UNKNOWN_WORD = 2      # exit code of a kernel that does not know "readings"


def read(path, size=65536):
    try:
        with open(path, 'rb') as fh:
            return fh.read(size)
    except OSError:
        return b''


def seconds(stamp):
    return datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp()


def whole(parts):
    """The sum, or None when one of the parts is not known (or there is none)."""
    return None if not parts or None in parts else sum(parts)


class Tree(threading.Thread):
    """Asks for the rows every `delay` seconds; .got is the last answer, replaced whole."""

    def __init__(self, kernel, top, delay, wake):
        super().__init__(daemon=True)
        self.kernel, self.top, self.delay, self.wake = kernel, top, delay, wake
        self.got, self.now, self.seen, self.today, self.day_too = None, threading.Event(), {}, topuse.Today(top.WAIT), False
        self.last = {}      # series -> (epoch, at, spent) in the answer just before; empty after a look without one
        self.begun = 0      # when that answer was asked for

    def run(self):
        while True:
            self.now.clear()
            begun, first = time.monotonic(), not self.last
            try:
                self.got = self.look()
            except Exception as e:      # one bad look must not end the view
                self.got = self.kept(f'{type(e).__name__}: {e}')
            self.wake.set()
            least = min(self.delay, SOON)
            self.now.wait(least if first and self.last else self.delay)
            time.sleep(max(0, begun + least - time.monotonic()))

    def kept(self, error):
        """The last answer again, with the reason why there is no new one."""
        self.last = {}
        return {**(self.got or {'at': time.time(), 'rows': [], 'records': [], 'slots': ''}), 'error': error}

    def look(self):
        begun = time.time()
        code, text = aos_req.capture(self.kernel, ['readings', aos_use.FORMAT, '-t', f'{ASK:g}'], timeout=ASK * 1.5)
        if code == 0:
            answer = self.answer(text)
            (slots, waiting, records), rows, error = topuse.told(answer), self.rows(answer, begun), None
        else:
            error = OLD if code == UNKNOWN_WORD else f'{os.path.basename(self.kernel)}: ' + (text.strip().splitlines() or [f'exit {code}'])[-1].removeprefix('error: ')
            if code != UNKNOWN_WORD and self.got and not self.got['error']:
                return self.kept(error)
            self.last, slots, waiting, records, rows = {}, '', set(), [], self.plain_rows()
        held = {r['who']: r['note'] for r in records if r['src'] == 'slot' and r['state'] == 'held'}
        for row in rows:
            if row['kernel']:
                row.update(self.top.output_row(row, waiting, {}, None, True))
                row['how'] = held.get(row['path'])
            self.facts(row, begun)
        summed(rows)
        if self.day_too:
            for kernel in dict.fromkeys(d['value']['kernel'] for d in answer if d['value']['what'] == 'call') if code == 0 else ():
                records += self.today.records(kernel)
        return {'at': begun, 'rows': rows, 'records': records, 'slots': slots, 'error': error}

    def answer(self, text):
        """The lines as objects, the roots in them as seen from here: the tree may be looked at through a mount or a link."""
        out = [json.loads(x) for x in text.split('\n') if x]
        root = out[0]['value']['kernel']
        for value in (d['value'] for d in out) if root != self.kernel else ():
            for key in ('kernel', 'who'):
                if value.get(key) == root or str(value.get(key)).startswith(root + '/'):
                    value[key] = self.kernel + value[key][len(root):]
        return out

    def rows(self, answer, begun):
        """The rows, parent first: a proc line each, and below a kernel that was not heard a row that says why."""
        below, holes, cpu, mem, now = collections.defaultdict(list), {}, collections.defaultdict(list), collections.defaultdict(list), {}
        for d in answer:
            v = d['value']
            who, what = v.get('who'), v['what']
            if what == 'proc' and who != v['kernel']:
                below[v['kernel']].append(v)
            elif what == 'below':
                holes[who] = v['state'] + (f" ({v['note']})" if v.get('note') else '') + (': restart it on the new version' if v['state'] == 'not offered' else '')
            elif what == 'cpu' and 'sum' not in v:      # two for a shut-in kernel: its own, and what is around it
                epoch, at, spent = now[d['series']] = d['epoch'], seconds(d['at']), v.get('spent')
                old = self.last.get(d['series'], (None, 0, None))
                # `at` is when the line was written: a kernel that waited for a deaf one below measured before that, so our own clock counts too
                span = max(at - old[1], begun - self.begun)
                cpu[who].append((spent - old[2]) / 1e4 / span if old[0] == epoch and span > 0 and None not in (old[2], spent) else None)
            elif what == 'mem' and 'sum' not in v:
                mem[who].append(v.get('used'))
        self.last, self.begun = now, begun
        out, todo = [], [(self.kernel, None, 'running', 0)]
        while todo:
            path, kernel, status, depth = todo.pop()
            row = {'id': os.path.basename(path) or '/', 'path': path, 'kernel': kernel, 'depth': depth, 'status': status, **(procview.proc_facts(path) if kernel else {})}
            row.update(cpu=whole(cpu[path]), mem=whole(mem[path]), short={k for k, parts in (('cpu', cpu[path]), ('mem', mem[path])) if None in parts})
            row['is_kernel'] = not kernel or row.get('is_kernel') or path in below or path in holes
            out.append(row)
            if path in holes:
                out.append(hole(row, holes[path]))
            todo += [(v['who'], path, v.get('state', '-'), depth + 1) for v in reversed(below[path])]
        return out

    def plain_rows(self):
        """The rows by kernel ls, as aos-top gives them; nobody told their use."""
        errs, out = [], []
        listed = procview.walk(self.kernel, timeout=self.top.WAIT, errors=errs)
        for row in [{'id': os.path.basename(self.kernel) or '/', 'path': self.kernel, 'kernel': None, 'is_kernel': True, 'depth': -1, 'status': 'no reply' if errs else 'running'}, *listed]:
            out.append({**row, 'depth': row['depth'] + 1, 'cpu': None, 'mem': None, 'short': set()})
            if 'ls_error' in row:
                out.append(hole(out[-1], row['ls_error']))
        return out

    def facts(self, row, now):
        path = row['path']
        row['waits'] = row.get('waits', [])
        row['kinds'] = ['hole'] if row.get('hole') else [k for k, yes in (('kernel', row.get('is_kernel')), ('agent', row.get('agent'))) if yes] or ['proc']
        row['busy'] = bool(row.get('agent')) and row.get('status') == 'running' and (row['agent'] == 'busy' or bool(row.get('eca_busy')))
        try:
            mark = os.path.join(path, 'eca', 'busy') if row['agent'] == 'idle' and row['busy'] else os.path.join(path, 'agent', 'status')
            row['since_at'] = os.stat(mark).st_mtime
        except (OSError, KeyError):
            pass
        spent = row.get('spent') or {}
        known = not (spent.get('calls', 0) > 0 and spent.get('known') == 0)
        row['in'], row['out'] = (spent.get(k) if known else None for k in ('in', 'out'))
        if row['in'] is None and row['out'] is None:
            row['rate'] = None
            return
        past = self.seen.setdefault(path, collections.deque())
        past.append((now, (row['in'] or 0) + (row['out'] or 0)))
        while past[0][0] < now - RATE_SPAN:
            past.popleft()
        row['rate'] = max(0, past[-1][1] - past[0][1]) * 60 / RATE_SPAN      # a turn's tokens are booked all at once, when it ends


def hole(row, why):
    """The row below a kernel that did not tell what is below it."""
    return {'id': '!', 'path': os.path.join(row['path'], 'kernel', 'procs', '!'), 'kernel': None, 'depth': row['depth'] + 1, 'status': '-', 'cpu': None, 'mem': None,
            'short': {'agents'}, 'hole': f"{row['id']} does not tell what is below it: {why}"}


def summed(rows):
    """Each row's total: a kernel's is itself and every row below it. 'short' goes up with it."""
    above = []
    for row in rows:
        row['all'] = {k: row.get(k) for k in ('cpu', 'mem', 'in', 'out', 'rate')}
        row['all'].update(agents=int(bool(row.get('agent'))), busy=int(row['busy']), short=set(row['short']))
        del above[row['depth']:]
        for up in above:
            up['all']['short'] |= row['short']
            for k, v in row['all'].items():
                if v is not None and k != 'short':
                    up['all'][k] = (up['all'][k] or 0) + v
        above.append(row)


class Machine:
    """CPU, memory and load of the whole machine, for the two bars; no proc's."""

    def __init__(self):
        self.cpus, self.got = None, {}

    def look(self):
        f = [int(x) for x in read('/proc/stat').split(b'\n')[0].split()[1:9]]
        cpu = sum(f), f[3] + f[4]
        if self.cpus and cpu[0] > self.cpus[0]:
            self.got['cpu'] = 1 - (cpu[1] - self.cpus[1]) / (cpu[0] - self.cpus[0])
        self.cpus = cpu
        info = {k: int(v.split()[0]) * 1024 for k, _, v in (x.partition(b':') for x in read('/proc/meminfo').splitlines())}
        self.got.update(total=info[b'MemTotal'], used=info[b'MemTotal'] - info[b'MemAvailable'], load=os.getloadavg())
