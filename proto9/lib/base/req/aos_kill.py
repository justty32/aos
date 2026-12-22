# aos_kill.py: ending what a caller ran -- killpg (the process group), killtree (the group and everything below it, in
# whatever session), stop_kill and kill_procs for processes known as (pid, start time), so a pid given out again to
# another process is never signalled. aos_caller (run_capture) and agentscreen (an eca's screen) use it.
import errno, os, signal


class _Held:
    """with _Held(p) as live: p (a Popen) not reaped by another thread meanwhile -- run_capture reaps its own under
    p.aos_lock (none: a Popen of someone else, nothing held); live = not reaped yet (its pid and process group are still
    its own and may be signalled)."""

    def __init__(self, p):
        self.p, self.lock = p, getattr(p, 'aos_lock', None)

    def __enter__(self):
        if self.lock is not None:
            self.lock.acquire()
        return self.p.returncode is None

    def __exit__(self, *exc):
        if self.lock is not None:
            self.lock.release()


def killpg(p):
    """SIGKILL to p's process group. A p of run_capture that was reaped already is left alone (its pid may be another's)."""
    with _Held(p) as live:
        if not live and getattr(p, 'aos_lock', None) is not None:
            return      # (another's Popen: as before, the caller knows it is not reaped)
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass


def _stat(pid):
    """(parent pid, start time) of the live process pid, or None (gone, a zombie)."""
    try:
        with open(f'/proc/{pid}/stat') as fh:
            f = fh.read().rsplit(')', 1)[1].split()
        return None if f[0] == 'Z' else (int(f[1]), f[19])
    except (OSError, ValueError, IndexError):
        return None


def proc_id(pid):
    """-> (pid, start time) of the live process pid, or None: what kill_procs takes, so that a pid given out again
    to another process later is never signalled."""
    st = _stat(pid)
    return (pid, st[1]) if st else None


def proc_alive(x):
    """x = (pid, start time) is still that process, alive (not a zombie)."""
    st = _stat(x[0])
    return bool(st) and st[1] == x[1]


def procs_below(*pids):
    """-> [(pid, start time)]: every live process below pids (their children, theirs, ...), whatever process group or
    session they moved to. One that was handed over to init (its parent ended) is no longer below it. No /proc: []."""
    kids = {}
    try:
        names = os.listdir('/proc')
    except OSError:
        return []
    for n in names:
        if n.isdigit():
            st = _stat(int(n))
            if st:
                kids.setdefault(st[0], []).append((int(n), st[1]))
    out, todo, seen = [], list(pids), set(pids)
    while todo:
        for c in kids.get(todo.pop(), ()):
            if c[0] not in seen:      # each once: /proc is read pid by pid, a pid given out again may look like a loop
                seen.add(c[0])
                out.append(c)
                todo.append(c[0])
    return out


def signal_proc(x, sig):
    """sig to x = (pid, start time) only while it is still that process: through a pidfd (opened, then checked, then
    signalled: the pid cannot go to another process in between). True = sent."""
    pid, start = x
    try:
        fd = os.pidfd_open(pid)
    except (AttributeError, OSError) as e:
        if isinstance(e, OSError) and e.errno == errno.ESRCH:      # gone
            return False
        if not proc_alive(x):      # no pidfd here: checked just before, the best there is
            return False
        try:
            os.kill(pid, sig)
            return True
        except OSError:
            return False
    try:
        if not proc_alive(x):
            return False
        signal.pidfd_send_signal(fd, sig)
        return True
    except OSError:
        return False
    finally:
        os.close(fd)


def kill_procs(procs, sig=signal.SIGKILL):
    """sig to each (pid, start time) of procs that is still that process (not a pid given out again)."""
    for x in procs:
        signal_proc(x, sig)


def stop_kill(procs=(), group=None):
    """SIGKILL to each (pid, start time) of procs, to everything below them and (group: a pid) to that process group
    and everything below its leader. They are stopped first (SIGSTOP), looked at again until none is new, so none starts
    another between the look and the kill; whatever goes wrong on the way, all that was stopped gets SIGKILL (none is
    left stopped). -> how many were found below (procs and the group not counted)."""
    seen = {}
    roots = [x for x in procs if proc_alive(x)]
    try:
        kill_procs(roots, signal.SIGSTOP)
        for _ in range(5):
            if group is not None:
                try:
                    os.killpg(group, signal.SIGSTOP)
                except OSError:
                    pass
            tops = [x[0] for x in roots] + ([group] if group is not None else [])
            new = [x for x in procs_below(*tops) if seen.get(x[0]) != x[1]]
            if not new:
                break
            seen.update(new)
            kill_procs(new, signal.SIGSTOP)
    finally:
        if group is not None:
            try:
                os.killpg(group, signal.SIGKILL)
            except OSError:
                pass
        kill_procs(roots)
        kill_procs(seen.items())
    return len(seen)


def killtree(p):
    """SIGKILL to p's process group and to everything below p: what it started that moved to a session of its own goes
    too (a CLI runs each shell command in a new session; killpg alone leaves those running after their parent is
    gone); stop_kill. A p already reaped is left alone (its pid may be another's now): run_capture reaps its own under
    p.aos_lock, so another thread's killtree (an agent's kill_children) never hits a pid given out again."""
    with _Held(p) as live:
        if live:
            stop_kill(group=p.pid)


def _exited(p):
    """p has ended; it is not reaped (WNOWAIT), so its pid and process group stay its own until _reap."""
    try:
        return os.waitid(os.P_PID, p.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
    except ChildProcessError:
        return True


def _reap(p):
    with _Held(p):
        p.wait()
