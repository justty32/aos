"""--dir DIR: the per-process directory in a fixed place. New or empty the first time (then it gets the marker
.aos/agentd); later starts need the marker; locked while in use; left read-only after a stop."""
import errno
import fcntl
import json
import os
import socket
import stat

from core.errors import SetupError
from core.place_proc import DIR_MODE, DIR_OPEN_MODE, MARKER
from core.text import jline


def open_fixed_dir(a):
    """--dir: open (make if missing) and lock it. True when it is new or empty."""
    created = False
    try:
        os.mkdir(a.dir, DIR_OPEN_MODE)        # never follows a symlink: an existing link is EEXIST
        created = True
    except FileExistsError:
        pass
    except FileNotFoundError:
        os.makedirs(os.path.dirname(a.dir), exist_ok=True)
        os.mkdir(a.dir, DIR_OPEN_MODE)
        created = True
    try:
        fd = os.open(a.dir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as e:
        if os.path.islink(a.dir):
            raise SetupError("%s is a symbolic link; give the directory it points to (agentd does not follow "
                             "a link as the last part of --dir)" % a.dir)
        if e.errno == errno.ENOTDIR:
            raise SetupError("%s exists and is not a directory; not touching it" % a.dir)
        raise
    problem = None
    st = os.fstat(fd)
    if st.st_uid != os.getuid():
        problem = "%s is owned by uid %d, not by you (uid %d); refusing to use it" % (a.dir, st.st_uid,
                                                                                       os.getuid())
    elif st.st_mode & 0o022:
        problem = ("%s is writable by group or others (mode %o); refusing to use it. Fix with chmod go-w."
                   % (a.dir, stat.S_IMODE(st.st_mode)))
    else:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)   # held for the process lifetime; no lock file
        except BlockingIOError:
            a.dir_fd = fd
            problem = "%s is owned by a running agent%s; stop it first with %s/ctl stop" % (
                a.dir, owner_hint(a), a.dir)
    if problem is None:
        try:
            fresh = not os.listdir(fd)
            if not fresh and not has_marker(fd):
                problem = ("%s is not empty and was not set up by agentd (no %s in it); not touching it. "
                           "Give a new or empty directory." % (a.dir, MARKER))
        except OSError as e:
            problem = "cannot list %s: %s" % (a.dir, e.strerror or e)
    if problem:
        os.close(fd)
        a.dir_fd = None
        raise SetupError(problem)
    a.dir_fd = fd
    a.dir_mode0 = DIR_MODE if created else stat.S_IMODE(st.st_mode)
    return fresh


def has_marker(dir_fd):
    """MARKER is a regular file inside a real .aos directory (no symlinks followed)."""
    try:
        fd = os.open(".aos", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dir_fd)
    except OSError:
        return False
    try:
        st = os.stat(os.path.basename(MARKER), dir_fd=fd, follow_symlinks=False)
        return stat.S_ISREG(st.st_mode)
    except OSError:
        return False
    finally:
        os.close(fd)


def owner_hint(a):
    """' (pid N)' of the agent holding the directory, asked over its sock in the oldest request form (so any
    agentd version answers), or ''."""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        with s:
            s.settimeout(2)
            at_dir(a, lambda: s.connect("sock"))
            s.sendall(jline({"op": "ctl", "cmd": "state"}))
            for line in s.makefile("rb"):            # aos_pid since round 11; pid before
                r = json.loads(line)
                if "aos_pid" in r or "pid" in r:
                    return " (pid %s)" % r.get("aos_pid", r.get("pid"))
            return ""
    except (OSError, ValueError, AttributeError):
        return ""


def at_dir(a, fn):
    # bind/connect by a relative name inside the dir: unix socket paths are limited to 107 bytes
    old = os.open(".", os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fchdir(a.dir_fd)
        return fn()
    finally:
        os.fchdir(old)
        os.close(old)
