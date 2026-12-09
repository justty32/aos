"""The per-process directory in its default place: $XDG_RUNTIME_DIR/aos/proc/PID (or $TMPDIR/aos-UID/proc/PID);
made new and locked, removed on a clean stop; ones left by killed agents are removed by the next agent."""
import fcntl
import os
import stat
import tempfile

from core.errors import SetupError
from core.text import log, os_error

MARKER = ".aos/agentd"                    # left by agentd in a directory it set up; later starts require it
MARKER_TEXT = b"This directory was set up by agentd.py (agent-sock-1202) and belongs to a resident agent.\n"
DIR_MODE, DIR_OPEN_MODE = 0o500, 0o700    # read+search; writable only during setup/teardown
RUNTIME_MODE = 0o700


def runtime_base():
    """(path, open fd, note) of the directory that holds per-process directories: $XDG_RUNTIME_DIR/aos/proc, or
    $TMPDIR/aos-UID/proc (TMPDIR usually /tmp) when XDG_RUNTIME_DIR is unset or unusable; note says why then.
    Missing levels are made owner-only. Raises SetupError."""
    uid, note = os.getuid(), None
    x = os.environ.get("XDG_RUNTIME_DIR")
    if not x:
        note = "XDG_RUNTIME_DIR is not set"
    elif not os.path.isabs(x):
        note = "XDG_RUNTIME_DIR (%s) is not an absolute path" % x
    else:
        try:
            st = os.stat(x)
            if not stat.S_ISDIR(st.st_mode) or st.st_uid != uid or st.st_mode & 0o022:
                note = "XDG_RUNTIME_DIR (%s) is not a directory of yours that only you can write" % x
        except OSError as e:
            note = "XDG_RUNTIME_DIR (%s): %s" % (x, e.strerror or e)
    if note is None:
        root, levels = x, [("aos", 0o022), ("proc", 0o022)]
    else:                                            # a shared place: the first level must be ours alone
        root, levels = tempfile.gettempdir(), [("aos-%d" % uid, 0o077), ("proc", 0o022)]
    path = root
    try:
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    except OSError as e:
        raise SetupError("cannot open %s: %s" % (root, e.strerror or e))
    for name, bad in levels:
        path = os.path.join(path, name)
        try:
            try:
                os.mkdir(name, RUNTIME_MODE, dir_fd=fd)
            except FileExistsError:
                pass
            nfd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
        except OSError as e:
            os.close(fd)
            raise SetupError("cannot use %s for the per-process directory: %s (a symbolic link or not a directory?)"
                             % (path, e.strerror or e))
        os.close(fd)
        fd = nfd
        st = os.fstat(fd)
        if st.st_uid != uid or st.st_mode & bad:
            os.close(fd)
            raise SetupError("%s is not yours alone (owner uid %d, mode %o); refusing to put the per-process "
                             "directory there" % (path, st.st_uid, stat.S_IMODE(st.st_mode)))
    return path, fd, note


def remove_tree(parent_fd, name):
    """rm -rf of parent_fd/name (a directory; read-only levels are made writable first). No symlink is followed."""
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent_fd)
    try:
        os.fchmod(fd, 0o700)
        for e in os.listdir(fd):
            if stat.S_ISDIR(os.stat(e, dir_fd=fd, follow_symlinks=False).st_mode):
                remove_tree(fd, e)
            else:
                os.unlink(e, dir_fd=fd)
    finally:
        os.close(fd)
    os.rmdir(name, dir_fd=parent_fd)


def remove_dir(base_fd, name):
    """rm -rf of a per-process directory: first renamed to .PID.dead (a name agentd uses only for this), then
    removed. A removal cut short (killed) leaves a name the next agent removes (review 3, L2), and the PID name is
    free at once, so a new agent with the same PID never loses its new directory to this removal (L10)."""
    dead = ".%s.dead" % name.strip(".").split(".")[0]
    try:
        os.rename(name, dead, src_dir_fd=base_fd, dst_dir_fd=base_fd)
    except OSError:
        dead = name
    remove_tree(base_fd, dead)


def release_writers(dir_fd):
    """A writer blocked in open() on a dead agent's named pipe would wait forever once the pipe is removed:
    open each pipe for reading once (and close it), so such a writer's open returns and its write fails (EPIPE)."""
    try:
        names = [n for n in os.listdir(dir_fd) if n.endswith(".in")]
    except OSError:
        names = []
    for name in names:
        try:
            if stat.S_ISFIFO(os.stat(name, dir_fd=dir_fd, follow_symlinks=False).st_mode):
                os.chmod(name, 0o600, dir_fd=dir_fd)         # checked: a pipe, not a link
                os.close(os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dir_fd))
        except OSError:
            pass


