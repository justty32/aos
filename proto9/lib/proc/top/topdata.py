# topdata.py: what aos-top --live shows: the rows of the tree, asked on a thread, and the CPU and memory of each from /proc and the eca scopes.
"""It only reads. The tree is what procview.walk gives (one kernel ls for each kernel) every TREE_EVERY seconds, with the questions of topuse.py to
each eca kernel and, while a view of records is on, to each llm kernel. CPU and memory are read at each refresh. No process is started.

Each process belongs to one row: that of its eca's scope, else of the nearest proc above it. A kernel's total is itself and all below it."""
import collections
import json
import os
import threading
import time

import procview
import topuse

TREE_EVERY = 5.0      # seconds between two looks at the tree
RATE_SPAN = 300       # seconds the TOK/m column looks back


def read(path, size=65536):
    try:
        with open(path, 'rb') as fh:
            return fh.read(size)
    except OSError:
        return b''


class Tree(threading.Thread):
    """Asks for the rows every TREE_EVERY seconds; .got is the last answer, replaced whole."""

    def __init__(self, kernel, top, eca_kernel, wake):
        super().__init__(daemon=True)
        self.kernel, self.top, self.eca_kernel, self.wake = kernel, top, eca_kernel, wake
        self.got, self.now, self.seen, self.sources, self.records_too = None, threading.Event(), {}, topuse.Sources(top.WAIT), False

    def run(self):
        while True:
            self.now.clear()
            begun = time.time()
            try:
                self.got = self.look()
            except Exception as e:      # one bad look must not end the view
                self.got = {**(self.got or {'at': begun, 'rows': [], 'scopes': {}, 'records': [], 'slots': ''}), 'error': f'{type(e).__name__}: {e}'}
            self.wake.set()
            self.now.wait(TREE_EVERY)

    def look(self):
        errs, begun = [], time.time()
        rows = procview.walk(self.kernel, timeout=self.top.WAIT, errors=errs)
        pid = read(os.path.join(self.kernel, 'kernel', 'pid')).strip()
        rows = [{'id': os.path.basename(self.kernel) or '/', 'path': self.kernel, 'kernel': None, 'is_kernel': True, 'depth': -1,
                 'status': 'no reply' if errs else 'running', 'pid': int(pid) if pid.isdigit() else None}] + rows
        ekernels = {self.eca_kernel or os.path.join(self.kernel, self.top.ECA_KERNEL)}
        for row in rows:
            row['depth'] += 1
            slot, _ = procview._read_object(os.path.join(row['path'], 'eca', 'slot'))
            row['slot'] = slot if slot.get('state') == 'held' else {}
            if 'eca-kernel' in (row.get('ext') or ()) and row.get('status') == 'running':
                ekernels.add(row['path'])
            if isinstance(row['slot'].get('kernel'), str):
                ekernels.add(row['slot']['kernel'])
        ekernels = sorted({os.path.realpath(k): k for k in ekernels if os.path.isdir(k)}.values())
        llm = [r['path'] for r in rows if 'llm' in (r.get('ext') or ()) and r.get('status') == 'running'] if self.records_too else []
        heads, waiting, records = self.sources.asked(ekernels, llm)
        scopes = {}
        for k in ekernels:
            for line in topuse.ask(k, ['eca-kernel', 'readings', 'eca.scope/v1'], self.top.WAIT) or ():
                x = json.loads(line)
                scopes[x['series']] = os.path.realpath(x['value']['from'])
        out = []
        for row in rows:
            row = {**row, **self.top.output_row(row, waiting, {}, None, True), 'kernel': row['kernel']} if row['kernel'] else {**row, 'waits': []}
            self.facts(row, begun)
            out.append(row)
        return {'at': begun, 'rows': out, 'scopes': scopes, 'records': records, 'slots': '  '.join(heads), 'error': errs[0] if errs else None}

    def facts(self, row, now):
        path = row['path']
        if 'ls_error' in row:
            row['status'] = 'no reply'
        row['kinds'] = [k for k, yes in (('kernel', row.get('is_kernel')), ('agent', row.get('agent'))) if yes] or ['proc']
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


