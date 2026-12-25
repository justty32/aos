# kernuse.py: a process kernel's own lines of "X readings <format>" (aos_use.FORMAT): whose each process is (itself or one of its procs), and what they use.
# Looks only when asked, at /proc; without it cpu and mem are null. A process belongs to the proc its environment names,
# else to the nearest one above it, so whichever kernel looks, the answer is the same. No kernel lock is taken: the rows are copied.
# Kernels stack: the running procs that say they answer the format are asked at once, their lines passed on as they are.
import json, os, secrets, stat, threading, time
from datetime import datetime

import aos_boxof
import aos_lib as L
import aos_req
import aos_use
import kernold

if os.path.isdir('/proc/self/task'):
    TCK, PAGE = os.sysconf('SC_CLK_TCK'), os.sysconf('SC_PAGE_SIZE')
# an env read this soon after the start may still be the parent's (between fork and exec): read again at the next look
YOUNG = 1.0
NAME_ENVS = (b'AOS_AGENT_SELF', b'AOS_PROC_SELF', b'AOS_KERNEL', b'AOS_TIMER')
FOREIGN = None      # the owner of a process that names a root of another kernel
# asking the kernels below: each gets SHARE of our -t (with a -t under MIN_T none is asked); a reply or a file of theirs over MAXOUT is not read
SHARE, MIN_T, MAXOUT = 0.8, 0.05, 1 << 20


def _read(p):
    with open(p, 'rb') as fh:
        return fh.read()


def _doc(p):
    """The JSON object in a file another proc may write (a link to a pipe or a huge file must not hold us); else None."""
    try:
        fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        with os.fdopen(fd, 'rb') as fh:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                return None
            d = json.loads(fh.read(MAXOUT))
    except (OSError, ValueError, RecursionError):
        return None
    return d if isinstance(d, dict) else None


def _listed(root):
    """root/meta.json -> (it says that root answers the format, its ext list has kernel)."""
    d = _doc(os.path.join(root, 'meta.json')) or {}
    have, ext = d.get(aos_use.KEY), d.get('ext')
    signed = isinstance(have, list) and any(isinstance(x, dict) and x.get('format') == aos_use.FORMAT
                                            and x.get('via') == 'readings' for x in have)
    return signed, isinstance(ext, list) and 'kernel' in ext


def _shut_in(root):
    """Was the proc at root started in namespaces of its own? Its record, which the program in them cannot change, has
    more than the limits of a cgroup."""
    m = _doc(os.path.join(root, 'ns', 'list.json'))
    return m is not None and not (m and set(m) <= {'mem', 'cpu'})


def _reply(root, text):
    """The reply of the kernel at root -> (its lines as they are, whether it tells its own processes); ValueError when a
    line is not one of root's or below."""
    lines = text.split('\n')
    if lines.pop():
        raise ValueError('the last line has no end')
    own = False
    for s in lines:
        try:
            d = json.loads(s)
            v = d['value']
            K = v['kernel']
            if d['format'] != aos_use.FORMAT:
                raise ValueError('a line of another format')
            if not (K == root or K.startswith(root + '/') and os.path.normpath(K) == K):
                raise ValueError('a line of another kernel')
            own = own or (K == root and v.get('who') == root and v.get('what') == 'proc')
        except (KeyError, TypeError, AttributeError, RecursionError):
            raise ValueError('not a snapshot line')
    return [s + '\n' for s in lines], own


def _ask(root, t):
    """-> (lines, tells its own, None) or (None, False, (state of the hole, note))."""
    code, text = aos_req.capture(root, ['readings', aos_use.FORMAT, '-t', f'{t:.3g}'], timeout=t, maxout=MAXOUT)
    if code == 0:
        try:
            return (*_reply(root, text), None)
        except ValueError as x:
            return None, False, ('bad answer', str(x)[:160])
    if code == 125 and f'over {MAXOUT} bytes' in text:
        return None, False, ('bad answer', 'too long')
    note = f'timeout {t:.2g} s' if code == 124 else f'exit {code}'
    return None, False, ('no answer' if code in (124, 126, 127) else 'bad answer', note)


