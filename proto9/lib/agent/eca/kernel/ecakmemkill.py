# ecakmemkill.py: programs of an eca killed for memory -- eca-run counts them (Watch), and the CLI's hook tells the agent when it happens repeatedly (tell).
# "Telling the agent" in aos-spec/agent/eca/kernel/impl/mem. eca-run is outside the limit, so it lives on when the CLI is the one killed. It waits with
# inotify on memory.events of the limit's cgroup: the CLI's scope, or the cgroup of the agent's own "mem". X/eca/mem-kills (one JSON line, 0600, changed
# under its own flock): {"limit": as written, "kernel": K or null, "kills": [[unix time, how many], ...] of one hour (those of one minute together),
# "told_at": unix time or 0}. X/eca/mem-tell is there while there is something to tell: the hook runs no Python without it (hooks()).
import ctypes, fcntl, json, os, shlex, signal, struct, threading, time

import aos_path
from aos_log import append_log
from ecakbase import iso

REPEATED = 2           # kills within WINDOW from which on the agent is told
WINDOW = 3600          # seconds
JUST = 5               # seconds before the CLI's own end by SIGKILL within which a counted kill is taken to be that one
AGAIN = 600            # seconds from one message to the next, at least
TOGETHER = 60          # seconds of kills kept as one entry (and one log line), so the file and the log stay small
FILE, MARK = 'mem-kills', 'mem-tell'
EVENTS = ('UserPromptSubmit', 'PostToolUse', 'PostToolUseFailure')      # a turn begins; a tool ended, well or not
IN_MODIFY, IN_IGNORED, IN_CLOEXEC = 0x2, 0x8000, 0o2000000


def counts(folder):
    """-> (oom, oom_kill) of folder/memory.events, or None when it cannot be read (gone, or hidden in a box)."""
    try:
        with open(os.path.join(folder, 'memory.events')) as fh:
            d = dict(line.split() for line in fh)
        return int(d['oom']), int(d['oom_kill'])
    except (OSError, ValueError, KeyError):
        return None


class Watch:
    """The kills in the cgroup folder from now on (fresh: since it was made), each put into X's file."""

    def __init__(self, folder, x, limit, K, fresh):
        self.folder, self.x, self.limit, self.K, self.lock = folder, x, limit, K, threading.Lock()
        self.seen = (0, 0) if fresh else counts(folder) or (0, 0)
        self.hit = None      # when a kill was last counted here
        self.above = counts(os.path.dirname(folder))      # of the slice: it counts the kills of its scopes too, and outlives them
        threading.Thread(target=self.wait, daemon=True).start()

    def look(self):
        with self.lock:
            for _ in range(10):      # both counts of one moment: a kill between two reads must not be in the slice's only
                above, now = counts(os.path.dirname(self.folder)), counts(self.folder)
                if now is None or above == counts(os.path.dirname(self.folder)):
                    break
            if now:
                self.above = above
            # oom_kill counts every kill by the system; only with a new "oom" was it this limit (else the whole computer was out of memory)
            if now and now[1] > self.seen[1]:
                if now[0] > self.seen[0]:
                    self.hit = time.time()
                    record(self.x, now[1] - self.seen[1], self.limit, self.K)
                self.seen = now

    def end(self, rc):
        """The CLI ended with rc -> True when it was itself killed for memory. As the last of its scope, the scope may be gone
        before its count was read: then a kill the slice has seen since the last look is this one."""
        self.look()
        if rc != 128 + signal.SIGKILL:
            return False
        above = counts(os.path.dirname(self.folder))
        if counts(self.folder) is None and above and self.above and above[1] > self.above[1]:
            record(self.x, 1, self.limit, self.K)
            return True
        return self.hit is not None and time.time() - self.hit <= JUST

    def wait(self):
        libc = ctypes.CDLL(None)
        fd = libc.inotify_init1(IN_CLOEXEC)
        if fd < 0 or libc.inotify_add_watch(fd, os.fsencode(os.path.join(self.folder, 'memory.events')), IN_MODIFY) < 0:
            return
        while True:
            self.look()
            try:
                data, at = os.read(fd, 4096), 0
            except OSError:
                return
            while at < len(data):
                _, mask, _, more = struct.unpack_from('iIII', data, at)
                if mask & IN_IGNORED:      # the cgroup is gone
                    return
                at += 16 + more


