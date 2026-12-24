# aos_box.py: which paths lie in an instance shut in a namespace, and what may be run or connected to there from outside.
# Everything under such an instance is written by the agent in it, so nothing there is read to decide what runs out here; only the
# record ns/list.json, which the kernel writes and which is read only inside, is read ("The record is at X/ns/list.json" in aos-spec/proc/ns).
# A record that limits only mem and cpu shuts nothing in: the instance holding it is like any other.
import errno
import os
import re
import stat

import aos_path

INSTANCE = re.compile(r'.*/kernel/procs/[^/]+')
PROGRAMS = {'eca': 'eca-attach', 'agent/mail': 'mail-exec'}     # a folder of an instance -> the program of the install run for it
MOUNTINFO = '/proc/self/mountinfo'
HOPS = 40
REALS = 8      # "real" in aos-spec/base follows @real at most this often
LIMITS = ('mem', 'cpu')      # the keys of a list that only limits: no box
KEPT = 'kept'      # ns/kept: the mark a kernel leaves in the instance of a proc shut in that it moved out of kernel/procs/ ("kernel rm --keep")
RECORD_MAX = 1 << 20      # bytes of ns/list.json read; a longer one counts as shut in


def under(p, b):
    return p == b or p.startswith(b.rstrip('/') + '/')


def limits_only(m):
    """Does the list m only limit mem and cpu (so it shuts nothing in)? An empty one does not."""
    return isinstance(m, dict) and bool(m) and all(k in LIMITS for k in m)


def record_shuts(inst):
    """Does the record inst/ns/list.json say the instance inst is shut in? False: none is there, or it is a list of limits only.
    True also for one that cannot be read as that: a link, not a plain file, too big, not JSON, not an object."""
    path = os.path.join(inst, 'ns', 'list.json')
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if not stat.S_ISREG(st.st_mode) or st.st_size > RECORD_MAX:
        return True
    import json      # only when a record is there: this module is loaded on every exec
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
        with os.fdopen(fd, 'rb') as fh:
            if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
                return True
            data = fh.read(RECORD_MAX + 1)
        return len(data) > RECORD_MAX or not limits_only(json.loads(data))
    except (OSError, ValueError, RecursionError):
        return True


def is_instance(p):
    """Is the real path p the instance of a proc: where a kernel has them, or one kept elsewhere (KEPT)? A folder that only looks so is no harm: its record decides."""
    return bool(INSTANCE.fullmatch(p)) or os.path.lexists(os.path.join(p, 'ns', KEPT))


def kept(p):
    """Does the real path p lie in the instance of a proc shut in that was kept elsewhere (KEPT)? Links in there are the agent's."""
    while p != '/':
        if os.path.lexists(os.path.join(p, 'ns', KEPT)) and record_shuts(p):
            return True
        p = os.path.dirname(p) or '/'
    return False


def _mounts():
    """The caller's mount points; none where there is no mountinfo (not Linux)."""
    try:
        with open(MOUNTINFO, 'rb') as fh:
            rows = fh.read().split(b'\n')
    except OSError:
        return set()
    return {os.fsdecode(re.sub(rb'\\([0-7]{3})', lambda m: bytes([int(m.group(1), 8)]), f[4]))
            for f in (r.split(b' ') for r in rows) if len(f) > 4}


def _boxes(p):
    """The shut-in instances over the real path p, innermost first. One whose ns folder is a mount in the caller's own view is
    left out: the caller is inside it, where running its programs changes nothing."""
    mounts = None
    while True:
        if is_instance(p) and record_shuts(p):
            mounts = _mounts() if mounts is None else mounts
            if os.path.join(p, 'ns') not in mounts:
                yield p
        up = os.path.dirname(p)
        if up == p:
            return
        p = up


