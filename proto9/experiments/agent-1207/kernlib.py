# kernlib.py: the kernel side of the agent-1207 prototype, shared by `kernel` (a kernel of its own) and agent.py (a running agent is a kernel for its subagents, as-kernel rule 1) -- spec-1208 kernel.md (kernel 0.2.0) on the base spec's operation and request rules: exec [--cwd] (the proc's root PROC = K/kernel/procs/<id>, a real folder; PROC/log opened by the kernel: never through a link (nothing in a proc's root is followed: kernfd.py), trimmed, a separator line, 0600, the target's stdout+stderr joined to it; env AOS_PROC_SELF=PROC, AOS_KERNEL=K), kill (SIGTERM, 5 s, SIGKILL), add, rm [--kill], ls [-l] (added ones: "added"), start, sleep, wake, procs; stopped procs are kept (K/kernel/registry.json); when an exec'd proc ends, the call entries it left (.sock, .in, .out; two levels) are taken away before it is marked stopped or sleeping (kernel rule 30); the kernel's own log lines ("<time> kernel: ...") go to its stderr, which is joined to K/log (kernel rule 29). This file: the registry, serving, running and ending a proc; the calls themselves are the mixin kerncalls.KernelCalls (kernold.py: is a proc of an earlier run still there).
import json, os, signal, subprocess, threading, time

import aoslib as L
import kernold
import kernns      # a proc shut in by a namespace: S/kernel/ns (line alt-ns-1212)
import kernfd      # nothing inside a proc's root is followed (line alt-ns-1212b)
from kerncalls import USAGE, KernelCalls, NOT_RUN, exec_of     # the calls (a mixin); USAGE: `kernel` prints it too

