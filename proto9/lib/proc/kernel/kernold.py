# kernold.py: takes back live procs from an earlier kernel run, checks what is still alive, and locks the root.
# A kernel started again starts the procs it lost when it was cut off, but never a second one on the same root ("When the
# kernel stops and starts again" in aos-spec/proc/kernel/impl): used by kernlib.Kernel.launch. Anything alive under a root
# ("rename" in aos-spec/proc/kernel/rename: kernel rename leaves such a root as it is; aos-boot, aos-shutdown list what is
# left): used by kernrename.py. The lock every kernel holds on its own root while it runs, K/kernel/pid with its pid in it
# ("One kernel per endpoint" in aos-spec/proc/kernel/impl): read by aos-boot and aos-shutdown.
import errno
import fcntl
import os
import select
import signal
import socket
import stat
import subprocess
import threading
import time

import aos_box
import aos_boxof
from aos_sock import unix_addr


def boot_id():
    """Read the current boot id, or return None if it cannot be read."""
    try:
        with open('/proc/sys/kernel/random/boot_id', encoding='ascii') as fh:
            return fh.read().strip()
    except (OSError, UnicodeError):
        return None


def pid_on(pid, proc, env_name, start=None):
    """pid is alive (not a zombie), matches start time if given, and its env has env_name=proc."""
    if not pid:
        return False
    try:
        with open(f'/proc/{int(pid)}/stat') as fh:
            fields = fh.read().rsplit(')', 1)[1].split()
            if fields[0] == 'Z' or (start is not None and fields[19] != start):
                return False
        with open(f'/proc/{int(pid)}/environ', 'rb') as fh:
            return f'{env_name}={proc}'.encode() in fh.read().split(b'\0')
    except (OSError, ValueError, IndexError):
        return False


class Adopted:
    """The Popen-like handle for a proc of an earlier run; its actual exit code is unknown."""

    adopted = True
    returncode = None

    def __init__(self, pid, fd):
        self.pid, self.fd = pid, fd
        self._lock = threading.Lock()

    @classmethod
    def take(cls, pid, start, proc, env_name):
        """Open a pidfd before checking the recorded identity. Return a live handle or None."""
        try:
            fd = os.pidfd_open(pid)
        except (OSError, AttributeError, OverflowError):
            return None
        keep = False
        try:
            keep = pid_on(pid, proc, env_name, start) and not select.select([fd], [], [], 0)[0]
            return cls(pid, fd) if keep else None
        finally:
            if not keep:
                os.close(fd)

    def poll(self):
        """Return None while alive or 0 once ended; 0 is not the exit code."""
        with self._lock:
            if self.fd is None or select.select([self.fd], [], [], 0)[0]:
                return 0
        return None

    def wait(self, timeout=None):
        """Wait for the proc to end and close its pidfd; return 0 or raise TimeoutExpired."""
        with self._lock:
            if self.fd is None:
                return 0
            # The watcher and terminate may wait together, so each select owns its fd.
            fd = os.dup(self.fd)
        try:
            if not select.select([fd], [], [], timeout)[0]:
                raise subprocess.TimeoutExpired('taken back', timeout)
        finally:
            os.close(fd)
        with self._lock:
            if self.fd is not None:
                os.close(self.fd)
                self.fd = None
        return 0

    def send_signal(self, sig):
        """Send sig through the open pidfd; ignore an OS error, including a proc that just ended."""
        with self._lock:
            if self.fd is not None:
                try:
                    signal.pidfd_send_signal(self.fd, sig)
                except OSError:
                    pass


