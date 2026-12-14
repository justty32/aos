# kernlib.py: the kernel side of the agent-1207 prototype, shared by `kernel` (a kernel of its own) and agent.py (a running agent is a kernel for its subagents, as-kernel rule 1) -- spec-1208 kernel.md (kernel 0.2.0) on the base spec's operation and request rules: exec [--cwd] [--log <name>] (the proc's root PROC = K/kernel/procs/<id>, a real folder; with --log (12-14, kernel rule 38) PROC/<name> opened by the kernel: never through a link (nothing in a proc's root is followed: kernfd.py), trimmed, a separator line, 0600, the target's stdout+stderr joined to it; without, they go to /dev/null; env AOS_PROC_SELF=PROC, AOS_KERNEL=K), kill (SIGTERM, 5 s, SIGKILL; 20 s for a proc that is a kernel too, kernel rule 3), add, rm [--kill], ls [-l|-j] [-c K [-p P]] (added ones: "added"), start, sleep, wake, procs; stopped procs are kept (K/kernel/registry.json, on unless K/kernel/conf.json says {"registry": "off"}, kernel rule 39: off, the names live in memory only and a kernel started again knows none); when an exec'd proc ends, the call entries it left (.sock, .in, .out; two levels) are taken away before it is marked stopped or sleeping (kernel rule 30); the kernel's own log lines ("<time> kernel: ...") go to its stderr, which is joined to the log it was asked for, or /dev/null (kernel rule 29). This file: serving, running and ending a proc; the calls themselves are the mixin kerncalls.KernelCalls (exec --env: kernenv.py, kernel rule 36; rename: kernrename.py, rule 37), the registry is kernreg.py (written 0600: it keeps the --env values), kernold.py: is a proc of an earlier run still there, and the lock K/kernel/pid every kernel holds on its root while it runs (taken before the registry is read; a registry it cannot read stops it: kernreg.Unreadable).
import os, signal, subprocess, threading, time

import aoslib as L
import kernold
import kernreg     # the registry K/kernel/registry.json (0600, it keeps --env) and a kernel rename cut off half-way
import kernns      # a proc shut in by a namespace: S/kernel/ns (line alt-ns-1212)
import kernfd      # nothing inside a proc's root is followed (line alt-ns-1212b)
from kerncalls import USAGE, KernelCalls, NOT_RUN, exec_of     # the calls (a mixin); USAGE: `kernel` prints it too

PROC_ENV, KERNEL_ENV = 'AOS_PROC_SELF', 'AOS_KERNEL'     # kernel v0.1.0, v0.1.5
KILL_WAIT = 5          # user-advice 12-07: kill waits 5 s after SIGTERM before SIGKILL
KERNEL_WAIT = 20       # kernel rule 3: a proc that is a kernel too (PROC/kernel/ is there) first puts its own to sleep, 5 s each
TAIL = 20              # kernel rule 27: exec that ends at once: at most 20 last lines of PROC/log (this start's) in the failure text
ENTRY_SUFFIXES = ('.sock', '.in', '.out')


