"""e2e_ops.py - helpers of e2e.py (kept apart so each file stays under 300 lines): a process's I/O and CPU
counters from /proc, and inotify rows counted as logical write operations."""
import collections
import os


def proc_io(pid):
    with open("/proc/%d/io" % pid) as f:
        return {k: int(v) for k, v in (line.split(": ") for line in f)}


def cpu_ticks(pid):
    with open("/proc/%d/stat" % pid) as f:
        fields = f.read().rsplit(")", 1)[1].split()
    return int(fields[11]) + int(fields[12]), int(fields[17])        # utime+stime, num_threads


def run_ns(pid):
    with open("/proc/%d/schedstat" % pid) as f:                       # time on CPU, nanoseconds
        return int(f.read().split()[0])


def ops(rows):
    """Logical write operations, same rules as fsm-writes-1202's ops.py, plus MODIFY."""
    n = collections.Counter()
    for where, m, p in rows:
        base, isdir = os.path.basename(p), "ISDIR" in m
        if "|" in m and not isdir:
            continue
        kind = None
        if m.startswith("MOVED_TO"):
            kind = "replace"
        elif m == "CLOSE_WRITE" and not base.startswith("."):
            kind = "inplace"
        elif m == "MODIFY":
            kind = "modify"
        elif m.startswith("DELETE") and not m.startswith("DELETE_SELF"):
            kind = "unlink"
        elif m.startswith("CREATE") and isdir:
            kind = "mkdir"
        if kind:
            n[(where, kind)] += 1
    return n