class Use:
    """CPU and memory of each row, own processes only, from two readings of /proc and the scopes' cgroups."""

    def __init__(self, kernel):
        self.kernel, self.tick, self.page = kernel, os.sysconf('SC_CLK_TCK'), os.sysconf('SC_PAGE_SIZE')
        self.home = (os.path.dirname(os.path.realpath(__file__)).rpartition("/lib/")[0] + "/lib/").encode()
        self.last, self.scope_last, self.at, self.words, self.inner, self.cpus, self.machine = {}, {}, None, {}, {}, None, {}

    def scan(self):
        """pid -> (parent, start, ticks of itself and of the children it has waited for, name)"""
        found = {}
        for name in os.listdir('/proc'):
            if name.isdigit():
                head, _, tail = read(f'/proc/{name}/stat').rpartition(b')')
                f = tail.split()
                if len(f) > 19:
                    found[int(name)] = int(f[1]), int(f[19]), sum(map(int, f[11:15])), head.partition(b'(')[2]
        return found

    def used(self, now):
        """The ticks each pid used since the last reading. What a parent gains by waiting for a child already read is taken off again."""
        gone = collections.Counter()
        for pid, (parent, start, ticks, _) in self.last.items():
            if pid not in now or now[pid][1] != start:
                while parent in self.last and (parent not in now or now[parent][1] != self.last[parent][1]):
                    parent = self.last[parent][0]
                gone[parent] += ticks
        out = {}
        for pid, (_, start, ticks, _) in now.items():
            old = self.last.get(pid)
            out[pid] = max(0, ticks - (old[2] if old and old[1] == start else 0) - gone[pid]) if self.last else 0
        return out

    def real_pid(self, row, above, now, kids):
        """The row's pid on this machine; its kernel says the pid it sees, which is another inside a namespace."""
        pid = row.get('pid')
        if type(pid) is not int or above is None:
            return pid if pid in now and b'kernel' in read(f'/proc/{pid}/cmdline') else None      # a pid file may be old
        p = pid
        while p in now and p != above:
            p = now[p][0]
        if p == above:
            return pid
        key = above, now[above][1] if above in now else 0, pid
        if self.inner.get(key) not in now:
            todo, self.inner[key] = [above], None
            while todo:
                p = todo.pop()
                todo += kids.get(p, ())
                ns = read(f'/proc/{p}/status').partition(b'NSpid:')[2].split(b'\n')[0].split()
                if len(ns) > 1 and int(ns[-1]) == pid:
                    self.inner[key] = p
                    break
        return self.inner[key]

    def orphan(self, pid, start, paths):
        """The row an aos program or an eca's tmux belongs to when nothing of the tree is above it: the proc its command line names."""
        if (pid, start) not in self.words:
            argv = read(f'/proc/{pid}/cmdline').split(b'\0')
            ours = argv[0].endswith(b'tmux') and any(a.startswith(b'aos-eca-') for a in argv) or any(a.startswith(self.home) or b'/lib/p9ft/' in a or b'/lib/agent/' in a for a in argv[:3])
            self.words[pid, start] = [os.fsdecode(a.partition(b'=')[2] if a.startswith(b'AOS_AGENT_SELF=') else a) for a in argv[1:]] if ours else []
        best = ''
        for word in self.words[pid, start]:
            while word.startswith(self.kernel) and len(word) > len(best):
                if word in paths:
                    best = word
                word = os.path.dirname(word)
        return best or None

    def look(self, got):
        now, at = self.scan(), time.monotonic()
        used, secs = self.used(now), at - self.at if self.at else 0
        kids = collections.defaultdict(list)
        for pid, (parent, *_) in now.items():
            kids[parent].append(pid)
        own = {row['path']: {'cpu': 0.0, 'mem': 0, 'nproc': 0} for row in got['rows']}
        real, owner, in_scope, scope_now = {os.path.realpath(p): p for p in own}, {}, set(), {}
        for row in got['rows']:
            pid = row['real_pid'] = self.real_pid(row, None if row['kernel'] is None else owner.get(row['kernel']), now, kids)
            if pid in now:
                owner[row['path']] = pid      # a path and a pid are never equal: one dict for both ways
        owner = {pid: path for path, pid in owner.items()}
        for row in got['rows']:
            pid = row['slot'].get('pid')
            if pid in now and str(now[pid][1]) == str(row['slot'].get('start')):
                owner.setdefault(pid, row['path'])
                up = now[pid][0]      # what keeps the CLI: tmux or eca-llm _keep, with nothing of the tree above it
                if up in now and now.get(now[up][0], (0, 0, 0, b''))[3] == b'systemd':
                    owner.setdefault(up, row['path'])
        for scope, frm in got['scopes'].items():
            use, path = own.get(real.get(frm)), real.get(frm)
            stat = dict(x.split()[:2] for x in read(f'{scope}/cpu.stat').splitlines())
            if use is None or b'usage_usec' not in stat:
                continue
            memory = dict(x.split()[:2] for x in read(f'{scope}/memory.stat').splitlines())
            pids = [int(x) for x in read(f'{scope}/cgroup.procs').split()]
            scope_now[scope] = int(stat[b'usage_usec'])
            if secs and scope in self.scope_last:
                use['cpu'] += max(0, scope_now[scope] - self.scope_last[scope]) / 1e4 / secs
            use['mem'] += int(memory.get(b'anon', 0)) + int(memory.get(b'shmem', 0))
            use['nproc'] += len(pids)
            in_scope.update(pids)
            owner.update(dict.fromkeys(pids, path))
        for pid, (parent, start, _, _) in now.items():
            if pid not in owner and (parent == 1 or parent in now and now[parent][3] == b'systemd') and parent:
                path = self.orphan(pid, start, own)
                if path:
                    owner[pid] = path
        for pid in now:
            chain, p = [], pid
            while p in now and p not in owner and len(chain) < 1000:
                chain.append(p)
                p = now[p][0]
            owner.update(dict.fromkeys(chain, owner.get(p)))
            if owner.get(pid) and pid not in in_scope:
                use, m = own[owner[pid]], read(f'/proc/{pid}/statm').split()
                use['cpu'] += used[pid] * 100 / self.tick / secs if secs else 0
                use['mem'] += max(0, int(m[1]) - int(m[2])) * self.page if len(m) > 2 else 0
                use['nproc'] += 1
        self.last, self.scope_last, self.at = now, scope_now, at
        self.words = {k: v for k, v in self.words.items() if k[0] in now}
        self.whole()
        return own

    def whole(self):
        f = [int(x) for x in read('/proc/stat').split(b'\n')[0].split()[1:9]]
        cpu = sum(f), f[3] + f[4]
        if self.cpus and cpu[0] > self.cpus[0]:
            self.machine['cpu'] = 1 - (cpu[1] - self.cpus[1]) / (cpu[0] - self.cpus[0])
        self.cpus = cpu
        info = {k: int(v.split()[0]) * 1024 for k, _, v in (x.partition(b':') for x in read('/proc/meminfo').splitlines())}
        self.machine.update(total=info[b'MemTotal'], used=info[b'MemTotal'] - info[b'MemAvailable'], load=os.getloadavg())


def summed(rows, own):
    """Fill each row's own and total numbers: a kernel's total is itself and every row below it."""
    above = []
    for row in rows:
        row.update({k: own.get(row['path'], {}).get(k, 0) for k in ('cpu', 'mem', 'nproc')})
        row['all'] = {k: row.get(k) for k in ('cpu', 'mem', 'nproc', 'in', 'out', 'rate')}
        row['all'].update(agents=int(bool(row.get('agent'))), busy=int(row['busy']))
        del above[row['depth']:]
        for up in above:
            for k, v in row['all'].items():
                if v is not None:
                    up['all'][k] = (up['all'][k] or 0) + v
        above.append(row)
