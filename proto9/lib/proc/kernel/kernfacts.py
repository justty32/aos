# kernfacts.py: what a kernel reads off a proc without changing it: its state file, how it ended, the tail of its log, its sock, whether it is a kernel too.
# Also leave_why, the other end of said_why: what a program of ours that cannot start leaves in its state file.
# It imports nothing of the kernel, so every module here can use it.
import os, signal, stat, subprocess, time

import aos_lib as L
from aos_file import write_file

STATE_WAIT = 60        # a proc taken back while it was starting: how long its state file is waited for
TAIL = 20              # "target exits right after start" in aos-spec/proc/kernel: exec that ends at once: at most 20 last lines of PROC/log (this start's) in the failure text
WHY_READ, WHY_MAX = 4096, 300     # said_why: bytes read of the state file, characters kept of its line


def wait_state(p, path):
    """The live proc of handle p has its state file at path: one taken back while still starting gets STATE_WAIT s to write it."""
    until = time.time() + STATE_WAIT
    while not os.path.lexists(path):
        if time.time() > until:
            return False
        try:
            p.wait(0.5)
            return False      # it ended without one
        except subprocess.TimeoutExpired:
            pass
    return True


def said_stop(path):
    """The state file at path is gone, or its first word is stopping: its proc ended in order (unreadable: no)."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    try:
        return os.read(fd, 64).split()[:1] == [b'stopping']
    except OSError:
        return False
    finally:
        os.close(fd)


def leave_why(proc, why, tmpdir):
    """For a program started as the proc on root proc that cannot start: says why (one line) in proc/state, just before it exits,
    for the kernel that started it: its stdout may be /dev/null ("state" in aos-spec/proc/main-detail). tmpdir: as aos_file.write_file.
    Nothing when it cannot be written: the exit code still tells that it failed."""
    line = L.one_line(why.removeprefix(L.ERR)).encode('utf-8', 'replace').decode('utf-8')
    try:
        write_file(os.path.join(proc, 'state'), f'stopping\n{L.ERR}{line}\n', tmpdir)
    except OSError:
        pass


def said_why(path):
    """What leave_why left in the state file at path, without "error: ": one line, WHY_MAX characters at most, nothing in it that does
    not print (any program may have written it); '' when there is none. Read before the file is removed; no link is followed."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return ''
    try:
        b = os.read(fd, WHY_READ) if stat.S_ISREG(os.fstat(fd).st_mode) else b''
    except OSError:
        return ''
    finally:
        os.close(fd)
    word, _, rest = b.decode('utf-8', 'replace').partition('\n')
    line = rest.split('\n')[0]
    if word.split()[:1] != ['stopping'] or not line.startswith(L.ERR):
        return ''
    return L.one_line(''.join(c if c.isprintable() else ' ' for c in line[len(L.ERR):]))[:WHY_MAX]


def sock_mark(path):
    """Which sock is at path, None for none: another value once a program has put its own there over one left behind."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    return (st.st_dev, st.st_ino, st.st_ctime_ns) if L.is_sock(path) else None


def is_kernel(proc):
    """The proc on root proc is a kernel too: proc/kernel/ is a folder (not a link) -- a kernel under a kernel ("A kernel under a
    kernel" in aos-spec/proc/kernel), or an agent that took on kernel ("How to carry it" in aos-spec/proc/kernel/as-kernel). None: no."""
    try:
        return bool(proc) and stat.S_ISDIR(os.lstat(os.path.join(proc, 'kernel')).st_mode)
    except OSError:
        return False


def ended(rc):
    """How it ended ("target exits right after start" in aos-spec/proc/kernel) -- its exit code, or the signal."""
    if rc is not None and rc < 0:
        try:
            return f'signal {signal.Signals(-rc).name}'
        except ValueError:
            return f'signal {-rc}'
    return f'exit {rc}'


def exit_fact(rc):
    if rc is None or rc >= 0:
        return rc
    try:
        return signal.Signals(-rc).name
    except ValueError:
        return f'SIG{-rc}'


def tail_lines(fd, start, n=TAIL):
    """The last n lines of the log open as fd (this start's: from the offset start) -- from the file the kernel opened,
    not by its name again (the proc may have put something else there since)."""
    try:
        b = os.pread(fd, max(0, os.fstat(fd).st_size - start), start)
    except OSError:
        return ''
    lines = b.decode('utf-8', 'replace').splitlines()
    return ''.join(x + '\n' for x in lines[-n:])
