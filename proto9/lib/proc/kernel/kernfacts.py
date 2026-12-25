# kernfacts.py: what a kernel reads off a proc without changing it: its state file, how it ended, the tail of its log, whether it is a kernel too.
# It imports nothing of the kernel, so every module here can use it.
import os, signal, stat, subprocess, time

STATE_WAIT = 60        # a proc taken back while it was starting: how long its state file is waited for
TAIL = 20              # "target exits right after start" in aos-spec/proc/kernel: exec that ends at once: at most 20 last lines of PROC/log (this start's) in the failure text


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