class Asked:
    """The kernels below, asked at once when made; got() waits until the deadline and freezes: a later reply changes nothing."""

    def __init__(self, roots, t):
        self.t, self.box, self.threads = SHARE * t, {}, []
        self.end = time.monotonic() + self.t
        self.roots = roots
        if t < MIN_T:
            self.box = {r: (None, False, ('not asked', f'-t {t:g}')) for r in roots}
            return
        for r in roots:
            th = threading.Thread(target=self._one, args=(r,), daemon=True)
            try:
                th.start()
                self.threads.append(th)
            except RuntimeError:      # no thread to be had now
                self.box[r] = None, False, ('not asked', 'no thread')

    def _one(self, root):
        a = _ask(root, self.t)
        if time.monotonic() <= self.end:
            self.box[root] = a

    def got(self):
        for th in self.threads:
            th.join(max(0, self.end - time.monotonic()))
        box = dict(self.box)
        late = None, False, ('no answer', f'timeout {self.t:.2g} s')
        return {r: box.get(r, late) for r in self.roots}


def _stat(pid):
    """-> the fields of /proc/pid/stat after the name (1 ppid, 11..14 utime stime cutime cstime, 19 start), or None."""
    try:
        return _read(f'/proc/{pid}/stat').rpartition(b')')[2].split()
    except OSError:
        return None


def _there(pid, start):
    f = _stat(pid)
    return bool(f) and f[19] == start


