# fuselow.py: a tiny read-only FUSE server in plain Python (no libfuse): mounts through fusermount3, speaks the /dev/fuse protocol, serves dirs, symlinks and small read-only files from a callback.
"""Mount: fd = mount(mnt) (fusermount3 hands over the /dev/fuse fd on a socketpair; no auto_unmount: a forked
watchdog() takes the mount away when the server dies). Server(fd, fs).serve() answers requests until the mount goes
away. fs has three methods:
    fs.entries(path) -> dict name -> ('dir', None) | ('link', target) | ('file', key)   or None when path is not a dir
    fs.lookup(path, name) -> the same for one name (may find names entries() does not list)
    fs.read(key) -> the bytes of a file entry, or None when it is gone
path is a tuple of names from the mount root (() is the root). The kernel keeps nothing: every entry and attr is valid
0 s (fs may keep things itself). Files are opened direct_io: their bytes are read once at open, size read fresh."""
import errno, fcntl, os, socket, stat, struct, subprocess, time

import mntinfo

LOOKUP, FORGET, GETATTR, READLINK, OPEN, READ, STATFS, RELEASE = 1, 2, 3, 5, 14, 15, 17, 18
GETXATTR, LISTXATTR, FLUSH, INIT, OPENDIR, READDIR, RELEASEDIR = 22, 23, 25, 26, 27, 28, 29
ACCESS, INTERRUPT, DESTROY, BATCH_FORGET = 34, 36, 38, 42
FOPEN_DIRECT_IO = 1
WRITE_OPS = {4, 6, 8, 9, 10, 11, 12, 13, 16, 21, 24, 35, 43, 45}   # setattr symlink mknod mkdir unlink rmdir rename link write setxattr removexattr create fallocate rename2
NO_REPLY = {FORGET, BATCH_FORGET, INTERRUPT}
IN_HDR = struct.Struct('<IIQQIIIHH')      # len opcode unique nodeid uid gid pid total_extlen padding (40 bytes)
OUT_HDR = struct.Struct('<IiQ')           # len error unique (16 bytes)
ATTR = struct.Struct('<QQQQQQIIIIIIIIII')  # ino size blocks atime mtime ctime (3 nsec) mode nlink uid gid rdev blksize flags (88)
BUFSIZE = 1 << 20


def mount(mnt, fsname='p9ft'):
    """Mount mnt (an empty dir we own) read-only; returns the /dev/fuse fd. Raises OSError with an English message when fusermount3 fails."""
    a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    opts = f'ro,nosuid,nodev,noatime,fsname={fsname},subtype={fsname}'
    env = {k: v for k, v in os.environ.items() if not k.startswith('AOS_')}
    env['_FUSE_COMMFD'] = str(b.fileno())
    p = subprocess.Popen(['fusermount3', '-o', opts, '--', mnt], env=env, pass_fds=[b.fileno()],
                         stdin=subprocess.DEVNULL, stderr=subprocess.PIPE)
    b.close()
    a.settimeout(10)
    try:
        _, fds, _, _ = socket.recv_fds(a, 8, 1)
    except (OSError, socket.timeout):
        fds = []
    if not fds:
        err = b''
        try:
            p.wait(timeout=5)
            err = p.stderr.read()
        except subprocess.TimeoutExpired:
            p.kill()
        a.close()
        raise OSError(f'fusermount3 could not mount {mnt}: {err.decode(errors="replace").strip() or "no fd came back"}')
    a.close()
    p.wait()                            # without auto_unmount fusermount3 is done once the fd is passed
    p.stderr.close()
    return fds[0]


def set_comm(name):
    """What /proc/<pid>/comm says of us (15 characters at most): "p9ft:<n>" the server, "p9ft-w:<n>" its watchdog."""
    try:
        with open('/proc/self/comm', 'w') as fh:
            fh.write(name)
    except OSError:
        pass


def stale(mnt, n):
    """Is the mount seen on mnt a left-over of our dead server? n: its connection number, None when never told. A number
    may be given again to a newer mount once ours is gone: a live one answers, so it is left alone. Asked again for at
    most 1 s: the pipe may close just before /dev/fuse does."""
    def look():
        os.stat(mnt)
        return ''

    end = time.monotonic() + 1
    while True:
        now = mntinfo.conn(mnt)
        if now is None or n is not None and now != n:
            return False
        if mntinfo.ask(look, 1) == f'\0{errno.ENOTCONN}':
            return True
        if time.monotonic() >= end:
            return False
        time.sleep(0.02)


