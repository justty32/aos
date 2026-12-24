# kernlib.py: one kernel rooted at K -- serving K/kernel/.sock, running a proc and ending it (aos-spec/proc/kernel).
# Shared by `kernel` and agent.py (an agent that carries the kernel domain, the branch as-kernel). A proc's instance
# P = K/kernel/procs/<proc id>; its stdout and stderr go to P/<--log name> (opened by the kernel, never through a link:
# kernfd.py) or /dev/null; env AOS_PROC_SELF=P, AOS_KERNEL=K; shut in when its lists say so (kernns.py). kill: SIGTERM,
# its --grace-wait (5 s; 20 s for a proc that is a kernel too), then SIGKILL to the group and everything below the proc's process.
# When a proc ends, its entries go (kernclean.py) before it is marked stopped or sleeping. The calls are the mixin
# kerncalls.KernelCalls, the registry kernreg.py, a proc of an earlier run and the lock K/kernel/pid kernold.py.
# The kernel's own log lines go to its stderr.
import os, signal, subprocess, threading, time

import aos_lib as L
import kernold
import kernreg     # the registry K/kernel/registry.json (0600, it keeps --env) and a kernel rename cut off half-way
import kernns      # a proc shut in: X/kernel/ns.json and exec --ns (aos-spec/proc/ns, the branch kernel)
from kernclean import cleanup_entries     # "Cleanup when a proc ends"
import kernfd      # nothing inside a proc's root is followed
import kernuser    # K/kernel/user.json: the user node
from kerncalls import KERNEL_WAIT, KILL_WAIT, USAGE, KernelCalls     # the calls (a mixin); USAGE: `kernel` prints it too
from kernend import EndMixin, wanted     # starting again one that ended by itself (--end-behavior)
from kernexec import NOT_RUN, exec_of
from kernwake import WakeMixin     # waking its procs when it starts again

PROC_ENV, KERNEL_ENV = 'AOS_PROC_SELF', 'AOS_KERNEL'     # "exec", "AOS_KERNEL" in aos-spec/proc/kernel
BOX_WAIT = 3           # a shut-in proc taken back that ended: what was in its box is killed with it; wait at most 3 s for the last of it to be gone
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
    """The state file at path is gone, or its first word is stopping: its proc ended in order (one that cannot be read: no)."""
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
    import stat as _st
    try:
        return bool(proc) and _st.S_ISDIR(os.lstat(os.path.join(proc, 'kernel')).st_mode)
    except OSError:
        return False


def grace_wait(e):
    """How many seconds the proc of entry e gets to stop by itself: its --grace-wait, else KERNEL_WAIT when it is a kernel too, else KILL_WAIT."""
    w = e.get('grace_wait')
    return w if w is not None else KERNEL_WAIT if is_kernel(e.get('root')) else KILL_WAIT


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