class Use:
    """One per process kernel: K = k.K, its own process pid. Keeps each env name it has read, and what it last told."""

    def __init__(self, k, pid=None):
        self.k, self.pid = k, pid or os.getpid()
        self.token, self.since = secrets.token_hex(4), int(time.time())
        self.lock = threading.Lock()      # of what is below; never held while writing
        self.envs = {}       # pid -> (start, the root its env names or None, read old enough to be its own)
        self.told = {}       # proc id -> (since, spent ticks): spent never falls within a since
        self.wraps = {}      # proc id -> (since, spent ticks) of what we tell of a shut-in proc that answers for itself
        self.spent = 0       # ticks last told for the kernel itself
        self.back = 0        # ticks of its own that are a reaped proc's, told on that proc's line already
        self.cut = 0         # its cutime + cstime at the last look
        self.live = {}       # (pid, start) of a child that runs a proc -> ticks last told for that proc
        self.top, self.mnt = self._top(), None
        try:
            st = os.stat('/proc/self/ns/mnt')
            self.mnt = st.st_dev, st.st_ino
        except OSError:
            pass

    def _top(self):
        """The root all kernels of this tree are under: K less each /kernel/procs/<id>; in a box, the box's own root."""
        boxes = getattr(aos_boxof.Boxes(), 'own', ())
        p = self.k.K
        while boxes and p != os.path.dirname(p):
            if os.path.realpath(p) in boxes:
                return p
            p = os.path.dirname(p)
        p = self.k.K
        while os.path.basename(os.path.dirname(p)) == 'procs' and os.path.basename(os.path.dirname(os.path.dirname(p))) == 'kernel':
            p = os.path.dirname(os.path.dirname(os.path.dirname(p)))
        return p

    # ----- whose a process is -----
    def _env(self, pid):
        """-> the root the env of pid names (AOS_AGENT_SELF with AOS_KERNEL or AOS_TIMER beside it, else AOS_PROC_SELF),
        or None. Nothing else of the env is kept. Only an env of our own mount namespace is believed: one in a box may
        write any; and not a clipboard helper's."""
        try:
            env = dict(kv.split(b'=', 1) for kv in _read(f'/proc/{pid}/environ').split(b'\0')
                       if kv.partition(b'=')[0] in NAME_ENVS and b'=' in kv)
            v = env.get(b'AOS_AGENT_SELF') if b'AOS_KERNEL' in env or b'AOS_TIMER' in env else None
            v = v or env.get(b'AOS_PROC_SELF')
            if not v or not v.startswith(b'/'):
                return None
            st = os.stat(f'/proc/{pid}/ns/mnt')
            if (st.st_dev, st.st_ino) != self.mnt or _read(f'/proc/{pid}/comm').decode('utf-8', 'replace').strip() in kernold.NOT_OURS:
                return None
            return os.path.normpath(os.fsdecode(v))
        except (OSError, ValueError):
            return None

    def _name(self, pid):
        """The name of pid, read once (a young one again at the next look)."""
        e = self.envs.get(pid)
        if e and e[2]:
            return e[1]
        f = _stat(pid)
        if not f:
            return None
        old = time.clock_gettime(time.CLOCK_BOOTTIME) - int(f[19]) / TCK >= YOUNG
        self.envs[pid] = f[19], self._env(pid), old
        return self.envs[pid][1]

    def _owner(self, name, ids):
        """A name -> the proc id it is under, '' for the kernel itself, FOREIGN; False: no name here (outside our tree)."""
        if name is None:
            return False
        K, pdir = self.k.K, self.k.pdir + '/'
        if name.startswith(pdir):
            i = name[len(pdir):].split('/', 1)[0]
            return i if i in ids else ''
        if name == K or name.startswith(K + '/'):
            return ''
        return FOREIGN if name == self.top or name.startswith(self.top.rstrip('/') + '/') else False

    # ----- what they use -----
    def walk(self, rows):
        """rows: proc id -> (pid, start) of its process, or (None, None). -> owner ('' or a proc id) ->
        {'cpu': ticks, 'mem': bytes, 'pids': {pid: (cpu, mem)}}: every process of this kernel on exactly one owner; an owner with none
        is not there. Starts at the named and the registered pids and walks down, never into another name's."""
        now = {int(n) for n in os.listdir('/proc') if n.isdigit()}
        for p in self.envs.keys() - now:
            del self.envs[p]
        starts = {}
        for p in now:
            o = self._owner(self._name(p), rows)
            if o is not False:
                starts[p] = o
        for i, (pid, start) in rows.items():
            f = pid and pid not in starts and _stat(pid)
            if f and (start is None or f[19] == str(start).encode()):
                starts[pid] = i
        starts.setdefault(self.pid, '')
        # itself first (its cutime is read before a proc's process), then the older before the younger: a parent's stat is
        # read before its children's, so one reaped in between is missed once, never counted twice
        order = sorted((p for p in starts if starts[p] is not FOREIGN),
                       key=lambda p: (p != self.pid, int(self.envs.get(p, (0,))[0]), p))
        out, seen = {}, set()
        for first in order:
            todo = [first]
            while todo:
                p = todo.pop()
                f = p not in seen and _stat(p)
                if not f:
                    continue
                seen.add(p)
                if p in self.envs and self.envs[p][0] != f[19]:      # the pid was taken anew: read at the next look
                    del self.envs[p]
                u = out.setdefault(starts[first], {'cpu': 0, 'mem': 0, 'pids': {}})
                cpu = sum(int(x) for x in f[11:15])
                u['cpu'] += cpu
                u['pids'][p] = cpu, 0
                try:
                    m = _read(f'/proc/{p}/statm').split()
                    mem = (int(m[1]) - int(m[2])) * PAGE      # shared pages are not counted once for each
                    u['mem'] += mem
                    u['pids'][p] = cpu, mem
                    for t in os.listdir(f'/proc/{p}/task'):
                        for c in map(int, _read(f'/proc/{p}/task/{t}/children').split()):
                            # one with a name is a start of its own (or another kernel's); born since the listing: named here
                            if c not in starts and self._owner(self._name(c), rows) in (False, starts[first]):
                                todo.append(c)
                except OSError:
                    pass      # ended while we looked
        return out

    def measure(self, rows):
        """walk, and keep cpu from counting twice: a proc's process we reap brings its cpu back into our own cutime.
        -> (owner -> usage as walk's, with 'spent' in ticks for the kernel ('') and for each proc that has any)."""
        since = {i: r[2] for i, r in rows.items()}
        ids = {i: r[:2] for i, r in rows.items()}
        runs = {(pid, str(start).encode()): i for i, (pid, start) in ids.items() if pid and start is not None}
        for _ in range(3):      # again when a proc's process was reaped while we looked: was it in our cutime or not?
            gone = {k for k in self.live.keys() | runs.keys() if not _there(*k)}
            own = _stat(self.pid)
            use = self.walk(ids)
            stable = gone == {k for k in self.live.keys() | runs.keys() if not _there(*k)}
            if stable:
                break
        for i, u in use.items():
            if i:
                last = self.told.get(i)
                u['spent'] = max(u['cpu'], last[1] if last and last[0] == since[i] else 0)
                self.told[i] = since[i], u['spent']
        for i in list(self.told):
            last = self.told[i]
            if i not in since or last[0] != since[i]:
                del self.told[i]
        for i in list(self.wraps):
            if i not in since or self.wraps[i][0] != since[i]:
                del self.wraps[i]
        for i, (pid, _, _) in rows.items():      # running with nothing seen this time: what was told stays
            if pid and i not in use:
                use[i] = {'spent': self.told[i][1] if i in self.told else None, 'mem': None, 'pids': {}}
        me = use.setdefault('', {'cpu': 0, 'mem': 0, 'pids': {}})
        if stable and own:
            cut = int(own[13]) + int(own[14])
            back = sum(self.live.pop(k) for k in gone & self.live.keys())
            self.back += min(back, max(0, cut - self.cut))
            self.cut = cut
            for k, i in runs.items():
                f = k not in gone and _stat(k[0])
                if f and f[19] == k[1] and int(f[1]) == self.pid:      # our child (one taken back is not)
                    self.live[k] = use.get(i, {}).get('spent', 0)
            self.spent = max(self.spent, me['cpu'] - self.back)
        me['spent'] = self.spent
        return use

    def outer(self, i, since, u):
        """Of a shut-in proc that told its own: what it cannot see, its wrappers out here (u less all in another mount
        namespace) -> usage with 'spent', or None when nothing is."""
        mine = []
        for p, x in u['pids'].items():
            try:
                st = os.stat(f'/proc/{p}/ns/mnt')
            except OSError:
                continue
            if (st.st_dev, st.st_ino) == self.mnt:
                mine.append(x)
        if not mine:
            return None
        with self.lock:
            last = self.wraps.get(i)
            spent = max(sum(c for c, _ in mine), last[1] if last and last[0] == since else 0)
            self.wraps[i] = since, spent
        return {'spent': spent, 'mem': sum(m for _, m in mine)}

    # ----- the answer -----
    def readings(self, argv, out):
        out.write(''.join(self.now(aos_use.timeout(argv))))
        return 0

    def now(self, t):
        """-> the lines, with t seconds for the kernels below."""
        rows = [(i, dict(e)) for i, e in list(self.k.procs.items())]      # no kernel lock: launch and rm --kill hold it long
        return self.lines(sorted(rows), t)

    def lines(self, rows, t):
        """rows: [(proc id, a copy of its entry)] -> the lines: the kernel's own, each proc's, then those of the kernels below.
        They are asked first and we look while they answer. One that tells its own processes is not told here; what we
        walk of it is measured all the same, so that its cpu is known when we reap it."""
        k, K, ep, line = self.k, self.k.K, self.token, aos_use.line
        run = {i: (e.get('pid') if e.get('status') == 'running' else None, e.get('pid_start'), e.get('since'))
               for i, e in rows if e['kind'] == 'exec'}
        ask, unsigned = {}, set()
        for i, r in run.items():
            if r[0]:
                root = os.path.join(k.pdir, i)
                signed, kernel = _listed(root)
                if signed:
                    ask[i] = root
                elif kernel:
                    unsigned.add(i)
        asked = Asked(list(ask.values()), t)
        use = None
        if os.path.exists(f'/proc/{self.pid}/task/{self.pid}/children'):
            with self.lock:
                use = self.measure(run)
        answers = asked.got()

        def used(who, u, epoch, *apart):
            spent = None if u is None or u.get('spent') is None else u['spent'] * 1000000 // TCK
            return (line(epoch, K, who, 'cpu', *apart, spent=spent, unit='usec') +
                    line(ep, K, who, 'mem', *apart, used=None if u is None else u['mem'], unit='B'))

        res = [line(ep, K, K, 'proc', state='running', since=self.since), used(K, use and use[''], f'{ep}.{self.since}')]
        below = []
        for i, e in rows:
            who = os.path.join(k.pdir, i)
            if e['kind'] != 'exec':      # an added one: not ours to measure
                res.append(line(ep, K, who, 'proc', state='added'))
                continue
            since = _seconds(e.get('since'))
            res.append(line(ep, K, who, 'proc', state=e['status'], **({} if since is None else {'since': since})))
            got, own, hole = answers[who] if i in ask else (None, False, ('not offered', None) if i in unsigned else None)
            if hole:
                res.append(line(ep, K, who, 'below', state=hole[0], used=None, **({'note': hole[1]} if hole[1] else {})))
            below += got or ()
            u = use.get(i) if use is not None else None
            epoch = f'{ep}.{e.get("since")}'      # the whole stamp: two starts in one second are two epochs
            if own:      # its processes are on its own lines; ours of it are other series than the whole ones
                w = u and _shut_in(who) and self.outer(i, e.get('since'), u)
                if w:
                    res.append(used(who, w, epoch, 'wrappers'))
            elif e['status'] == 'running' or u and u['pids']:      # an ended one only while processes of it are left
                res.append(used(who, u, epoch))
        return res + below


def _seconds(stamp):
    """"since" of the registry -> unix seconds, or None."""
    try:
        return int(datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp())
    except (AttributeError, ValueError):
        return None
