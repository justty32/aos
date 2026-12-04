# kpids.py: pid helpers for aos-kernel -- liveness of a .aos/proc link, /proc numbers vs own numbering (PID namespaces), clone3 into a cgroup.
import ctypes, os, re, signal

libc = ctypes.CDLL(None, use_errno=True)


def live_pid(link):
    """link is a .aos/proc: return the /proc number if it leads to a live, non-zombie process."""
    try:
        m = re.fullmatch(r"/proc/(\d+)", os.readlink(link))
        with open(f"{link}/stat") as f:
            state = f.read().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError):
        return None
    return int(m.group(1)) if m and state not in ("Z", "X") else None


def top_pid(pidfd):
    """the number this process has in the /proc we see (differs from our own numbering inside a PID namespace)."""
    with open(f"/proc/self/fdinfo/{pidfd}") as f:
        return int(re.search(r"^Pid:\s*(-?\d+)", f.read(), re.M).group(1))


def nspid(p):
    with open(f"/proc/{p}/status") as f:
        return re.search(r"^NSpid:\s*(.*)$", f.read(), re.M).group(1).split()


def local_pid(top):
    """/proc number -> our own pid numbering; None if that process is not in our PID namespace tree."""
    lvl = len(nspid("self")) - 1
    try:
        ids = nspid(top)
        fd = os.pidfd_open(int(ids[lvl]))
    except (OSError, IndexError, AttributeError):
        return None
    try:
        return int(ids[lvl]) if top_pid(fd) == top else None
    finally:
        os.close(fd)


class _CloneArgs(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in (
        "flags", "pidfd", "child_tid", "parent_tid", "exit_signal", "stack", "stack_size",
        "tls", "set_tid", "set_tid_size", "cgroup")]


CLONE_INTO_CGROUP = 0x200000000


def fork_into_cgroup(cg):
    """like os.fork(), but the child is born inside cgroup dir cg (clone3 CLONE_INTO_CGROUP):
    no migration afterwards, so no wait for the cgroup write lock. Only for a child that execs soon."""
    fd = os.open(cg, os.O_RDONLY | os.O_DIRECTORY)
    pid = -1
    try:
        ca = _CloneArgs(flags=CLONE_INTO_CGROUP, exit_signal=signal.SIGCHLD, cgroup=fd)
        pid = libc.syscall(435, ctypes.byref(ca), ctypes.sizeof(ca))
        if pid < 0:
            e = ctypes.get_errno()
            raise OSError(e, f"clone3: {os.strerror(e)}")
        return pid
    finally:
        if pid != 0:
            os.close(fd)