def clean_stale(base_fd, base):
    """Remove per-process directories left by agents that are gone (killed): one is in use exactly while its
    agent holds the lock on it, so an unlocked one is stale (a dead PID, or a PID now used by another process).
    Only names agentd makes (PID, .PID.new, .PID.dead); only ones that carry the agentd marker or are empty (a
    .PID.dead one always goes: agentd renamed it so to remove it)."""
    try:
        names = os.listdir(base_fd)
    except OSError:
        return
    for name in names:
        tmp = name.startswith(".") and name.endswith(".new") and name[1:-4].isdigit()
        dead = name.startswith(".") and name.endswith(".dead") and name[1:-5].isdigit()
        if not (name.isdigit() or tmp or dead):
            continue
        if tmp and int(name[1:-4]) != os.getpid() and os.path.exists("/proc/%s" % name[1:-4]):
            continue                                 # perhaps being made right now: not even locked (L6)
        try:
            fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=base_fd)
        except OSError:
            continue
        try:
            if os.fstat(fd).st_uid != os.getuid():
                continue
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                continue                             # a live agent holds it
            try:
                ours = stat.S_ISREG(os.stat(MARKER, dir_fd=fd, follow_symlinks=False).st_mode)
            except OSError:
                ours = False
            ours = ours or dead or not os.listdir(fd)
            if not ours:
                log("leaving %s/%s alone: not locked, but no %s in it" % (base, name, MARKER))
                continue
            release_writers(fd)
            remove_dir(base_fd, name)
            log("removed %s/%s, left by an agent that is gone" % (base, name))
        except OSError as e:
            log("could not remove %s/%s: %s" % (base, name, os_error(e)))
        finally:
            os.close(fd)


def make_proc_dir(a):
    """$XDG_RUNTIME_DIR/aos/proc/PID (or the fallback), new and locked; stale ones are cleaned first. It is
    made as .PID.new and renamed once locked, so a PID-named directory is always locked while in use."""
    base, a.base_fd, note = runtime_base()
    if note:
        log("%s; the per-process directory goes under %s" % (note, base))
    clean_stale(a.base_fd, base)
    name = str(os.getpid())
    tmp = ".%s.new" % name
    try:
        os.mkdir(tmp, DIR_OPEN_MODE, dir_fd=a.base_fd)
        fd = os.open(tmp, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=a.base_fd)
    except OSError as e:
        raise SetupError("cannot make %s: %s" % (os.path.join(base, tmp), e.strerror or e))
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.rename(tmp, name, src_dir_fd=a.base_fd, dst_dir_fd=a.base_fd)
    except OSError as e:
        os.close(fd)
        try:
            os.rmdir(tmp, dir_fd=a.base_fd)
        except OSError:
            pass
        raise SetupError("cannot make %s: %s" % (os.path.join(base, name), e.strerror or e))
    a.dir, a.dir_fd = os.path.join(base, name), fd


def teardown_proc_dir(a, loop=None, mode=DIR_MODE):
    """Remove sock and pipes; the default per-process directory is removed entirely, a --dir one is left
    with mode (only if this agent changed it). Never raises."""
    if a.dir_fd is None or not (a.proc_touched or a.dir_arg is None):
        return
    try:
        os.fchmod(a.dir_fd, DIR_OPEN_MODE)
    except OSError as e:
        log("cannot make %s writable to clean up: %s" % (a.dir, e))
    remove_runtime_files(a, loop)
    if a.dir_arg is not None:
        from core import self_links                  # here: self_links imports this module
        self_links.remove_proc_link(a)
        try:
            os.fchmod(a.dir_fd, mode)
        except OSError:
            pass
        return
    name = os.path.basename(a.dir)
    try:
        if os.path.samestat(os.stat(name, dir_fd=a.base_fd, follow_symlinks=False), os.fstat(a.dir_fd)):
            remove_dir(a.base_fd, name)
    except OSError as e:
        log("could not remove %s: %s" % (a.dir, os_error(e)))


def remove_runtime_files(a, loop):
    """Remove sock and the pipes (only the inodes we made). Never raises."""
    if a.sock is not None:
        try:
            a.sock.close()
        except OSError:
            pass
    if a.sock_ino is not None and a.dir_fd is not None:
        try:
            if os.stat("sock", dir_fd=a.dir_fd, follow_symlinks=False).st_ino == a.sock_ino:
                os.unlink("sock", dir_fd=a.dir_fd)
        except OSError as e:
            if not isinstance(e, FileNotFoundError):
                log("could not remove sock: %s" % e)
    for f in a.fifos:
        try:
            f.close(loop)
        except Exception as e:
            log("closing %s: %r" % (f.name, e))
