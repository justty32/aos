# aoslog.py: a proc's log (from aoslib.py, 12-09) -- the log line "<time> <domain>: ..." (proc rules 11, 14), trimming X/log (rule 13), opening it for a proc or a daemon (rule 12), X log's tail (rule 16).
import os, sys, time


LOG_MAX, LOG_KEEP, LOG_SHOW_LINES, LOG_SHOW_BYTES = 1 << 20, 64 << 10, 20, 1024     # proc rules 13, 16


def now_ts():
    """proc rule 14: UTC, written 2026-12-07T14:46:38Z."""
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def logline(domain, msg):
    """proc rules 11, 14: a log line of aos's own programs is "<time> <domain>: <one sentence>", printed on the process's
    own stderr (whoever started it has joined that to X/log). Never the content of a conversation (proc rule 15)."""
    try:
        sys.stderr.write(f'{now_ts()} {domain}: {msg}\n')
        sys.stderr.flush()
    except (OSError, ValueError):
        pass


def trim_log(path):
    """proc rule 13: over 1 MiB -> keep only the last 64 KiB, starting at a whole line (in place: the inode stays, so
    whoever has it open for appending goes on)."""
    try:
        if os.path.getsize(path) <= LOG_MAX:
            return
        with open(path, 'r+b') as fh:
            fh.seek(-LOG_KEEP, os.SEEK_END)
            b = fh.read()
            i = b.find(b'\n')
            b = b[i + 1:] if i >= 0 else b''
            fh.seek(0)
            fh.write(b)
            fh.truncate()
    except OSError:
        pass


def open_proc_log(path, domain, target):
    """proc rules 12, 13: the one who starts a proc opens its X/log (the name with no extension; appending, O_APPEND;
    mode 0600), trims it (rule 13), writes the separator line "<time> <domain>: starting <target>", and gives back the open
    file (binary; its offset is where this start's lines begin)."""
    trim_log(path)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    os.fchmod(fd, 0o600)
    f = os.fdopen(fd, 'ab', buffering=0)
    f.write(f'{now_ts()} {domain}: starting {target}\n'.encode())
    return f


def open_log(path, domain='kernel', target=''):
    """A daemon nobody opened a log for (the top kernel, proc rule 12) joins its own stdout and stderr to its X/log."""
    f = open_proc_log(path, domain, target)
    os.dup2(f.fileno(), 1)
    os.dup2(f.fileno(), 2)
    sys.stderr = open(2, 'w', buffering=1, closefd=False)
    sys.stdout = open(1, 'w', buffering=1, closefd=False)


def log_tail(path):
    """proc rule 16: X log prints the last 20 lines; when those are over 1 KB (1024 bytes), only the last 1 KB starting at
    a whole line (when the last line alone is over 1 KB, that line's last 1 KB). -> bytes, or None when there is no file."""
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
