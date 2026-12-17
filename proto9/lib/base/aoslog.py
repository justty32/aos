# aoslog.py: a proc's log -- the log line, trimming the log, opening it for a proc or a daemon, finding X's log, its tail.
# In aos-spec/proc/log: the line "<time> <domain>: ..." ("Format"), trimming ("Limits"), opening ("Who opens the file";
# never through a link), finding ("Finding the file": log, then log.*), X log's tail ("How to read it"). Nobody keeps a
# log unless asked ("exec --log" in aos-spec/proc/kernel/log: one file name in X's top level): log_name_why checks that
# name, append_log adds a line only to a log that is there.
import fcntl, os, sys, time


LOG_MAX, LOG_KEEP, LOG_SHOW_LINES, LOG_SHOW_BYTES = 1 << 20, 64 << 10, 20, 1024     # "Limits", "How to read it" in aos-spec/proc/log


def now_ts():
    """UTC, written 2026-12-07T14:46:38Z ("Format" in aos-spec/proc/log)."""
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def logline(domain, msg):
    """A log line of aos's own programs ("Where the content comes from", "Format" in aos-spec/proc/log) is "<time> <domain>: <one sentence>", printed on the process's
    own stderr (whoever started it has joined that to X/log). Never the content of a conversation ("What stays out of the log")."""
    try:
        sys.stderr.write(f'{now_ts()} {domain}: {msg}\n')
        sys.stderr.flush()
    except (OSError, ValueError):
        pass


class LogRefused(Exception):
    """X/log is not a plain file of its own (a link, a FIFO, a folder, a hard link, ...): it was not opened (English:
    which path, what it is, how to fix it)."""


def trim_fd(fd, size):
    """Over 1 MiB -> keep only the last 64 KiB, starting at a whole line ("Limits" in aos-spec/proc/log; in place on the open
    file fd, not opened for appending yet: the inode stays, so whoever has it open for appending goes on)."""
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
    """The one who starts a proc opens its X/log ("Who opens the file", "Limits" in aos-spec/proc/log) (the name with no extension; appending, O_APPEND;
    mode 0600), trims it, writes the separator line "<time> <domain>: starting <target>", and gives back the open
    file (binary; read and write: its offset is where this start's lines begin). X/log itself is never followed (a link
    there is refused, not written through) and must be a plain file with one name (a FIFO would hang the opener, a hard
    link is another file's too): else LogRefused, nothing written."""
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
    """A daemon nobody opened a log for (the top kernel; "Who opens the file" in aos-spec/proc/log) joins its own stdout and stderr to its X/log."""
    f = open_proc_log(path, domain, target)
    os.dup2(f.fileno(), 1)
    os.dup2(f.fileno(), 2)
    sys.stderr = open(2, 'w', buffering=1, closefd=False)
    sys.stdout = open(1, 'w', buffering=1, closefd=False)


def log_name_why(name):
    """--log takes one file name in the root's top level (relative, no "/"), never a path ("exec --log" in aos-spec/proc/kernel/log). -> '' when
    name is one, else why not (English)."""
    if name.startswith('/'):
        return (f'--log {name}: an absolute path is not taken; --log takes one file name in the root\'s top level '
                '(e.g. --log log.txt)')
    if '/' in name:
        return (f'--log {name}: a path is not taken (it has "/"); --log takes one file name in the root\'s top level '
                '(e.g. --log log.txt)')
    if name in ('', '.', '..') or '\0' in name or '\n' in name:
        return f'--log {name!r}: not a file name; --log takes one file name in the root\'s top level (e.g. --log log.txt)'
    return ''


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


def devnull_out():
    """Nobody asked for a log ("No log by default", "The kernel's own log" in aos-spec/proc/kernel/log): stdout and stderr go to /dev/null. -> a file to give Popen."""
    return open(os.devnull, 'ab')


def quiet():
    """The top kernel without --log ("The kernel's own log" in aos-spec/proc/kernel/log): its own stdout and stderr go to /dev/null."""
    fd = os.open(os.devnull, os.O_WRONLY)
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    os.close(fd)
    sys.stderr = open(2, 'w', buffering=1, closefd=False)
    sys.stdout = open(1, 'w', buffering=1, closefd=False)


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