PROC_ENV, KERNEL_ENV = 'AOS_PROC_SELF', 'AOS_KERNEL'     # kernel v0.1.0, v0.1.5
KILL_WAIT = 5          # user-advice 12-07: kill waits 5 s after SIGTERM before SIGKILL
TAIL = 20              # kernel rule 27: exec that ends at once: at most 20 last lines of PROC/log (this start's) in the failure text
SUBS = ('exec', 'kill', 'add', 'rm', 'ls', 'start', 'sleep', 'wake')   # each also gets K/kernel/<sub>.sock (log: K/kernel/log is a readable file)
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
    request rule 9). procs: id -> {"kind": exec|add, "target", "cwd", "status": running|stopped|sleeping, "popen"}."""

    def __init__(self, root):
        self.K = os.path.abspath(root)
        self.dir = os.path.join(self.K, 'kernel')
        self.pdir = os.path.join(self.dir, 'procs')
        os.makedirs(self.pdir, exist_ok=True)
        self.reg = os.path.join(self.dir, 'registry.json')
        self.lock = threading.RLock()
        self.procs = {}
        self.servers = []
        self.closed = False      # set by shutdown: no proc starts from then on (one already inside a call is refused too)
        self.load()

    def log(self, msg):
        """kernel rule 29: the kernel's own log is its stderr, joined to K/log (by whoever started it, or by the top kernel
        itself); a line is "<time> kernel: <one sentence>" (proc rule 14). An agent that is a kernel too writes the same
        lines into its one X/log."""
        L.logline('kernel', msg)

    def fail(self, out, msg, rc=1):
        """A failure says who failed (user-advice 12-07: the kernel, by its root) -- a forwarded reply is the proc's own."""
        out.write(L.err_text(f'kernel {self.K}: {msg}'))
        return rc

    # ----- the registry (stopped procs are kept, kernel v0.1.4) -----
    def save(self):
        with self.lock:      # one writer at a time: they share the temp file
            # pid (ours): of one running now, so a kernel started again after a cut-off can tell it is still alive
            d = {i: dict({k: e[k] for k in ('kind', 'target', 'cwd', 'status')},
                         pid=e['popen'].pid if e.get('popen') is not None and e['status'] == 'running' else None,
                         **({'ns': e['ns']} if e.get('ns') else {}))      # ns: the list it was last started with (shut in)
                 for i, e in self.procs.items()}
            tmp = self.reg + '.tmp'
            with open(tmp, 'w') as fh:
                json.dump(d, fh, indent=1)
            os.replace(tmp, self.reg)

    def load(self):
        try:
            with open(self.reg) as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            return
        for i, e in d.items():
            e = dict(e, popen=None, done=None)
            if e['kind'] == 'exec' and e['status'] == 'running':     # we ended without putting it to sleep (cut off)
                e['status'] = 'sleeping'       # user 12-09 paragraph 295: it starts again, with the sleeping ones
                self.log(f'{i} was running when this kernel was cut off: it starts again with the sleeping ones')
            self.procs[i] = e

    # ----- serving -----
    def serve(self):
        """K/kernel/.sock (argv without "kernel") and K/kernel/<sub>.sock (rule 4 looks down only: K/kernel/ls is a root
        only if something is there)."""
        sp = os.path.join(self.dir, '.sock')
        self.servers.append(L.serve(sp, self.cmd, 'kernel'))
        for sub in SUBS:
            sp = os.path.join(self.dir, sub + '.sock')
            self.servers.append(L.serve(sp, lambda argv, stdin, out, sub=sub: self.cmd([sub] + argv, stdin, out), 'kernel'))

    def wake_all(self):
        """kernel v0.1.4: the procs put to sleep when the kernel last stopped wake up when it starts again; so do the ones
        it was running when it was cut off (user 12-09 paragraph 295; load() marked them sleeping)."""
        with self.lock:
            ids = [i for i, e in self.procs.items() if e['status'] == 'sleeping']
        for i in ids:
            rc, msg = self.launch(i)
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
        AOS_PROC_SELF=PROC, AOS_KERNEL=K (v0.1.5); cwd = --cwd or PROC; stdout+stderr appended to PROC/log (v0.1.3).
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
            lp = os.path.join(proc, 'log')
            try:
                # kernel rule 28, proc rules 12-13: open PROC/log (appending, 0600; never through a link), trim it,
                # write the separator, join it
                try:
                    lf = L.open_proc_log(lp, 'kernel', e['target'])
                except L.LogRefused as x:
                    return 1, f'cannot start {e["target"]}: {x}'
                with lf:
                    mark = lf.tell()      # this start's lines begin here (kernel rule 28: the tail of a failure is from here)
                    tfd = os.dup(lf.fileno())      # its tail, if it ends at once, is read from this file, not by name
                    env = L.exec_env(dict(os.environ, **{PROC_ENV: proc, KERNEL_ENV: self.K}), m[1])
                    env.pop('AOS_MT_BUSY', None)
                    try:
                        p = subprocess.Popen(ns[0] if ns else [m[0]], stdin=subprocess.DEVNULL, stdout=lf,
                                             stderr=subprocess.STDOUT, cwd=e['cwd'] or proc, env=env,
                                             start_new_session=True, pass_fds=fds)
                    except OSError as x:
                        os.close(tfd)
                        e['status'] = 'stopped'
                        return 1, f'cannot start {e["target"]}: {x}'
            finally:
                for fd in fds:
                    os.close(fd)
            e['popen'], e['status'], e['done'] = p, 'running', threading.Event()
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
                t = tail_lines(tfd, mark)
                return 1, (f'{pid_} ended at once (exit {p.returncode}); the last lines of its log ({lp}):\n' +
                           (t or '(nothing)\n'))
            return 0, ''
        finally:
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
        KILL_WAIT s, then SIGKILL; then wait for watch() to take away what it left (kernel rule 30)."""
        p, done = e.get('popen'), e.get('done')
        if p is None:
            return
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except OSError:
                pass
            try:
                p.wait(KILL_WAIT)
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