def watchdog(mnt):
    """Fork, before mounting (so the child never holds the /dev/fuse fd), a child that waits for us to end however we end
    (kill -9 too: the pipe's write end closes) and then takes our mount away if it is still there, never a newer one on
    the same path. mnt: as the mount table writes it (mntinfo.place()). Returns (pid, w): once mounted write "<connection
    number>\n" to w; close w and wait for pid when done.
    (fusermount3's own auto_unmount did not unmount after kill -9 here, fusermount3 3.14 on WSL.)"""
    r, w = os.pipe()
    set_comm('p9ft')                    # marks a p9ft of this code, also before (or without) a number
    pid = os.fork()
    if pid == 0:
        try:
            os.close(w)
            os.setsid()                 # a Ctrl-C at the terminal reaches the server only; the server tells us by ending
            set_comm('p9ft-w')
            buf, n = b'', None
            while True:
                b = os.read(r, 64)
                if not b:
                    break
                buf += b
                if n is None and b'\n' in buf:
                    n = int(buf.split(b'\n')[0])
                    set_comm(f'p9ft-w:{n}')
            if stale(mnt, n):
                unmount(mnt)
        finally:
            os._exit(0)
    os.close(r)
    os.set_inheritable(w, False)
    return pid, w


def unmount(mnt):
    """fusermount3 -u, and -u -z (lazy) when something still sits in it (a shell's cwd). True when it is gone."""
    for args in (['-u'], ['-u', '-z']):
        r = subprocess.run(['fusermount3', *args, '--', mnt], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode == 0:
            return True
    return False


class Server:
    def __init__(self, fd, fs, uid=None, gid=None):
        self.fd, self.fs = fd, fs
        self.uid = os.getuid() if uid is None else uid
        self.gid = os.getgid() if gid is None else gid
        self.ids = {(): 1}            # path -> nodeid (never forgotten: a prototype; ids stay stable while mounted)
        self.paths = {1: ()}
        self.dirs = {}                # fh -> list of (name, type, ino) snapshot taken at opendir
        self.files = {}               # fh -> bytes of a file, read at open
        self.nfh = 1
        self.t0 = int(time.time())

    def nodeid(self, path):
        i = self.ids.get(path)
        if i is None:
            i = len(self.paths) + 1
            self.ids[path], self.paths[i] = i, path
        return i

    def what(self, path):
        """('dir', None) | ('link', target) | None, read fresh."""
        if path == ():
            return ('dir', None)
        return self.fs.lookup(path[:-1], path[-1])

    def attr(self, ino, kind):
        if kind[0] == 'dir':
            mode, size, nlink = stat.S_IFDIR | 0o555, 0, 2
        elif kind[0] == 'file':
            mode, size, nlink = stat.S_IFREG | 0o444, len(self.fs.read(kind[1]) or b''), 1
        else:
            mode, size, nlink = stat.S_IFLNK | 0o777, len(kind[1].encode(errors='surrogateescape')), 1
        t = self.t0
        return ATTR.pack(ino, size, 0, t, t, t, 0, 0, 0, mode, nlink, self.uid, self.gid, 0, 4096, 0)

    def reply(self, unique, body=b'', err=0):
        try:
            os.write(self.fd, OUT_HDR.pack(OUT_HDR.size + (0 if err else len(body)), -err, unique) + (b'' if err else body))
        except OSError as e:
            if e.errno not in (errno.ENOENT,):     # ENOENT: the request was interrupted meanwhile
                raise

    def handle(self, op, unique, nid, data):
        path = self.paths.get(nid)
        if op == INIT:
            major, minor = struct.unpack_from('<II', data)
            body = struct.pack('<IIIIHHIIHHI', 7, min(minor, 31), 0, 0, 16, 12, 65536, 1, 0, 0, 0) + b'\0' * 28
            return self.reply(unique, body)
        if op in WRITE_OPS:
            return self.reply(unique, err=errno.EROFS)
        if path is None:
            return self.reply(unique, err=errno.ESTALE)
        if op == LOOKUP:
            name = data.split(b'\0', 1)[0].decode(errors='surrogateescape')
            kind = self.fs.lookup(path, name)
            if kind is None:
                return self.reply(unique, err=errno.ENOENT)
            ino = self.nodeid(path + (name,))
            return self.reply(unique, struct.pack('<QQQQII', ino, 0, 0, 0, 0, 0) + self.attr(ino, kind))
        if op == GETATTR:
            kind = self.what(path)
            if kind is None:
                return self.reply(unique, err=errno.ENOENT)
            return self.reply(unique, struct.pack('<QII', 0, 0, 0) + self.attr(nid, kind))
        if op == READLINK:
            kind = self.what(path)
            if kind is None or kind[0] != 'link':
                return self.reply(unique, err=errno.EINVAL if kind else errno.ENOENT)
            return self.reply(unique, kind[1].encode(errors='surrogateescape'))
        if op == OPENDIR:
            ents = self.fs.entries(path)
            if ents is None:
                return self.reply(unique, err=errno.ENOENT)
            lst = [('.', 4, nid), ('..', 4, 1)]
            for n, k in ents.items():
                lst.append((n, {'dir': 4, 'file': 8}.get(k[0], 10), self.nodeid(path + (n,))))
            fh, self.nfh = self.nfh, self.nfh + 1
            self.dirs[fh] = lst
            return self.reply(unique, struct.pack('<QII', fh, 0, 0))
        if op == READDIR:
            fh, off, size = struct.unpack_from('<QQI', data)
            out = b''
            lst = self.dirs.get(fh, [])
            for k in range(off, len(lst)):
                n, typ, ino = lst[k]
                nb = n.encode(errors='surrogateescape')
                ent = struct.pack('<QQII', ino, k + 1, len(nb), typ) + nb
                ent += b'\0' * (-len(ent) % 8)
                if len(out) + len(ent) > size:
                    break
                out += ent
            return self.reply(unique, out)
        if op == RELEASEDIR:
            fh = struct.unpack_from('<Q', data)[0]
            self.dirs.pop(fh, None)
            return self.reply(unique)
        if op == STATFS:
            return self.reply(unique, struct.pack('<QQQQQIIII', 0, 0, 0, 0, 0, 4096, 255, 4096, 0) + b'\0' * 24)
        if op == ACCESS:
            mask = struct.unpack_from('<I', data)[0]
            return self.reply(unique, err=errno.EROFS if mask & 2 else 0)
        if op == OPEN:
            kind = self.what(path)
            if kind is None or kind[0] != 'file':
                return self.reply(unique, err=errno.EISDIR if kind == ('dir', None) else errno.ENOENT)
            if struct.unpack_from('<I', data)[0] & os.O_ACCMODE != os.O_RDONLY:
                return self.reply(unique, err=errno.EROFS)
            b = self.fs.read(kind[1])
            if b is None:
                return self.reply(unique, err=errno.ENOENT)
            fh, self.nfh = self.nfh, self.nfh + 1
            self.files[fh] = b
            return self.reply(unique, struct.pack('<QII', fh, FOPEN_DIRECT_IO, 0))
        if op == READ:
            fh, off, size = struct.unpack_from('<QQI', data)
            b = self.files.get(fh)
            return self.reply(unique, err=errno.EBADF) if b is None else self.reply(unique, b[off:off + size])
        if op == RELEASE:
            self.files.pop(struct.unpack_from('<Q', data)[0], None)
            return self.reply(unique)
        if op in (GETXATTR, LISTXATTR):
            return self.reply(unique, err=errno.ENOSYS)
        return self.reply(unique, err=errno.ENOSYS)

    def serve(self, log=None):
        """Answer requests until the mount is gone (ENODEV) or DESTROY. Exceptions in one request become EIO."""
        while True:
            try:
                buf = os.read(self.fd, BUFSIZE)
            except OSError as e:
                if e.errno in (errno.ENOENT, errno.EINTR, errno.EAGAIN):
                    continue
                if e.errno == errno.ENODEV:
                    return
                raise
            if len(buf) < IN_HDR.size:
                continue
            ln, op, unique, nid = IN_HDR.unpack_from(buf)[:4]
            data = buf[IN_HDR.size:ln]
            if op == DESTROY:
                self.reply(unique)
                return
            if op in NO_REPLY:
                continue
            try:
                self.handle(op, unique, nid, data)
            except Exception as e:      # one bad request must not take the mount down
                if log:
                    log(f'error: request {op} on {self.paths.get(nid)}: {type(e).__name__}: {e}')
                try:
                    self.reply(unique, err=errno.EIO)
                except OSError:
                    pass