def cleanup_entries(X):
    """kernel rule 30: take away the call entries a proc that ended left on its root X: X/.sock, X/.in, X/.out;
    X/<name>.sock|.in|.out; X/<name>/.sock|.in|.out -- these two levels only (X/kernel/procs below is not touched), and only
    what really is a socket or a FIFO (a plain file, a folder, a link stays). Not there = fine. Through folder fds, never
    through a link the proc put there (line alt-ns-1212b). -> what was taken away."""
    import stat as _st
    gone = []

    def drop(dfd, n, p):
        try:
            m = os.stat(n, dir_fd=dfd, follow_symlinks=False).st_mode
        except OSError:
            return
        if _st.S_ISSOCK(m) or _st.S_ISFIFO(m):
            try:
                os.unlink(n, dir_fd=dfd)
                gone.append(p)
            except OSError:
                pass
    try:
        xfd = os.open(X, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError:
        return gone
    try:
        for n in sorted(os.listdir(xfd)):
            p = os.path.join(X, n)
            if n in ENTRY_SUFFIXES or (n.endswith(ENTRY_SUFFIXES) and n not in ENTRY_SUFFIXES):
                drop(xfd, n, p)
            try:
                sfd = os.open(n, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=xfd)
            except OSError:
                continue      # not a folder, or a link
            try:
                for suf in ENTRY_SUFFIXES:
                    drop(sfd, suf, os.path.join(p, suf))
            finally:
                os.close(sfd)
    finally:
        os.close(xfd)
    return gone


def is_kernel(proc):
    """The proc on root proc is a kernel too: proc/kernel/ is a folder (not a link) -- a kernel under a kernel (kernel rule
    34), or an agent that took on kernel (as-kernel rule 1). None: no."""
    import stat as _st
    try:
        return bool(proc) and _st.S_ISDIR(os.lstat(os.path.join(proc, 'kernel')).st_mode)
    except OSError:
        return False


def ended(rc):
    """kernel rule 27: how it ended -- its exit code, or the signal."""
    if rc is not None and rc < 0:
        try:
            return f'signal {signal.Signals(-rc).name}'
        except ValueError:
            return f'signal {-rc}'
    return f'exit {rc}'


def tail_lines(fd, start, n=TAIL):
    """The last n lines of the log open as fd (this start's: from the offset start) -- from the file the kernel opened,
    not by its name again (the proc may have put something else there since)."""
    try:
        b = os.pread(fd, max(0, os.fstat(fd).st_size - start), start)
    except OSError:
        return ''
    lines = b.decode('utf-8', 'replace').splitlines()
    return ''.join(x + '\n' for x in lines[-n:])


class Kernel(KernelCalls):
    """One kernel rooted at K: everything of its own is under K/kernel/ (the recommended "wrapped in subdomains" layout,
    request rule 9). procs: id -> {"kind": exec|add, "target", "cwd", "status": running|stopped|sleeping, "popen",
    "env" (--env, kernel rule 36), "busy" (calls on it in flight, kernel rule 37)}."""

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
        self.registry_on, note = kernreg.registry_on(self.dir)      # kernel rule 39: read once, here
        if note:
            self.log(note)
        self.load()

    def log(self, msg):
        """kernel rule 29: the kernel's own log is its stderr, joined to its log when one was asked for (--log: by whoever
        started it, or by the top kernel itself), else /dev/null; a line is "<time> kernel: <one sentence>" (proc rule 14).
        An agent that is a kernel too writes the same lines into its one log."""
        L.logline('kernel', msg)

    def fail(self, out, msg, rc=1):
        """A failure says who failed (user-advice 12-07: the kernel, by its root) -- a forwarded reply is the proc's own."""
        out.write(L.err_text(f'kernel {self.K}: {msg}'))
        return rc

    # ----- the registry (stopped procs are kept, kernel v0.1.4): kernreg.py (0600; a rename cut off half-way) -----
    def save(self):
        kernreg.save(self)

    def load(self):
        kernreg.load(self)

    # ----- serving -----
    def serve(self):
        """K/kernel/.sock (argv without "kernel"), the only call entry under K/kernel/ (user 12-13: no K/kernel/<sub>.sock;
        "K/kernel/ls" is no root, "K/kernel ls" is)."""
        sp = os.path.join(self.dir, '.sock')
        self.servers.append(L.serve(sp, self.cmd, 'kernel'))

    def wake_all(self):
        """kernel v0.1.4: the procs put to sleep when the kernel last stopped wake up when it starts again; so do the ones
        it was running when it was cut off (user 12-09 paragraph 295; load() marked them sleeping)."""
        with self.lock:
            ids = [i for i, e in self.procs.items() if e['status'] == 'sleeping']
        for i in ids:
            e = self.hold(i, 'sleeping')      # still there under this id, still sleeping (a kernel rename may have come first)
            if not e:
                continue
            try:
                rc, msg = self.launch(i)
            finally:
                self.release(e)
            self.log(f'{i} woken' if rc == 0 else f'{i} did not wake: {L.one_line(msg)}')

    def shutdown(self, extra_servers=()):
        """Stop taking calls (let the replies being sent end, at most 1 s), then put every proc we run to sleep (SIGTERM,
        5 s, SIGKILL; all at once) and mark it sleeping, so the next start wakes it. No proc starts once this began (a
        call already in flight is refused); the K/kernel/*.sock entries go with the servers. -> how many were put to
        sleep."""
        with self.lock:
            self.closed = True
        L.stop_serving_all(list(self.servers) + list(extra_servers), 1)
        self.servers = []
        with self.lock:
            run = [(i, e) for i, e in self.procs.items() if e['kind'] == 'exec' and e['status'] == 'running']
            for _, e in run:
                e['ending'] = 'sleeping'
        ths = [threading.Thread(target=self.terminate, args=(e,)) for _, e in run]
        for th in ths:
            th.start()
        for th in ths:
            th.join()
        with self.lock:
            for _, e in run:
                e['status'] = 'sleeping'
        self.save()
        self.log('stopped' + (f' ({len(run)} put to sleep)' if run else ''))
        return len(run)

    # ----- running a proc -----
    def new_id(self, base):
        base = ''.join(c if c.isalnum() or c in '_-.' else '_' for c in base) or 'proc'
        i, n = 1, base
        while n in self.procs or os.path.lexists(os.path.join(self.pdir, n)):
            i += 1
            n = f'{base}-{i}'
        return n

    def launch(self, pid_):
        """Run the target of an exec'd proc on its root PROC = K/kernel/procs/<id> (new or kept): no argv; env
        AOS_PROC_SELF=PROC, AOS_KERNEL=K (v0.1.5); cwd = --cwd or PROC; stdout+stderr appended to PROC/<its --log name>
        (kernel rule 38), or to /dev/null when it has none.
        The reply is out within 1 s: wait at most 0.8 s for PROC/.sock. -> (exit code, English)."""
        with self.lock:
            e = self.procs[pid_]
            if self.closed:
                return 1, f'{pid_} not started: this kernel is stopping (stopped, or taken off with ext rm kernel)'
            proc = os.path.join(self.pdir, pid_)
            m, why = exec_of(e['target'])
            if not m:
                e['status'] = 'stopped'
                return 1, NOT_RUN.format(t=e['target']) + why
            if os.path.islink(proc) or not os.path.isdir(proc):      # K/kernel/procs: only the kernel writes there
                return 1, f'{pid_} not started: its root {proc} is not a folder (a link, or missing)'
            sp = os.path.join(proc, '.sock')
            if os.path.islink(sp):     # line alt-ns-1212b: nothing in its root is followed (kernold would connect)
                return 1, f'cannot start {e["target"]}: ' + kernfd.refusal(sp, os.lstat(sp), 'a socket', os.readlink(sp))
            old = kernold.still_there(proc, e.get('pid'), PROC_ENV)
            if old:     # user 12-09 paragraph 295: never two on one root; the old one is not ours to kill (kernel rule 32)
                return 1, (f'{pid_} is still running from before this kernel started ({old}): not started a second time '
                           f'on {proc}; it stays {e["status"]} here (stop the old one, then "kernel start {pid_}")')
            try:      # S/kernel/ns: shut in by a namespace, or refused with the line of the list and why
                ns = kernns.plan(self.K, proc, e['cwd'] or proc, m)
            except kernns.NsError as x:
                return 1, f'cannot start {e["target"]} shut in by a namespace: {x}'
            fds = ns[2] if ns else ()
            # kernel rule 38: the --log name as given, read against its root as it is now (a rename moves it along)
            lp = os.path.join(proc, e['log']) if e.get('log') else None
            try:
                # kernel rules 27, 28, proc rules 12-13: asked for a log (--log): open PROC/<name> (appending, 0600; never
                # through a link), trim it, write the separator, join it; not asked: /dev/null
                try:
                    lf = L.open_proc_log(lp, 'kernel', e['target']) if lp else L.devnull_out()
                except L.LogRefused as x:
                    return 1, f'cannot start {e["target"]}: {x}'
                except OSError as x:
                    return 1, f'cannot start {e["target"]}: its log {lp} cannot be opened ({x.strerror or x})'
                with lf:
                    mark = lf.tell() if lp else 0     # this start's lines begin here (kernel rule 28: a failure's tail)
                    tfd = os.dup(lf.fileno()) if lp else -1      # its tail, if it ends at once, from this file, not by name
                    # kernel rule 36: its --env over the kernel's own env (never put in a log line)
                    env = L.exec_env({**os.environ, **e.get('env', {}), PROC_ENV: proc, KERNEL_ENV: self.K}, m[1])
                    env.pop('AOS_MT_BUSY', None)
                    try:
                        p = subprocess.Popen(ns[0] if ns else [m[0]], stdin=subprocess.DEVNULL, stdout=lf,
                                             stderr=subprocess.STDOUT, cwd=e['cwd'] or proc, env=env,
                                             start_new_session=True, pass_fds=fds)
                    except OSError as x:
                        if tfd >= 0:
                            os.close(tfd)
                        e['status'] = 'stopped'
                        return 1, f'cannot start {e["target"]}: {x}'
            finally:
                for fd in fds:
                    os.close(fd)
            e['popen'], e['status'], e['done'], e['root'] = p, 'running', threading.Event(), proc
            e.pop('ending', None)
            e.pop('ns', None)
            if ns:
                e['ns'] = ns[1]
        self.save()
        self.log(f'{pid_} started: {e["target"]} (pid {p.pid}' + (f'; shut in by a namespace: {ns[1]})' if ns else ')'))
        threading.Thread(target=self.watch, args=(pid_, e, p, e['done']), daemon=True).start()
        end = time.time() + 0.8
        while time.time() < end and p.poll() is None and not L.is_sock(os.path.join(proc, '.sock')):
            time.sleep(0.01)
        try:
            if p.poll() is not None:
                e['done'].wait(5)
                if not lp:     # kernel rule 27: no log, the exit code is all there is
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

    def watch(self, pid_, e, p, done):
        """The proc ended (on its own, kill, sleep, the kernel stopping, a crash, someone's SIGKILL): first take away the
        call entries it left (kernel rule 30), then mark it (stopped, or sleeping when that is why it was ended)."""
        p.wait()
        gone = cleanup_entries(os.path.join(self.pdir, pid_))
        try:      # user 12-09 paragraph 297: one cut off (kill -9) leaves its PROC/state saying running; it ended, so it goes
            os.unlink(os.path.join(self.pdir, pid_, 'state'))
        except OSError:
            pass
        with self.lock:
            if e.get('popen') is p:
                e['status'] = e.pop('ending', None) or 'stopped'
                self.log(f'{pid_} ended (exit {p.returncode}), now {e["status"]}' +
                         (f'; took away {len(gone)} call entr{"y" if len(gone) == 1 else "ies"} it left' if gone else ''))
        self.save()
        done.set()

    def terminate(self, e):
        """kernel rule 3: SIGTERM to its process group (it stops by itself and answers its calls in flight), at most
        KILL_WAIT s, then SIGKILL; then wait for watch() to take away what it left (kernel rule 30). A proc that is a kernel
        too (a kernel, an agent that took on kernel: PROC/kernel/ is a folder) gets KERNEL_WAIT s, so it can put the procs
        under it to sleep first (5 s each) instead of being cut off with them left running (aos-boot plan, 12-14)."""
        p, done = e.get('popen'), e.get('done')
        if p is None:
            return
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except OSError:
                pass
            try:
                p.wait(KERNEL_WAIT if is_kernel(e.get('root')) else KILL_WAIT)
            except subprocess.TimeoutExpired:
                L.killpg(p)
                p.wait()
        if done is not None:
            done.wait(5)

    def stop_added(self, e):
        """An added proc is not ours (no PID): ask it to ctl stop. -> (0 or 1, English)."""
        rc, out = L.req_capture(e['target'], ['ctl', 'stop'], b'', timeout=10)
        if rc == L.NO_TRAILER:      # v0.0.9 rule 6: no trailer = it did not answer in full
            out = 'it did not answer in full: ' + out
        return (1 if rc else 0), out
