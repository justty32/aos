# aoslog.py: a proc's log (from aoslib.py, 12-09) -- the log line "<time> <domain>: ..." (proc rules 11, 14), trimming X/log (rule 13), opening it for a proc or a daemon (rule 12; never through a link, line alt-ns-1212b), X log's tail (rule 16).
import fcntl, os, sys, time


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


class LogRefused(Exception):
    """X/log is not a plain file of its own (a link, a FIFO, a folder, a hard link, ...): it was not opened (English:
    which path, what it is, how to fix it)."""


def trim_fd(fd, size):
    """proc rule 13: over 1 MiB -> keep only the last 64 KiB, starting at a whole line (in place on the open file fd,
    not opened for appending yet: the inode stays, so whoever has it open for appending goes on)."""
    if size <= LOG_MAX:
        return
    b = os.pread(fd, LOG_KEEP, size - LOG_KEEP)
    i = b.find(b'\n')
    b = b[i + 1:] if i >= 0 else b''
    os.pwrite(fd, b, 0)
    os.ftruncate(fd, len(b))


def log_refusal(path, how):
    return LogRefused(f'{path} is {how}: a proc\'s log must be a plain file with one name, and it is never opened '
                      f'through a link (whoever can write that folder may have put it there to make the one starting '
                      f'the proc write elsewhere). Nothing was written. Move it away (mv {path} {path}.bad) and start '
                      f'it again.')


def open_proc_log(path, domain, target):
    """proc rules 12, 13: the one who starts a proc opens its X/log (the name with no extension; appending, O_APPEND;
    mode 0600), trims it (rule 13), writes the separator line "<time> <domain>: starting <target>", and gives back the open
    file (binary; read and write: its offset is where this start's lines begin). X/log itself is never followed (a link
    there is refused, not written through) and must be a plain file with one name (a FIFO would hang the opener, a hard
    link is another file's too): else LogRefused, nothing written (line alt-ns-1212b)."""
    import stat
    d, n = os.path.split(path)
    dfd = os.open(d or '.', os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        try:
            fd = os.open(n, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, 0o600, dir_fd=dfd)
        except OSError as e:
            try:
                st = os.stat(n, dir_fd=dfd, follow_symlinks=False)
            except OSError:
                raise e
            m = st.st_mode
            if stat.S_ISLNK(m):
                raise log_refusal(path, f'a symbolic link (to {os.readlink(n, dir_fd=dfd)})')
            raise log_refusal(path, 'a folder' if stat.S_ISDIR(m) else 'a socket' if stat.S_ISSOCK(m) else
                              f'not a plain file ({e.strerror})')
    finally:
        os.close(dfd)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise log_refusal(path, 'a FIFO' if stat.S_ISFIFO(st.st_mode) else 'not a plain file')
        if st.st_nlink != 1:
            raise log_refusal(path, f'a file with {st.st_nlink} names (a hard link)')
        trim_fd(fd, st.st_size)
        fl = fcntl.fcntl(fd, fcntl.F_GETFL)
        fcntl.fcntl(fd, fcntl.F_SETFL, (fl & ~os.O_NONBLOCK) | os.O_APPEND)
        os.fchmod(fd, 0o600)
        os.lseek(fd, 0, os.SEEK_END)
        f = os.fdopen(fd, 'ab', buffering=0)
    except BaseException:
        os.close(fd)
        raise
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
