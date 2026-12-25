# mntinfo: what p9ft's programs share about a p9ft mount (the mount table, asking a mount within a time limit, ending a hung one, its p9ft processes, the control socket).
# Used by p9ft (disk, fuselow), aos-mount, aos-unmount and ctl. A mount whose p9ft does not answer makes every look at it wait: nothing here looks at one directly.
import errno, fcntl, os, re, select, signal, threading, time


def unescape(s):
    """A path as the mount table writes it (\\040 for a space, ...; str or bytes) -> the path (str, as os.fsdecode gives it)."""
    b = os.fsencode(s) if isinstance(s, str) else s
    return os.fsdecode(re.sub(rb'\\([0-7]{3})', lambda m: bytes([int(m[1], 8)]), b))


def parse(data):
    """The bytes of /proc/self/mounts -> [(mount point, type)], in its order. Split at b' ' and b'\\n' only (str.split()
    also cuts at a full-width space, which a path may hold)."""
    out = []
    for ln in data.split(b'\n'):
        w = ln.split(b' ')
        if len(w) > 2:
            out.append((unescape(w[1]), os.fsdecode(w[2])))
    return out


def table():
    """parse() of the mount table as it is now. OSError when it cannot be read."""
    with open('/proc/self/mounts', 'rb') as fh:
        return parse(fh.read())


class Mounts:
    """The mount points of type fuse.p9ft, always up to date and cheap to ask: the table is read again only when the
    kernel has marked the open file as changed (a poll with no wait). Not to be used in a fork of the process that used it."""

    def __init__(self):
        self.fd, self.poll, self.paths = None, None, ()
        self.lock = threading.Lock()      # the poll uses up the mark: one asker at a time (the control socket's thread too)

    def now(self):
        """-> a tuple of paths; () when the table cannot be read."""
        with self.lock:
            try:
                if self.fd is None:
                    fd = os.open('/proc/self/mounts', os.O_RDONLY | os.O_CLOEXEC)
                    self.poll = select.poll()
                    self.poll.register(fd, select.POLLPRI)
                    self.fd = fd
                elif not self.poll.poll(0):
                    return self.paths
                os.lseek(self.fd, 0, os.SEEK_SET)
                data = []
                while True:
                    b = os.read(self.fd, 1 << 16)
                    if not b:
                        break
                    data.append(b)
                self.paths = tuple(m for m, t in parse(b''.join(data)) if t == 'fuse.p9ft')
            except OSError:
                if self.fd is not None:      # opened again next time
                    os.close(self.fd)
                self.fd, self.paths = None, ()
            return self.paths


def ask(fn, wait=5):
    """Run fn() (returns a str) in a forked child, waiting at most wait s -> that str, "\\0<errno>" when fn raised OSError,
    or None on time out. A child, not a thread: a thread would stay stuck in the mount and keep it busy, a killed child
    lets go of it."""
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            w = fcntl.fcntl(w, fcntl.F_DUPFD, 3)
            null = os.open(os.devnull, os.O_RDWR)      # a child that cannot die must hold no pipe or lock of its parent
            for i in (0, 1, 2):
                os.dup2(null, i)
            os.closerange(3, w)
            os.closerange(w + 1, os.sysconf('SC_OPEN_MAX'))
            try:
                out = os.fsencode(fn())
            except OSError as e:
                out = b'\0%d' % (e.errno or 0)
            os.write(w, out)
        finally:
            os._exit(0)
    os.close(w)
    buf, whole, end = b'', False, time.monotonic() + wait
    while True:
        left = end - time.monotonic()
        if left <= 0 or not select.select([r], [], [], left)[0]:
            break
        b = os.read(r, 1 << 16)
        if not b:
            whole = True
            break
        buf += b
    os.close(r)
    try:
        if not whole:
            os.kill(pid, signal.SIGKILL)
        end = time.monotonic() + 1          # not reaped by then: go on without it
        while os.waitpid(pid, os.WNOHANG)[0] == 0 and time.monotonic() < end:
            time.sleep(0.005)
    except OSError:
        pass
    return os.fsdecode(buf) if whole else None


def place(arg):
    """A mount point as given -> as the mount table writes it: absolute, no "/" at the end, the folder above as a real
    path, the last part not followed (that would go into the mount) unless it is a link (read once, without going in)."""
    given = os.path.abspath(arg)
    mnt = os.path.join(os.path.realpath(os.path.dirname(given)), os.path.basename(given))
    try:
        to = os.readlink(mnt)
    except OSError:
        return mnt
    t = os.path.abspath(os.path.join(os.path.dirname(mnt), to))
    return os.path.join(os.path.realpath(os.path.dirname(t)), os.path.basename(t))


def conn(mnt):
    """The FUSE connection number (the device's minor) of the p9ft mount seen on mnt, or None."""
    got = None
    try:
        with open('/proc/self/mountinfo', 'rb') as fh:
            for ln in fh.read().split(b'\n'):
                w = ln.split(b' ')
                if b'-' not in w[6:] or unescape(w[4]) != mnt:
                    continue
                major, _, minor = w[2].partition(b':')
                got = None                  # the last line on a path is the mount that is seen
                if w[w.index(b'-', 6) + 1] == b'fuse.p9ft' and major == b'0' and minor.isdigit():
                    got = int(minor)
    except OSError:
        return None
    return got