class Kernel(KernelCalls, WakeMixin, EndMixin):
    """One kernel rooted at K: everything of its own is under K/kernel/ ("Wrap the endpoint's top level" in
    aos-spec/base/req/top). procs: id -> {"kind": exec|add, "target", "cwd", "status": running|stopped|sleeping, "popen",
    "env" (--env, "exec --env" in aos-spec/proc/kernel/exec), "busy" (calls on it in flight, "rename" in
    aos-spec/proc/kernel/rename)}."""

    def __init__(self, root, lockfd=None):
        """lockfd: K/kernel/pid locked already (`kernel` takes it before anything else); None: taken here (an agent that is
        a kernel too), kernold.RootTaken when another holds it. A registry it cannot read: kernreg.Unreadable."""
        self.K = os.path.abspath(root)
        self.dir = os.path.join(self.K, 'kernel')
        self.pdir = os.path.join(self.dir, 'procs')
        os.makedirs(self.pdir, exist_ok=True)
        self.lockfd = kernold.take_root(self.dir) if lockfd is None else lockfd      # held as long as this process runs
        self.reg = os.path.join(self.dir, 'registry.json')
        self.lock = threading.RLock()
        self.procs = {}
        self.servers = []
        self.closed = False      # set by shutdown: no proc starts from then on (one already inside a call is refused too)
        self.registry_on, note = kernreg.registry_on(self.dir)      # "Switch for saving the registry list" in aos-spec/proc/kernel/registry: read once, here
        if note:
            self.log(note)
        self.load()

    def log(self, msg):
        """The kernel's own log ("The kernel's own log" in aos-spec/proc/kernel/log) is its stderr, joined to its log when one was asked for (--log: by whoever
        started it, or by the top kernel itself), else /dev/null; a line is "<time> kernel: <one sentence>" ("Format" in aos-spec/proc/log).
        An agent that is a kernel too writes the same lines into its one log."""
        L.logline('kernel', msg)

    def fail(self, out, msg, rc=1):
        """A failure says who failed ("Success and failure" in aos-spec/proc/kernel: the kernel, by its root) -- a forwarded reply is the proc's own."""
        out.write(L.err_text(f'kernel {self.K}: {msg}'))
        return rc

    # ----- the registry (stopped procs are kept, "Kept after stopping" in aos-spec/proc/kernel): kernreg.py (0600; a rename cut off half-way) -----
    def save(self):
        kernreg.save(self)

    def load(self):
        kernreg.load(self)
        for pid_, e in self.procs.items():
            p = e.get('popen')
            if isinstance(p, kernold.Adopted):
                threading.Thread(target=self.watch, args=(pid_, e, p, e['done']), daemon=True).start()

    # ----- serving -----
    def serve(self):
        """K/kernel/.sock (argv without "kernel"), the only call entry under K/kernel/ ("Where it accepts requests" in aos-spec/proc/kernel: no K/kernel/<sub>.sock;
        "K/kernel/ls" is no root, "K/kernel ls" is)."""
        sp = os.path.join(self.dir, '.sock')
        self.servers.append(L.serve(sp, self.cmd, 'kernel'))

    def shutdown(self, extra_servers=()):
        """Stop taking calls (let the replies being sent end, at most 1 s), then put every proc we run to sleep (SIGTERM,
        5 s, SIGKILL; all at once) and mark it sleeping, so the next start wakes it. No proc starts once this began (a
        call already in flight is refused); the K/kernel/*.sock entries go with the servers. -> how many were put to
        sleep."""
        with self.lock:
            self.closed = True
        srvs = list(self.servers) + list(extra_servers)
        L.stop_serving_all(srvs, 1)
        self.servers = []
        with self.lock:
            run = [(i, e) for i, e in self.procs.items() if e['kind'] == 'exec' and e['status'] == 'running']
            killing = [e.get('ending') == 'stopped' for _, e in run]
            for _, e in run:
                e.setdefault('ending', 'sleeping')      # a kill in flight ('stopped') stays what it is ("After kill, it records stopped")
                e.setdefault('why', 'shutdown')
        # one a kill is ending already (ending 'stopped') is not sent SIGTERM again: wait for that kill to finish it
        ths = [threading.Thread(target=self.wait_ended if k else self.terminate, args=(e,)) for (_, e), k in zip(run, killing)]
        for th in ths:
            th.start()
        for th in ths:
            th.join()
        L.stop_serving_all(srvs, 3)      # "Answer pending calls before stopping" in aos-spec/proc: the kill that was in flight answers (at most 3 s more)
        with self.lock:
            for _, e in run:
                if e['status'] == 'running':      # watch() has not marked it: as its ending says
                    self.mark_ended(e, e['popen'], e.get('ending') or 'sleeping')
        self.save()
        self.log('stopped' + (f' ({len(run)} put to sleep)' if run else ''))
        return len(run)

    # ----- running a proc -----
    def new_id(self, base):
        base = ''.join(c if c.isalnum() or c in '_-.' else '_' for c in base) or 'proc'
        i, n = 1, base
        while n == 'help' or n in self.procs or os.path.lexists(os.path.join(self.pdir, n)):
            i += 1
            n = f'{base}-{i}'
        return n

    def launch(self, pid_, allowed=None, expected=None, by='call'):
        """Run the target of an exec'd proc on its root PROC = K/kernel/procs/<id> (new or kept): argv its "args"; env
        AOS_PROC_SELF=PROC, AOS_KERNEL=K; cwd = --cwd or PROC; stdout+stderr appended to PROC/<its --log name>
        ("exec --log" in aos-spec/proc/kernel/log), or to /dev/null when it has none.
        The reply is out within 1 s: wait at most 0.8 s for PROC/.sock. allowed: the statuses a start may begin from, checked
        here under the lock so two starts, or a start racing a kill, cannot both pass. by: 'call' (exec, start, wake: a start that
        ends at once is told to the caller, not made again by --end-behavior, and its tries count afresh), 'kernel' (waking at its start) or
        'end' (--end-behavior: a target that cannot be run leaves it sleeping, kernend.py decides). -> (exit code, English)."""
        with self.lock:
            e = self.procs[pid_]
            if allowed and e['status'] not in allowed:
                return 1, f'{pid_} is {e["status"]}, not {" or ".join(allowed)}'
            if expected is not None and e.get('since') != expected:
                return 1, f'{pid_}: since differs (expected {expected}, found {e.get("since")}); nothing changed.'
            if self.closed:
                return 1, f'{pid_} not started: this kernel is stopping (stopped, or taken off with ext rm kernel)'
            e.pop('late', None)
            proc = os.path.join(self.pdir, pid_)
            m, why = exec_of(e['target'])
            if not m:
                if by != 'end':
                    e['status'] = 'stopped'
                    kernreg.stamp(e)
                return 1, NOT_RUN.format(t=e['target']) + why
            if os.path.islink(proc) or not os.path.isdir(proc):      # K/kernel/procs: only the kernel writes there
                return 1, f'{pid_} not started: its root {proc} is not a folder (a link, or missing)'
            sp = os.path.join(proc, '.sock')
            if os.path.islink(sp):     # nothing in its root is followed (kernold would connect)
                return 1, f'cannot start {e["target"]}: ' + kernfd.refusal(sp, os.lstat(sp), 'a socket', os.readlink(sp))
            old = kernold.still_there(proc, e.get('pid'), PROC_ENV, e.get('pid_start'))
            if old:     # never two on one root; the old one is not ours to kill ("The kernel dies before cleaning up" in aos-spec/proc/kernel)
                return 1, (f'{pid_} is still running from before this kernel started ({old}): not started a second time '
                           f'on {proc}; it stays {e["status"]} here (stop the old one, then "kernel start {pid_}")')
            if e.get('left'):
                found = kernold.procs_under(proc, first=True, lower=False)
                if found:
                    return 1, (f'{pid_} is not started a second time on {proc}: pid {found[0][0]} ({found[0][1]}) '
                               f'of its earlier run is still alive there; it stays {e["status"]}')
                e.pop('left')
            # "exec --env": its --env over the kernel's own env (never put in a log line)
            user, why = kernuser.for_proc(self.K, pid_)
            if user is None:
                return 1, f'{pid_} not started: {why}.'
            make_env = lambda base: L.exec_env({**user(base, e.get('env', {})), PROC_ENV: proc, KERNEL_ENV: self.K}, m[1])
            try:      # "Shutting in again on a start after a stop": the lists as they are now, or not started
                ns = kernns.plan(self, pid_, e, e['cwd'] or proc, m, make_env)
            except kernns.NsError as x:
                e['late'] = str(x)      # kernwake tries again; "ls -j" shows it
                return 1, f'{pid_} not started: it cannot be shut in as its lists say: {x}.'
            fds = ns[2] if ns else ()
            # "exec --log": the --log name as given, read against its root as it is now (a rename moves it along)
            lp = os.path.join(proc, e['log']) if e.get('log') else None
            try:
                # "Opening the file before start" in aos-spec/proc/kernel/log: asked for a log (--log): open PROC/<name> (appending, 0600; never
                # through a link), trim it, write the separator, join it; not asked: /dev/null
                try:
                    lf = L.open_proc_log(lp, 'kernel', e['target'], L.log_limits(os.path.join(self.dir, 'conf.json'))) if lp else L.devnull_out()
                except L.LogRefused as x:
                    return 1, f'cannot start {e["target"]}: {x}'
                except OSError as x:
                    return 1, f'cannot start {e["target"]}: its log {lp} cannot be opened ({x.strerror or x})'
                with lf:
                    mark = lf.tell() if lp else 0     # this start's lines begin here (a failure's tail)
                    tfd = os.dup(lf.fileno()) if lp else -1      # its tail, if it ends at once, from this file, not by name
                    env = ns[1] if ns else make_env(os.environ)
                    env.pop('AOS_MT_BUSY', None)
                    try:
                        p = subprocess.Popen(ns[0] if ns else [m[0], *(e.get('args') or ())], stdin=subprocess.DEVNULL, stdout=lf,
                                             stderr=subprocess.STDOUT, cwd=e['cwd'] or proc, env=env,
                                             start_new_session=True, pass_fds=fds)
                    except OSError as x:
                        if tfd >= 0:
                            os.close(tfd)
                        if by != 'end':
                            e['status'] = 'stopped'
                            kernreg.stamp(e)
                        return 1, f'cannot start {e["target"]}: {x}'
            finally:
                for fd in fds:
                    os.close(fd)
            why = '' if ns and ns[4] else kernns.record_unboxed(self.K, proc, ns[5] if ns else None)      # it runs: only now
            if why:
                self.log(f'{pid_}: {why}; the old record stays')
            e['popen'], e['status'], e['done'], e['root'] = p, 'running', threading.Event(), proc
            e['pid'] = p.pid
            e['pid_start'] = (L.proc_id(p.pid) or (None, None))[1]
            e['boot_id'] = kernold.boot_id()
            kernreg.stamp(e)
            e.pop('ending', None)
            e.pop('ns', None)
            for key in ('ended', 'exit', 'ran', 'by', 'why', 'left', 'clean', 'late', 'gave_up'):
                e.pop(key, None)
            e['asked'] = by == 'call'      # until this start is answered: see watch()
            if by == 'call':
                e.pop('restarts', None)
            if ns and ns[4]:      # "ns in ls -j": the list files used, the shared one first; only of one shut in
                e['ns'] = ns[3]
        kernreg.save_or_say(self, f'{pid_} started')      # it runs: it must get to its watch below
        self.log(f'{pid_} started: {e["target"]} (pid {p.pid}' + (f'; {"shut in" if ns[4] else "limited"} by {", ".join(ns[3])})' if ns else ')'))
        threading.Thread(target=self.watch, args=(pid_, e, p, e['done']), daemon=True).start()
        end = time.time() + 0.8
        while time.time() < end and p.poll() is None and not L.is_sock(os.path.join(proc, '.sock')):
            time.sleep(0.01)
        try:
            with self.lock:      # the answer is settled here: from now on an end is one of a proc that had started
                gone = p.poll() is not None
                if not gone and e.get('popen') is p:
                    e['asked'] = False
            if gone:
                e['done'].wait(5)
                if not lp:     # "No log by default": the exit code is all there is
                    return 1, (f'{pid_} ended at once ({ended(p.returncode)}); it keeps no log (started without --log), so '
                               'that is all there is to tell: to see why, start it again with --log, e.g. kernel exec '
                               '--log log.txt <target>\n')
                t = tail_lines(tfd, mark)
                return 1, (f'{pid_} ended at once ({ended(p.returncode)}); the last lines of its log ({lp}):\n' +
                           (t or '(nothing)\n'))
            return 0, ''
        finally:
            if tfd >= 0:
                os.close(tfd)

    def mark_ended(self, e, p, status):
        if e.get('popen') is not p:
            return
        rc = p.poll() if p is not None and not getattr(p, 'adopted', False) else None
        if 'ended' in e and e['ended'] is p:
            if e.get('exit') is None and rc is not None:
                e['exit'] = exit_fact(rc)
            return
        e['ended'] = p
        e['pid'] = e['pid_start'] = e['boot_id'] = None
        e['status'] = status
        e['ran'] = e.get('since')
        e['by'] = e.pop('why', None) or 'self'
        e['exit'] = exit_fact(rc)
        kernreg.stamp(e)

    def watch(self, pid_, e, p, done):
        """The proc ended (on its own, kill, sleep, the kernel stopping, a crash, someone's SIGKILL): first take away the
        call entries it left ("Cleanup when a proc ends" in aos-spec/proc/kernel), then mark it (stopped, or sleeping when that is why it was ended)."""
        # The exit of one taken back cannot be read; its own P/state tells whether it stopped in order. Read before the unlink below.
        root = os.path.join(self.pdir, pid_)
        state = os.path.join(root, 'state')
        had = getattr(p, 'adopted', False) and wait_state(p, state)
        p.wait()
        clean = had and not e.get('ns') and said_stop(state)      # one shut in was told to stop by its box, not by anyone (its kernel was gone)
        gone = cleanup_entries(root)
        try:      # one cut off (kill -9) leaves its PROC/state saying running; it ended, so it goes
            os.unlink(state)
        except OSError:
            pass
        if is_kernel(root):
            found = kernold.procs_under(root, (os.getpid(),))
            if found:
                self.log(f'{pid_} was a kernel and ended; still alive under its root: {kernold.left_text(found)}; '
                         f'they are left running (start {pid_} again to take them back, or end them yourself)')
        again, wait = False, None
        if getattr(p, 'adopted', False) and e.get('ns'):
            until = time.time() + BOX_WAIT
            while kernold.procs_under(root, first=True, lower=False) and time.time() < until:
                time.sleep(0.05)
        with self.lock:
            if e.get('popen') is p:
                ending = e.pop('ending', None)
                adopted = getattr(p, 'adopted', False)
                if adopted and ending is None:
                    found = kernold.procs_under(root, lower=False)
                    if found:
                        e['left'] = True
                        live = ', '.join(f'pid {pid} ({env})' for pid, env in found)
                        self.log(f'{pid_} ended, but these are still alive on its root: {live}: it is not started again while they live')
                    elif e.get('ns') and not self.closed:      # ns-run ends a shut-in proc because its kernel is gone, not by itself
                        ending, again = 'sleeping', e.get('boot_behavior') != 'stay'
                failed = not clean if adopted else p.returncode != 0
                if ending is None and not e.get('asked') and not e.get('left') and wanted(e, failed):
                    wait = self.end_wait(pid_, e)
                    ending = None if wait is None else 'sleeping'      # until its next start: also woken when this kernel stops before that
                self.mark_ended(e, p, ending or 'stopped')
                if clean and e['by'] == 'self':
                    e['clean'] = True
                how = 'exit unknown (taken back from an earlier run)' if adopted else f'exit {p.returncode}'
                self.log(f'{pid_} ended ({how}), now {e["status"]}' +
                         (f'; took away {len(gone)} call entr{"y" if len(gone) == 1 else "ies"} it left' if gone else ''))
                if wait is not None:
                    self.start_again(pid_, e, wait)
        kernreg.save_or_say(self, f'{pid_} ended')
        done.set()
        if again:
            late = self.wake_one(pid_)
            self.wake_later([late] if late else [])

    def terminate(self, e):
        """SIGTERM to its process group ("kill lets it stop itself first" in aos-spec/proc/kernel) (it stops by itself and answers its calls in flight), at most
        grace_wait(e) s, then SIGKILL to the group and everything below the proc's process; then wait for watch() to take
        away what it left ("Cleanup when a proc ends"). A proc that is a kernel
        too (a kernel, an agent that took on kernel: PROC/kernel/ is a folder) gets KERNEL_WAIT s by default, so it can put the procs
        under it to sleep first (5 s each) instead of being cut off with them left running (aos-spec/proc/kernel/impl)."""
        p, done = e.get('popen'), e.get('done')
        if p is None:
            return
        if p.poll() is None:
            adopted = getattr(p, 'adopted', False)
            if adopted:
                p.send_signal(signal.SIGTERM)
            if not adopted or p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except OSError:
                    pass
            try:
                p.wait(grace_wait(e))
            except subprocess.TimeoutExpired:
                if not adopted or p.poll() is None:
                    # A grandchild in its own session is found while its parent lives, not once handed over to init.
                    L.killtree(p)
                p.wait()
        if done is not None:
            done.wait(5)

    def wait_ended(self, e):
        """A kill is ending this proc already: wait (bounded, as kill is) until it is gone and cleaned up."""
        if e.get('done') is not None:
            e['done'].wait(max(KERNEL_WAIT + KILL_WAIT, grace_wait(e)) + 5)

    def stop_added(self, e):
        """An added proc is not ours (no PID): ask it to ctl stop. -> (0 or 1, English)."""
        rc, out = L.req_capture(e['target'], ['ctl', 'stop'], b'', timeout=10)
        if rc == L.NO_TRAILER:      # "Incomplete reply" in aos-spec/base/req: no closing frame = it did not answer in full
            out = 'it did not answer in full: ' + out
        return (1 if rc else 0), out
