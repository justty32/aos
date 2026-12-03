"""P's own aos half (12-03, 4.2): P/.aos/proc -> /proc/PID, P/.aos/agent/use -> ../.., P/.aos/agent/proc ->
../proc, and the declarations decl/aos/agent/sock and decl/aos/proc/persists. Called by install_decl while P
and its .aos levels are writable; P/.aos/proc is removed again at teardown (it is there only while alive)."""
import os
import stat

from core.errors import SetupError
from core.place_proc import DIR_MODE, DIR_OPEN_MODE

SELF_DIRS = (".aos/agent", ".aos/decl/aos/agent", ".aos/decl/aos/proc")
PROC = ".aos/proc"
LINKS = ((".aos/agent/use", "../.."), (".aos/agent/proc", "../proc"))
SOCK_DECL = ".aos/decl/aos/agent/sock"
SOCK_TEXT = b"aos-agent-sock\n"
PERSISTS = ".aos/decl/aos/proc/persists"


def put_link(dfd, rel, target):
    """rel -> target, replaced atomically (a link left by a killed agent is overwritten)."""
    tmp = os.path.join(os.path.dirname(rel), ".%s.new" % os.path.basename(rel))
    try:
        os.unlink(tmp, dir_fd=dfd)
    except FileNotFoundError:
        pass
    os.symlink(target, tmp, dir_fd=dfd)
    os.replace(tmp, rel, src_dir_fd=dfd, dst_dir_fd=dfd)


def make_dirs(a):
    dfd = a.dir_fd
    for d in SELF_DIRS:
        try:
            st = os.stat(d, dir_fd=dfd, follow_symlinks=False)
        except FileNotFoundError:
            os.mkdir(d, DIR_OPEN_MODE, dir_fd=dfd)
            continue
        if not stat.S_ISDIR(st.st_mode):
            raise SetupError("%s/%s exists and is not a directory; not touching it" % (a.dir, d))
        os.chmod(d, DIR_OPEN_MODE, dir_fd=dfd)


def install_self(a, put_file, mode):
    """The links and the two declarations; .aos is still writable here. The new levels end 0500."""
    dfd = a.dir_fd
    make_dirs(a)
    put_link(dfd, PROC, "/proc/%d" % os.getpid())
    for rel, target in LINKS:
        put_link(dfd, rel, target)
    put_file(a, SOCK_DECL, SOCK_TEXT, mode)
    persists = os.path.join(a.agent_dir, "") if a.agent_dir else ""
    put_file(a, PERSISTS, os.fsencode(persists) + b"\n", mode)
    for d in reversed(SELF_DIRS):
        os.chmod(d, DIR_MODE, dir_fd=dfd)


def remove_proc_link(a):
    """P/.aos/proc goes when the agent stops (a --dir P stays; the default P is removed whole). Never raises."""
    if a.dir_fd is None:
        return
    try:
        os.chmod(".aos", DIR_OPEN_MODE, dir_fd=a.dir_fd)
        try:
            if os.readlink(PROC, dir_fd=a.dir_fd) == "/proc/%d" % os.getpid():
                os.unlink(PROC, dir_fd=a.dir_fd)
        finally:
            os.chmod(".aos", DIR_MODE, dir_fd=a.dir_fd)
    except OSError:
        pass