def abort_open(mnt):
    """The kernel's file that ends the FUSE connection of the p9ft mount seen on mnt, open -> fd, or None when it cannot
    be done. Open it before unmounting, write with abort_now() after: the open file belongs to that one connection, while
    its number may be given to somebody else's new mount as soon as ours is gone."""
    minor = conn(mnt)
    if minor is None:
        return None
    try:
        fd = os.open(f'/sys/fs/fuse/connections/{minor}/abort', os.O_WRONLY | os.O_CLOEXEC)
    except OSError:
        return None
    if conn(mnt) == minor:
        return fd
    os.close(fd)
    return None


def abort_now(fd):
    """End the connection of abort_open(): every request waiting on it fails, its p9ft sees the mount gone. -> True (also
    when it is gone already), False when the kernel refused."""
    try:
        os.write(fd, b'1')
        return True
    except OSError:
        return False
    finally:
        os.close(fd)


def default_root(home):
    """<home>/aos/run/root when it has a real folder kernel/ in it, else <home>/aos/run when that has one, else None."""
    for r in (os.path.join(home, 'aos', 'run', 'root'), os.path.join(home, 'aos', 'run')):
        k = os.path.join(r, 'kernel')
        if os.path.isdir(k) and not os.path.islink(k):
            return r
    return None


def unix_addr(path, op):
    """op(addr) for a unix socket path (bind or connect); over 107 bytes goes through /proc/self/fd/<the folder's fd>/<name>."""
    # same as unix_addr in proto9/lib/base/req/aos_sock.py, copied: p9ft imports only its own folder, aos-unmount needs no install
    while True:
        try:
            if len(os.fsencode(path)) < 100:
                return op(path)
            fd = os.open(os.path.dirname(path) or '.', os.O_RDONLY | os.O_DIRECTORY)
            try:
                return op(f'/proc/self/fd/{fd}/{os.path.basename(path)}')
            finally:
                os.close(fd)
        except InterruptedError:
            continue


def _fitting(mnt):
    """[(pid, argv)] of the p9ft processes whose command line ends with mnt (a server and its watchdog share one)."""
    out = []
    for n in (x for x in os.listdir('/proc') if x.isdigit()):
        try:
            with open(f'/proc/{n}/cmdline', 'rb') as fh:
                a = [os.fsdecode(w) for w in fh.read().split(b'\0')[:-1]]
        except OSError:
            continue
        if len(a) > 2 and os.path.basename(a[1]) == 'p9ft' and a[-1] == mnt:
            out.append((int(n), a))
    return sorted(out)


def _proc(pid, name):
    """The text of /proc/<pid>/<name>, '' when it cannot be read."""
    try:
        with open(f'/proc/{pid}/{name}', encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return ''


def _number(pid):
    """The connection number the process serves, or None: from its comm ("p9ft:<n>", "p9ft-w:<n>"); else (an older
    p9ft) from the fdinfo of its /dev/fuse fd, which newer kernels fill in."""
    m = re.match(r'p9ft(?:-w)?:(\d+)$', _proc(pid, 'comm').strip())
    if m:
        return int(m[1])
    try:
        fds = os.listdir(f'/proc/{pid}/fd')
    except OSError:
        return None
    for f in fds:
        try:
            if os.readlink(f'/proc/{pid}/fd/{f}') != '/dev/fuse':
                continue
        except OSError:
            continue
        m = re.search(r'^fuse_connection:\s*(\d+)', _proc(pid, f'fdinfo/{f}'), re.M)
        if m:
            return int(m[1])
    return None


def servers(mnt, n):
    """[(pid, argv)] of the p9ft processes of the mount with connection number n on mnt: a p9ft unmounted lazily lives on
    with the same command line as a newer one, the number tells them apart. Those whose number cannot be told count only
    when none has n. n None: all of them."""
    ps = _fitting(mnt)
    if n is None:
        return ps
    num = {p: _number(p) for p, _ in ps}
    for p, _ in ps:
        if num[p] is None:      # an older watchdog: its parent is the server
            m = re.search(r'^PPid:\s*(\d+)', _proc(p, 'status'), re.M)
            if m and num.get(int(m[1])) == n:
                num[p] = n
    return [x for x in ps if num[x[0]] == n] or [x for x in ps if num[x[0]] is None]


def older(mnt):
    """The pids of the p9ft processes for mnt that run older code (their comm does not start with "p9ft")."""
    out = []
    for p, _ in _fitting(mnt):
        c = _proc(p, 'comm')
        if c and not c.startswith('p9ft'):
            out.append(p)
    return out


def mounted(mnt, wait=5):
    """-> None (no p9ft mount on mnt), ('stale', None), ('hung', the root it serves or None) when it did not answer within
    wait s, or ('up', the root or None when not found). mnt: as the mount table writes it (place())."""
    try:
        there = any(m == mnt and t == 'fuse.p9ft' for m, t in table())
    except OSError:
        there = False
    if not there:
        return None
    n = conn(mnt)

    def look():
        os.stat(mnt)
        return ''

    got = ask(look, wait)
    if got == f'\0{errno.ENOTCONN}':
        return ('stale', None)
    state = 'hung' if got is None else 'up'
    if state == 'up':                      # the mount itself says which tree it is; no @real among top folders
        got = ask(lambda: os.path.realpath(os.readlink(os.path.join(mnt, '@real'))), wait)
        if got and not got.startswith('\0'):
            return (state, got)
    for _, a in servers(mnt, n):
        if '--root' in a[:-1]:
            return (state, os.path.realpath(a[a.index('--root') + 1]))
    return (state, None)
