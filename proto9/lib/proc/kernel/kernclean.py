# kernclean.py: what a kernel takes away from an instance P when its proc ends -- the entries that accept requests, by name.
# "Cleanup when a proc ends" in aos-spec/proc/kernel (main-restart; the places in main-detail): P/.sock, P/.in, P/.out;
# P/<name>.sock|.in|.out; P/<name>/.sock|.in|.out, never below P/kernel/procs. At a .sock name a unix socket or a regular
# file goes (a sock can be a pointer file, "sock" in the details of aos-spec/base/req); at .in and .out only a FIFO;
# folders and links stay. Opened through folder fds, never through a link the proc put there (kernfd.py).
import os, stat

SOCK, IN, OUT = '.sock', '.in', '.out'
SUFFIXES = (SOCK, IN, OUT)


def _goes(name, mode):
    """Is the entry name (its lstat mode) one to take away?"""
    if name.endswith(SOCK):
        return stat.S_ISSOCK(mode) or stat.S_ISREG(mode)
    return stat.S_ISFIFO(mode)


def _drop(dfd, n, p, gone):
    try:
        m = os.stat(n, dir_fd=dfd, follow_symlinks=False).st_mode
    except OSError:
        return
    if _goes(n, m):
        try:
            os.unlink(n, dir_fd=dfd)
            gone.append(p)
        except OSError:
            pass


def cleanup_entries(X):
    """Take away the entries the proc that ended left on its instance X (the two levels above). Not there is fine.
    -> the paths taken away."""
    gone = []
    try:
        xfd = os.open(X, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError:
        return gone
    try:
        for n in sorted(os.listdir(xfd)):
            p = os.path.join(X, n)
            if n.endswith(SUFFIXES):      # P/.sock and P/<name>.sock alike
                _drop(xfd, n, p, gone)
            try:
                sfd = os.open(n, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=xfd)
            except OSError:
                continue      # not a folder, or a link
            try:
                for suf in SUFFIXES:
                    _drop(sfd, suf, os.path.join(p, suf), gone)
            finally:
                os.close(sfd)
    finally:
        os.close(xfd)
    return gone
