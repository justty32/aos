#!/usr/bin/env python3
"""shellguard.py - runs one shell command for agentd.py's shell tool and makes sure nothing it started outlives it.

Usage (by agentd only): shellguard.py COMMAND, with fd 3 = a pipe back to the agent.
- The guard makes itself a child subreaper (Linux prctl PR_SET_CHILD_SUBREAPER): every process the command starts
  stays below the guard, even after double forks, setsid, setpgid or a new session, because orphans are re-parented
  to the guard instead of to init.
- It runs /bin/sh -c COMMAND with default signal dispositions and an empty signal mask; stdin/stdout/stderr are the
  guard's own (the agent gives /dev/null and two pipes); fd 3 is not passed on.
- When the command's shell exits the guard writes "exit CODE" on fd 3 (128+N if signal N killed it), lets go of
  stdout/stderr and waits.
- On SIGTERM, SIGHUP or SIGINT (sent by the agent on timeout, cancel, stop or after the command exited; SIGTERM also
  comes from the kernel when the agent dies, even by SIGKILL: agentd sets PR_SET_PDEATHSIG) it kills every
  descendant it can find by walking /proc parent links, repeating until the guard has no child left (a scan
  can miss a process born while it runs; anything alive is below one of the guard's children) or 2 s passed, writes
  "done KILLED ALIVE GUARDED" on fd 3 and exits. The signals are blocked and taken with sigtimedwait, so one
  that comes just before a wait is never left pending. ALIVE = descendants still there after that (e.g. set-uid
  programs it may not signal); GUARDED is always 1 (the subreaper was in effect) unless prctl failed.
Nothing is written to disk. Python 3 stdlib only."""
import ctypes
import os
import signal
import sys
import time

PR_SET_CHILD_SUBREAPER = 36
STATUS_FD = 3
KILL_FOR_S = 2.0
CAUGHT = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
WAITED = CAUGHT + (signal.SIGCHLD,)


def report(line):
    try:
        os.write(STATUS_FD, (line + "\n").encode())
    except OSError:                         # the agent is gone or stopped listening
        pass


def descendants(root):
    """Live (non-zombie) descendants of root, found through /proc/PID/stat parent links."""
    parent, live = {}, set()
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % name, "rb") as f:
                fields = f.read().rsplit(b")", 1)[1].split()
        except (OSError, IndexError):
            continue
        pid = int(name)
        parent[pid] = int(fields[1])
        if fields[0] not in (b"Z", b"X"):
            live.add(pid)
    out, todo = [], [root]
    children = {}
    for pid, pp in parent.items():
        children.setdefault(pp, []).append(pid)
    while todo:
        for kid in children.get(todo.pop(), ()):
            out.append(kid)
            todo.append(kid)
    return [p for p in out if p in live]


def reap(watch=None):
    """Reap every child that has ended. -> (no child left at all, exit status of watch if it was reaped here)."""
    got = None
    while True:
        try:
            pid, st = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            return True, got
        if pid == 0:
            return False, got
        if pid == watch:
            got = st


def kill_all():
    """SIGKILL every descendant, again and again until none is left. Returns (killed, still_alive)."""
    me, killed = os.getpid(), set()
    end = time.monotonic() + KILL_FOR_S
    while True:
        left = descendants(me)
        for pid in left:
            try:
                os.kill(pid, signal.SIGKILL)
                killed.add(pid)
            except ProcessLookupError:
                pass
            except PermissionError:          # e.g. a set-uid program: cannot be signalled
                pass
        # An empty scan proves nothing: a process born after the /proc listing whose parent ended before the parent
        # was looked at is missed. The guard is the subreaper, so everything still alive is one of its children
        # or below one: only "no child left" (ECHILD) means nothing is left (review 3, M1).
        if reap()[0]:
            return len(killed), 0
        if time.monotonic() > end:
            return len(killed), max(len(descendants(me)), 1)
        time.sleep(0.005 if left else 0.001)


guarded = 1


def signalled(timeout):
    """Wait up to timeout s for one of WAITED (blocked); True when it was one of CAUGHT (SIGCHLD only wakes)."""
    info = signal.sigtimedwait(WAITED, timeout)
    return info is not None and info.si_signo in CAUGHT


def finish(signum=None, frame=None):
    for s in CAUGHT:                         # one clean-up only; a second signal changes nothing
        signal.signal(s, signal.SIG_IGN)
    killed, alive = kill_all()
    report("done %d %d %d" % (killed, alive, guarded))
    os._exit(0)


def main():
    global guarded
    for s in CAUGHT:
        signal.signal(s, finish)
    # From here the signals are blocked and taken with sigtimedwait, so none can slip in between a check and a
    # blocking wait (review 3, L5); SIGCHLD is blocked too, so a child's end wakes the wait at once.
    signal.pthread_sigmask(signal.SIG_BLOCK, WAITED)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
        guarded = 0
    if len(sys.argv) != 2:
        report("exit 127")
        return finish()
    pid = os.fork()
    if pid == 0:                             # the command: default signals, nothing blocked, no fd 3
        try:
            for s in range(1, signal.NSIG):
                if s not in (signal.SIGKILL, signal.SIGSTOP):
                    try:
                        signal.signal(s, signal.SIG_DFL)
                    except (OSError, ValueError):
                        pass
            signal.pthread_sigmask(signal.SIG_SETMASK, [])
            os.close(STATUS_FD)
            os.execv("/bin/sh", ["sh", "-c", sys.argv[1]])
        finally:
            os._exit(127)
    code = None
    while code is None:                      # reap adopted orphans too, until the command's shell exits
        if signalled(0):
            return finish()
        gone, st = reap(pid)
        if st is not None:
            code = os.waitstatus_to_exitcode(st)
            if code < 0:                     # killed by a signal: report it the way a shell does (128 + N)
                code = 128 - code
        elif gone:
            break
        elif signalled(0.05):
            return finish()
    report("exit %d" % (code if code is not None else 127))
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 1)                      # let go of the output pipes: the agent sees EOF unless
    os.dup2(devnull, 2)                      # something the command left behind still holds them
    os.close(devnull)
    # Wait for the agent's signal (it comes within SHELL_GRACE_S); keep reaping adopted orphans.
    while True:
        reap()
        if signalled(0.05):
            return finish()


if __name__ == "__main__":
    main()