def sock_answers(path, timeout=1.0):
    """May something be listening on the unix socket path? False only for "no such file" and "connection refused" (a .sock
    left by a dead proc refuses). Any other error or a timeout is True: busy (a full listen queue), or we cannot tell."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        unix_addr(path, s.connect)     # a path over 107 bytes too: a raw connect fails on it, and a live proc would look dead
        return True
    except (FileNotFoundError, ConnectionRefusedError):
        return False
    except OSError:
        return True
    finally:
        s.close()


def still_there(proc, pid, env_name, start=None):
    """-> None when nothing of an earlier run is alive on the root proc; else a short English description of what is:
    the pid kept in the registry (alive, matching start time if given, its env says this root), or proc/.sock that may have a listener (sock_answers)."""
    if pid_on(pid, proc, env_name, start):
        return f'pid {pid} is alive with {env_name}={proc}'
    sp = os.path.join(proc, '.sock')
    if os.path.exists(sp) and sock_answers(sp):
        return f'{sp} may have a listener'
    return None


ROOT_ENVS = (b'AOS_PROC_SELF', b'AOS_KERNEL')     # what a kernel gives what it starts; an agent its tools, llm, screen
AGENT_ENV, TIMER_ENV = b'AOS_AGENT_SELF', b'AOS_TIMER'
# AOS_AGENT_SELF alone does not count: a person's own shell exports it (their node, for `me`) and is not run by the
# tree. What the tree runs with AOS_AGENT_SELF has AOS_KERNEL beside it (an agent's tools, llm and screen, under a
# kernel: the kernel over the agent, which may be above proc), or AOS_TIMER (a timer's target: the timer proc has no
# AOS_KERNEL to give).
NOT_OURS = ('wl-copy', 'xclip', 'xsel')
# Clipboard helpers stay running to serve what was copied: a CLI in a screen starts one when the person copies text
# there, and it keeps that CLI's env. The tree did not ask for it and does not stop it; counted, it would keep
# aos-shutdown failing until the person happens to copy something else.


def alive_under(proc, pid, env_name, start=None):
    """-> None when nothing is alive on the root proc or under it; else a short English description of
    one that is: still_there (the pid kept in the registry, proc/.sock maybe listened on), or any process of ours
    procs_under finds -- a proc that did not end cleanly, one a kernel at proc started (still alive after that kernel
    was cut off), their tools, an eca's CLI in a screen left behind; a program shut in elsewhere that only says it is
    there is not. Only /proc entries we may read are looked at; zombies do not count."""
    old = still_there(proc, pid, env_name, start)
    if old:
        return old
    found = procs_under(proc, (os.getpid(),), first=True)
    return f'pid {found[0][0]} is alive with {found[0][1]}' if found else None


def procs_under(proc, skip=(), first=False, lower=True):
    """-> [(pid, "NAME=value")], sorted by pid: the processes of ours (not zombies, not in skip) the tree runs at proc
    or below it: their env, as they were started, has AOS_PROC_SELF or AOS_KERNEL there, or AOS_AGENT_SELF there with
    AOS_KERNEL (any) or AOS_TIMER beside it. AOS_AGENT_SELF alone is a person's shell (see ROOT_ENVS), not counted;
    nor is a clipboard helper (NOT_OURS).
    A process shut in may write any env for what it starts: for one in a box (aos_boxof) the box says whose it is. What its env
    says counts only where it agrees (at, below or above the instance of that box); without it the box alone counts, said
    as "the box of <instance>"; in a box nobody can be named for, nothing counts. One in no box is taken at its word: it
    could signal and write everything here anyway. So a tree somebody in a box started on a root of its own, outside its
    instance, is seen from inside that box, not from outside it.
    alive_under's look; aos-boot and aos-shutdown list them, skipping themselves and the processes above them. first:
    stop at the first one found (those in no box before those in one). lower False: without those on the roots under
    proc/kernel/procs/: when proc is a kernel they are its procs, and it takes them back itself when it starts again."""
    at, below = proc.encode(), proc.encode() + b'/'
    lower_env = b'AOS_PROC_SELF=' + below + b'kernel/procs/'
    found, boxed, boxes = [], [], aos_boxof.Boxes()
    try:
        names = os.listdir('/proc')
    except OSError:
        return found
    for n in sorted((x for x in names if x.isdigit()), key=int):
        if int(n) in skip:
            continue
        try:
            with open(f'/proc/{n}/stat') as fh:
                if fh.read().rsplit(')', 1)[1].split()[0] == 'Z':
                    continue
            with open(f'/proc/{n}/comm') as fh:
                if fh.read().strip() in NOT_OURS:
                    continue
            with open(f'/proc/{n}/environ', 'rb') as fh:
                env = fh.read().split(b'\0')
        except (OSError, ValueError, IndexError):
            continue
        box = boxes.look(n)
        if box is not None:      # looked at below: another process may be the one that tells whose box it is
            boxed.append((int(n), env, box))
            continue
        if not lower and any(kv.startswith(lower_env) for kv in env):
            continue
        kv = _names(env, at, below)
        if kv:
            found.append((int(n), kv))
        if first and found:
            return found
    real = os.path.realpath(proc)
    for n, env, box in boxed:
        homes = boxes.homes.get(box)
        if homes is None:
            continue
        env = [kv for kv in env if _agrees(kv, at, below, homes)] if homes else env      # no homes: not a kernel's box
        if not lower and (any(kv.startswith(lower_env) for kv in env) or
                          homes and all(h.startswith(real + '/kernel/procs/') for h in homes)):
            continue
        kv = _names(env, at, below)
        if not kv and len(homes) == 1 and aos_box.under(min(homes), real):
            kv = f'the box of {min(homes)}'
        if kv:
            found.append((n, kv))
        if first and found:
            break
    return sorted(found)


def _names(env, at, below):
    """The "NAME=value" of env that puts a process at the root at or below it (procs_under), or None."""
    hit, agent, marked = None, None, False
    for kv in env:
        k, eq, v = kv.partition(b'=')
        if not eq:
            continue
        if k in (TIMER_ENV, b'AOS_KERNEL'):
            marked = True
        if (k in ROOT_ENVS or k == AGENT_ENV) and (v == at or v.startswith(below)):
            if k == AGENT_ENV:
                agent = agent or kv
            else:
                hit = hit or kv
    kv = (agent if marked else None) or hit      # the agent it is for says more than the kernel over it
    return kv.decode('utf-8', 'replace') if kv else None


def _agrees(kv, at, below, homes):
    """May the env entry kv of a process in the box of homes be believed? Only a root at at or below it is asked about: it
    must lie at, below or above the instance of the box, and be written straight (a ".." part leads elsewhere)."""
    k, _, v = kv.partition(b'=')
    if not (k in ROOT_ENVS or k == AGENT_ENV) or not (v == at or v.startswith(below)):
        return True
    if b'..' in v.split(b'/'):
        return False
    r = os.path.realpath(os.fsdecode(v))
    return any(aos_box.under(r, h) or aos_box.under(h, r) for h in homes)


def ancestors(pid=None):
    """-> the pids from pid (default: this process) up to 1, pid itself included (aos-boot, aos-shutdown: a shell in the
    tree they are run from is not something left behind)."""
    out, p = [], pid or os.getpid()
    while p > 0 and p not in out:
        out.append(p)
        try:
            with open(f'/proc/{p}/stat') as fh:
                p = int(fh.read().rsplit(')', 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return out


# ----- K/kernel/pid: the lock a kernel holds on its root ("One kernel per endpoint" in aos-spec/proc/kernel/impl) -----
PIDFILE = 'pid'      # K/kernel/pid ("Where the list and state are stored" in aos-spec/proc/kernel: under X/kernel/)
BUSY = 3             # `kernel` exits 3, saying BUSY_SAYS, when another kernel holds the lock (aos-boot reads both)
BUSY_SAYS = 'is served by another kernel already'
TAKE_WAIT = 2.0      # held: tried again for 2 s first (aos-shutdown holds it a moment when it looks, then lets go)


class RootTaken(Exception):
    """Another process holds K/kernel/pid: a kernel runs on K already. .pid: the pid written there (None: none read)."""

    def __init__(self, root, pid):
        self.root, self.pid = root, pid
        super().__init__(f'{root} {BUSY_SAYS} (pid {pid if pid else "unknown"} holds '
                         f'{os.path.join(root, "kernel", PIDFILE)}): not started a second time')


def read_pid(fd):
    """The pid written in the open K/kernel/pid, or None (empty, not a number)."""
    try:
        t = os.pread(fd, 32, 0).decode('ascii', 'replace').strip()
        return int(t) if t.isdigit() and int(t) > 0 else None
    except (OSError, ValueError):
        return None


def open_pidfile(kdir, create):
    """K/kernel/pid, never through a link (O_NOFOLLOW), a plain file. -> fd; FileNotFoundError when not there and not
    create; OSError when it is a link, a folder, a FIFO ..."""
    p = os.path.join(kdir, PIDFILE)
    fd = os.open(p, (os.O_RDWR | os.O_CREAT if create else os.O_RDONLY) | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                 0o644)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise OSError(errno.EINVAL, 'not a plain file', p)
    return fd


def take_root(kdir, wait=TAKE_WAIT):
    """Lock K/kernel/pid (flock, exclusive) on an fd kept open for as long as the kernel runs, then write our pid in it.
    The fd is close-on-exec and never handed to a proc (kernlib.launch's pass_fds are the namespace's only), so no proc
    keeps the lock after the kernel ends; the file is never removed (drop_root only empties it). Held by another: tried
    again for wait s, then RootTaken. -> the fd. OSError: K/kernel/pid cannot be opened (a link, a folder ...)."""
    fd = open_pidfile(kdir, True)
    try:
        end = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= end:
                    raise RootTaken(os.path.dirname(kdir), read_pid(fd))
                time.sleep(0.05)
        os.ftruncate(fd, 0)
        os.pwrite(fd, f'{os.getpid()}\n'.encode(), 0)
        return fd
    except BaseException:
        os.close(fd)
        raise


def drop_root(fd):
    """The kernel ends: K/kernel/pid emptied (not removed); the lock goes with the process."""
    try:
        os.ftruncate(fd, 0)
    except OSError:
        pass


def holder(kdir):
    """Is K/kernel/pid locked (a kernel runs on K)? Only looks: a shared lock taken and let go at once when no one holds
    it (a kernel starting right then tries again, take_root). -> (held, the pid written there or None). Not there, or
    not a plain file: (False, None)."""
    try:
        fd = open_pidfile(kdir, False)
    except OSError:
        return False, None
    try:
        pid = read_pid(fd)
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return True, read_pid(fd) or pid
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False, pid
    finally:
        os.close(fd)


def left_text(found, n=10):
    """Format at most n live process identities, followed by the count of any omitted ones."""
    text = ', '.join(f'pid {pid} ({env})' for pid, env in found[:n])
    return text + (f', and {len(found) - n} more' if len(found) > n else '')
