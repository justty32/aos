# aos_logfind.py: finding X's log (log, then log.*), adding one line to it, and its tail -- what the readers of a log use.
# "Finding the file" and "How to read it" in aos-spec/proc/log; aos_log (the writing side) offers these names too.
import os


LOG_SHOW_LINES, LOG_SHOW_BYTES = 20, 1024     # "How to read it" in aos-spec/proc/log


LOG_FIRST = ('log', 'log.json', 'log.md', 'log.txt')       # "Finding the file" in aos-spec/proc/log: the order, then the other log.* sorted


def find_log(root):
    """X's log ("Finding the file" in aos-spec/proc/log) is X/log or X/log.<anything> (a plain file, not followed through a link); several there:
    log > log.json > log.md > log.txt > the other log.* (sorted). A log under another name (--log out.txt) is not found.
    -> its path, or None."""
    import stat
    try:
        names = os.listdir(root)
    except (OSError, TypeError):
        return None
    got = []
    for n in names:
        if n != 'log' and not n.startswith('log.'):
            continue
        try:
            if stat.S_ISREG(os.lstat(os.path.join(root, n)).st_mode):
                got.append(n)
        except OSError:
            pass
    if not got:
        return None
    got.sort(key=lambda n: (LOG_FIRST.index(n) if n in LOG_FIRST else len(LOG_FIRST), n))
    return os.path.join(root, got[0])


def append_log(root, line):
    """One line added to X's log ("Finding the file" in aos-spec/proc/log) only when there is one: never made, never through a link, never a FIFO
    (nothing waits). For the few programs that write X's log themselves. -> True when written."""
    import stat
    p = find_log(root)
    if p is None:
        return False
    try:
        fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError:
        return False
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return False
        os.write(fd, line.encode('utf-8', 'replace'))
        return True
    except OSError:
        return False
    finally:
        os.close(fd)


def log_tail(path):
    """X log prints the last 20 lines ("How to read it" in aos-spec/proc/log); when those are over 1 KB (1024 bytes), only the last 1 KB starting at
    a whole line (when the last line alone is over 1 KB, that line's last 1 KB). -> bytes, or None when there is no file
    (path None: no log found)."""
    if path is None:
        return None
    try:
        with open(path, 'rb') as fh:
            b = fh.read()
    except OSError:
        return None
    lines = b.splitlines(keepends=True)[-LOG_SHOW_LINES:]
    out, n = [], 0
    for x in reversed(lines):
        if n + len(x) > LOG_SHOW_BYTES:
            break
        out.append(x)
        n += len(x)
    if not out and lines:
        return lines[-1][-LOG_SHOW_BYTES:]
    return b''.join(reversed(out))
