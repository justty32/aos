# aos_log.py: a proc's log -- the log line, trimming the log, opening it for a proc or a daemon (finding X's log and its tail: aos_logfind).
# In aos-spec/proc/log: the line "<time> <domain>: ..." ("Format"), trimming ("Limits"), opening ("Who opens the file";
# never through a link), finding ("Finding the file": log, then log.*), X log's tail ("How to read it"). Nobody keeps a
# log unless asked ("exec --log" in aos-spec/proc/kernel/log: one file name in X's top level): log_name_why checks that
# name, append_log adds a line only to a log that is there.
import fcntl, json, os, stat, sys

from aos_time import utc_iso
# moved to aos_logfind; callers still reach them as aos_log.<name> (and aos_lib's L.<name>)
from aos_logfind import LOG_FIRST, LOG_SHOW_LINES, LOG_SHOW_BYTES, find_log, append_log, log_tail


LOG_MAX, LOG_KEEP = 1 << 20, 64 << 10     # "Limits" in aos-spec/proc/log


def log_limits(conf_path):
    """"Limits" in aos-spec/proc/log: "log_max" and "log_keep" (bytes) of a kernel's conf.json; max 0 = never cut.
    -> (max, keep, a note for the kernel's log or ''). No file or key: the default, silently."""
    try:
        with open(conf_path, encoding='utf-8', opener=lambda p, fl: os.open(p, fl | os.O_NONBLOCK)) as fh:
            d = json.load(fh) if stat.S_ISREG(os.fstat(fh.fileno()).st_mode) else None
    except FileNotFoundError:
        return LOG_MAX, LOG_KEEP, ''
    except (OSError, ValueError, RecursionError) as x:
        return LOG_MAX, LOG_KEEP, f'{conf_path} cannot be read ({x}): logs keep the default limits'
    out, bad = [], []
    for key, default in (('log_max', LOG_MAX), ('log_keep', LOG_KEEP)):
        v = d.get(key, default) if isinstance(d, dict) else default
        if type(v) is not int or v < 0:
            bad.append(f'"{key}" is {json.dumps(v)}')
            v = default
        out.append(v)
    note = f'{conf_path}: {", ".join(bad)}, not a whole number of bytes, 0 or more: the default is used' if bad else ''
    return out[0], out[1], note


def now_ts():
    """UTC, written 2026-12-07T14:46:38Z ("Format" in aos-spec/proc/log)."""
    return utc_iso()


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


def trim_fd(fd, size, limits=None):
    """Over max (1 MiB) -> keep only the last keep (64 KiB) bytes, starting at a whole line ("Limits" in aos-spec/proc/log; in
    place on the open file fd, not opened for appending yet: the inode stays, so whoever has it open for appending goes on).
    limits: what log_limits gave."""
    most, keep = limits[:2] if limits else (LOG_MAX, LOG_KEEP)
    if not most or size <= most:
        return
    keep = min(keep, most)
    b = os.pread(fd, keep, size - keep)
    i = b.find(b'\n')
    b = b[i + 1:] if i >= 0 else b''
    os.pwrite(fd, b, 0)
    os.ftruncate(fd, len(b))


def log_refusal(path, how):
    return LogRefused(f'{path} is {how}: a proc\'s log must be a plain file with one name, and it is never opened '
                      f'through a link (whoever can write that folder may have put it there to make the one starting '
                      f'the proc write elsewhere). Nothing was written. Move it away (mv {path} {path}.bad) and start '
                      f'it again.')


def open_proc_log(path, domain, target, limits=None):
    """The one who starts a proc opens its X/log ("Who opens the file", "Limits" in aos-spec/proc/log) (the name with no extension; appending, O_APPEND;
    mode 0600), trims it, writes the separator line "<time> <domain>: starting <target>", and gives back the open
    file (binary; read and write: its offset is where this start's lines begin). X/log itself is never followed (a link
    there is refused, not written through) and must be a plain file with one name (a FIFO would hang the opener, a hard
    link is another file's too): else LogRefused, nothing written. limits: what log_limits gave; its note goes to the
    caller's own log."""
    if limits and limits[2]:
        logline(domain, limits[2])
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
        trim_fd(fd, st.st_size, limits)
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


def open_log(path, domain='kernel', target='', limits=None):
    """A daemon nobody opened a log for (the top kernel; "Who opens the file" in aos-spec/proc/log) joins its own stdout and stderr to its X/log."""
    f = open_proc_log(path, domain, target, limits and (*limits[:2], ''))
    os.dup2(f.fileno(), 1)
    os.dup2(f.fileno(), 2)
    sys.stderr = open(2, 'w', buffering=1, closefd=False)
    sys.stdout = open(1, 'w', buffering=1, closefd=False)
    if limits and limits[2]:      # said once its own stderr is the log
        logline(domain, limits[2])


def log_name_why(name):
    """--log takes one file name in the root's top level (relative, no "/"), never a path ("exec --log" in aos-spec/proc/kernel/log). -> '' when
    name is one, else why not (English)."""
    if name.startswith('-'):
        return (f'--log {name}: looks like an option; a log name does not start with "-"; --log takes one file name in '
                'the root\'s top level (e.g. --log log.txt)')
    if name.startswith('/'):
        return (f'--log {name}: an absolute path is not taken; --log takes one file name in the root\'s top level '
                '(e.g. --log log.txt)')
    if '/' in name:
        return (f'--log {name}: a path is not taken (it has "/"); --log takes one file name in the root\'s top level '
                '(e.g. --log log.txt)')
    if name in ('', '.', '..') or '\0' in name or '\n' in name:
        return f'--log {name!r}: not a file name; --log takes one file name in the root\'s top level (e.g. --log log.txt)'
    # aos removes or needs these itself: the proc's state, its kernel/ and ns/ folders, the entries that take requests
    if name in ('state', 'kernel', 'ns', '.in', '.out') or name.endswith('.sock'):
        return (f'--log {name}: aos keeps this name in the root\'s top level for itself; --log takes one file name there '
                '(e.g. --log log.txt)')
    return ''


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