def watch(x, scope, limit, written, K):
    """The Watch of the limit X's CLI was started under -- its scope's, else the "mem" of X's own list -- or None."""
    if not x or (scope and not limit):
        return None
    if scope:
        return Watch(scope, x, written, K, True)
    from ecakmem import own_cap
    folder, mx = own_cap(x)
    return Watch(folder, x, mx, '', False) if folder else None


class Kept:
    """with Kept(x) as d: X's file as a dict, held by its flock; changes made to d are written back."""

    def __init__(self, x):
        self.path = os.path.join(x, 'eca', FILE)

    def __enter__(self):
        self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, 0o600)
        fcntl.flock(self.fd, fcntl.LOCK_EX)
        try:
            d = json.loads(os.pread(self.fd, 65536, 0))
            self.d = {'limit': str(d['limit']), 'kernel': d['kernel'], 'told_at': float(d['told_at']),
                      'kills': [[float(t), int(n)] for t, n in d['kills']]}
        except (ValueError, TypeError, KeyError):      # new, or spoiled: begun anew
            self.d = {'limit': '', 'kernel': None, 'told_at': 0, 'kills': []}
        return self.d

    def __exit__(self, *_):
        try:
            data = (json.dumps(self.d) + '\n').encode()
            os.pwrite(self.fd, data, 0)
            os.ftruncate(self.fd, len(data))
        finally:
            os.close(self.fd)


def record(x, n, limit, K):
    """n more kills now, under the limit as written; the first of a minute is one line in X's log."""
    now = time.time()
    try:
        os.makedirs(os.path.join(x, 'eca'), exist_ok=True)
        with Kept(x) as d:
            kills = [k for k in d['kills'] if 0 <= now - k[0] <= WINDOW]
            new = not kills or now - kills[-1][0] > TOGETHER
            if new:
                kills.append([round(now, 3), 0])
            kills[-1][1] += n
            d.update(limit=limit, kernel=K or None, kills=kills)
            total = sum(k[1] for k in kills)
            if total >= REPEATED:
                os.close(os.open(os.path.join(x, 'eca', MARK), os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600))
        if new:
            append_log(x, f'{iso(now)} eca-run: a program of the CLI was killed for memory: its limit is {limit} ({total} within an hour)\n')
    except OSError:
        pass      # it only tells; the CLI runs all the same


def tell(x):
    """-> the message for the agent, now counted as told, or None: nothing to tell, or the last one is less than AGAIN ago."""
    mark = os.path.join(x, 'eca', MARK)
    if not os.path.lexists(mark):
        return None
    now = time.time()
    with Kept(x) as d:
        if not os.path.lexists(mark) or 0 <= now - d['told_at'] < AGAIN:      # another hook of the same moment told it
            return None
        os.unlink(mark)
        if not d['kills']:
            return None
        d['told_at'] = round(now, 3)
        text = message(x, d)
    append_log(x, f'{iso(now)} eca-run: told the agent that its programs were killed for memory\n')
    return text


def message(x, d):
    n, since = sum(k[1] for k in d['kills']), time.strftime('%Y-%m-%d %H:%M', time.localtime(d['kills'][0][0]))
    if d['kernel']:
        row = json.dumps({'cost': 'mem', 'who': x, 'per': 'now', 'max': '<size>', 'then': 'kill'})
        how = f'the line {row} in {d["kernel"]}/eca-kernel/limits.json, in force from your next CLI start'
    else:
        how = 'a larger "mem" in the --ns list you are started with'
    return (f'[aos] Programs you started (or your CLI itself) were killed {n} times since {since} because they used too much memory. '
            f'This was the memory limit, not a bug and not a person: your CLI and everything it starts may use {d["limit"]} together, and past '
            'that the system kills the biggest program. Use less memory, or split the work into smaller parts and run fewer at once. '
            f'If it cannot be done with less, ask the person or agent you work for to give you a higher limit: {how}.')


def hooks(root):
    """The hook groups of eca-mem-hook X for one start of Claude Code; without X/eca/mem-tell only a `test` runs. After a tool that
    failed it looks twice: the system tells eca-run of a kill up to 10 ms late, and the hook may be there before the mark."""
    test = 'test -e ' + shlex.quote(os.path.join(root, 'eca', MARK))
    run = ' && exec %s %s || :' % (shlex.quote(aos_path.prog('eca-mem-hook')), shlex.quote(root))
    twice = '{ %s || { sleep 0.1; %s; }; }' % (test, test)
    return {ev: [{'hooks': [{'type': 'command', 'command': (twice if ev == 'PostToolUseFailure' else test) + run}]}] for ev in EVENTS}