def walk(p):
    """-> (the real path of p, the boxes that hold it), resolved by hand in one pass. The boxes are those over where p ends
    and those locked on the way: a link lying in a box is the agent's to choose, so following it (or a ".." in its text)
    does not get out of that box; a ".." typed in p does. OSError: cannot tell (no cwd for a relative p, too many links)."""
    done = '/' if p.startswith('/') else os.getcwd()
    todo = [(n, False) for n in p.split('/')]
    locked, hops = set(), 0
    while todo:
        n, linked = todo.pop(0)
        if n in ('', '.'):
            continue
        if n == '..':
            if linked:
                locked.update(_boxes(done))
            done = os.path.dirname(done)
            continue
        q = os.path.join(done, n)
        try:
            to = os.readlink(q)
        except OSError:
            done = q
            continue
        hops += 1
        if hops > HOPS:
            raise OSError(errno.ELOOP, 'too many links', p)
        locked.update(_boxes(done))
        done = '/' if to.startswith('/') else done
        todo[:0] = [(m, True) for m in to.split('/')]
    return done, locked | set(_boxes(done))


def _stands_for(real):
    """The path that real, a node of aos-mount or in one, stands for: the text of the link @real nearest above it, not what
    that resolves to, so that the links it goes through count. None when there is no @real."""
    a, rest = real, []
    while a != os.path.dirname(a):
        at = os.path.join(a, '@real')
        if os.path.islink(at):
            return os.path.join(a, os.readlink(at), *rest)
        a, n = os.path.split(a)
        rest.insert(0, n)
    return None


def _where(p):
    """walk(p), and when no box holds it, of what it stands for (@real may lead to another @real: at most REALS times)."""
    real, boxes = walk(p)
    for _ in range(REALS):
        to = None if boxes else _stands_for(real)
        if to is None:
            return real, boxes
        real, boxes = walk(to)
    if boxes or _stands_for(real) is None:
        return real, boxes
    raise OSError(errno.ELOOP, 'too many @real', p)


def place(p):
    """None when p is not shut in, else (real path, innermost box, escaped: it lies outside a box that holds it, so nothing
    is run or connected to for it). When that cannot be told: (p, None, True)."""
    try:
        real, boxes = _where(p)
    except OSError:
        return p, None, True
    if not boxes:
        return None
    return real, max(boxes, key=len), not all(under(real, b) for b in boxes)


def program(d):
    """The program of the install run for the folder d of an instance, or None. d must be real (no link on the way): nothing
    in the instance is read, and nothing there picks."""
    for key, name in PROGRAMS.items():
        tail = '/' + key
        if d.endswith(tail) and INSTANCE.fullmatch(d[:-len(tail)]) and os.path.realpath(d) == d and os.path.isdir(d):
            return aos_path.prog(name)
    return None


def named(p):
    """Does p, by its name alone, stand where the install has a program for a folder of an instance (PROGRAMS)? Unlike program
    also when nothing is there, or a link or a file: the agent in the instance can move its folder away. True when that cannot be told."""
    for key in PROGRAMS:
        if p.endswith('/' + key):
            up = p[:-len(key) - 1]
            try:
                return bool(INSTANCE.fullmatch(up) or INSTANCE.fullmatch(_where(up)[0]))
            except OSError:
                return True
    return False


def check_fd(fd, path):
    """OSError unless what fd holds (opened as path) lies under every box that path goes into, also through a link from
    outside. The opened file decides: a name can be swapped for a link between a look and an open."""
    boxes = _where(path)[1]
    if boxes:
        at = os.readlink('/proc/self/fd/%d' % fd)
        if not all(under(at, b) for b in boxes):
            raise OSError(f'{path} is not in its own instance ({max(boxes, key=len)}): not followed')


def sock_fd(path):
    """None when path does not go into a shut-in instance. Else an O_PATH fd of the unix socket path leads to, checked (check_fd),
    so that what was checked is what gets connected to; OSError otherwise (a pointer file there too)."""
    if not hasattr(os, 'O_PATH') or not _where(path)[1]:
        return None
    fd = os.open(path, os.O_PATH)
    try:
        if not stat.S_ISSOCK(os.fstat(fd).st_mode):
            raise OSError(f'{path} is not a socket (in a shut-in instance nothing else is connected to): not followed')
        check_fd(fd, path)
    except OSError:
        os.close(fd)
        raise
    return fd
