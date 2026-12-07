# kernlib.py: the kernel side of the agent-1207 prototype, shared by `kernel` (a kernel of its own) and agent.py (a running agent is a kernel for its subagents, agent v0.1.10) -- kernel v0.1.0-0.1.5 on call format v0.0.9: exec [--cwd] (the proc's root PROC = K/kernel/procs/<id>, a real folder; the target's stdout+stderr go into PROC/log; env AOS_PROC_SELF=PROC, AOS_KERNEL=K), kill, add, rm [--kill], ls [-l], start, sleep, wake, procs, log; stopped procs are kept (K/kernel/registry.json); the kernel's own log is K/kernel/log.
import json, os, shutil, signal, subprocess, threading, time

import aoslib as L

PROC_ENV, KERNEL_ENV = 'AOS_PROC_SELF', 'AOS_KERNEL'     # kernel v0.1.0, v0.1.5
KILL_WAIT = 5          # user-advice 12-07: kill waits 5 s after SIGTERM before SIGKILL
TAIL = 20              # exec that ends at once: at most this many last lines of PROC/log in the failure text
SUBS = ('exec', 'kill', 'add', 'rm', 'ls', 'start', 'sleep', 'wake')   # each also gets K/kernel/<sub>.sock (log: K/kernel/log is a readable file)
USAGE = ('usage: kernel exec [--cwd <abs>] <target> | kill <id> | add <target> | rm [--kill] <id> | ls [-l] | start <id> | '
         'sleep <id> | wake <id> | procs <id> <argv...> | log')


def tail_lines(path, start, n=TAIL):
    try:
        with open(path, 'rb') as fh:
            fh.seek(start)
            b = fh.read()
    except OSError:
        return ''
    lines = b.decode('utf-8', 'replace').splitlines()
    return ''.join(x + '\n' for x in lines[-n:])


class Kernel:
    """One kernel rooted at K: everything of its own is under K/kernel/ (the "wrapped in subdomains" rule, call format
    v0.0.10 rule 9). procs: id -> {"kind": exec|add, "target", "cwd", "status": running|stopped|sleeping, "popen"}."""

    def __init__(self, root):
        self.K = os.path.abspath(root)
        self.dir = os.path.join(self.K, 'kernel')
        self.pdir = os.path.join(self.dir, 'procs')
        os.makedirs(self.pdir, exist_ok=True)
        self.logpath = os.path.join(self.dir, 'log')
        self.logf = open(self.logpath, 'a', buffering=1)
        self.reg = os.path.join(self.dir, 'registry.json')
        self.lock = threading.RLock()
        self.procs = {}
        self.servers = []
        self.load()

    def log(self, msg):
        self.logf.write(f'kernel[{os.getpid()}] {msg}\n')

    def fail(self, out, msg, rc=1):
        """A failure says who failed (user-advice 12-07: the kernel, by its root) -- a forwarded reply is the proc's own."""
        out.write(L.err_text(f'kernel {self.K}: {msg}'))
        return rc

    # ----- the registry (stopped procs are kept, kernel v0.1.4) -----
    def save(self):
        with self.lock:      # one writer at a time: they share the temp file
            d = {i: {k: e[k] for k in ('kind', 'target', 'cwd', 'status')} for i, e in self.procs.items()}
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
            e = dict(e, popen=None)
            if e['kind'] == 'exec' and e['status'] == 'running':     # we ended without putting it to sleep: lost it
                e['status'] = 'stopped'
                self.log(f'{i} was running when this kernel last ended without stopping it: marked stopped')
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
        """kernel v0.1.4: the procs put to sleep when the kernel last stopped wake up when it starts again."""
        with self.lock:
            ids = [i for i, e in self.procs.items() if e['status'] == 'sleeping']
        for i in ids:
            rc, msg = self.launch(i)
            self.log(f'{i} woken' if rc == 0 else f'{i} did not wake: {L.one_line(msg)}')

    def shutdown(self, extra_servers=()):
        """Stop taking calls (let the replies being sent end, at most 1 s), then put every proc we run to sleep (SIGTERM,
        5 s, SIGKILL; all at once) and mark it sleeping, so the next start wakes it."""
        L.stop_serving_all(list(self.servers) + list(extra_servers), 1)
        with self.lock:
            run = [(i, e) for i, e in self.procs.items() if e['kind'] == 'exec' and e['status'] == 'running']
            for _, e in run:
                e['status'] = 'sleeping'
        ths = [threading.Thread(target=self.terminate, args=(e,)) for _, e in run]
        for th in ths:
            th.start()
        for th in ths:
            th.join()
        self.save()
        self.log('stopped' + (f' ({len(run)} put to sleep)' if run else ''))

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
            proc = os.path.join(self.pdir, pid_)
            m = L.method(e['target'])
            if not m or m[0] != 'exec':
                e['status'] = 'stopped'
                return 1, f'cannot start {e["target"]}: it cannot be self-executed (no executable, no .exec)'
            lp = os.path.join(proc, 'log')
            with open(lp, 'ab') as lf:
                mark = lf.tell()
                env = dict(os.environ, **{PROC_ENV: proc, KERNEL_ENV: self.K})
                try:
                    p = subprocess.Popen([m[1]], stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT,
                                         cwd=e['cwd'] or proc, env=env, start_new_session=True)
                except OSError as x:
                    e['status'] = 'stopped'
                    return 1, f'cannot start {e["target"]}: {x}'
            e['popen'], e['status'] = p, 'running'
        self.save()
        self.log(f'{pid_} started: {e["target"]} (pid {p.pid})')
        threading.Thread(target=self.watch, args=(pid_, e, p), daemon=True).start()
        end = time.time() + 0.8
        while time.time() < end and p.poll() is None and not L.is_sock(os.path.join(proc, '.sock')):
            time.sleep(0.01)
        if p.poll() is not None:
            t = tail_lines(lp, mark)
            return 1, (f'{pid_} ended at once (exit {p.returncode}); the last lines of its log ({lp}):\n' +
                       (t or '(nothing)\n') + f'It is kept, stopped: "kernel start {pid_}" runs it again, '
                       f'"kernel rm --kill {pid_}" deletes it.')
        return 0, ''

    def watch(self, pid_, e, p):
        p.wait()
        with self.lock:
            if e.get('popen') is p and e['status'] == 'running':     # it ended on its own (ctl stop, a crash): kept, stopped
                e['status'] = 'stopped'
                self.log(f'{pid_} ended (exit {p.returncode})')
            elif e.get('popen') is p:
                self.log(f'{pid_} ended (exit {p.returncode}), now {e["status"]}')
        self.save()

    def terminate(self, e):
        """SIGTERM to its process group, at most KILL_WAIT s, then SIGKILL."""
        p = e.get('popen')
        if p is None or p.poll() is not None:
            return
        try:
            os.killpg(p.pid, signal.SIGTERM)
        except OSError:
            pass
        try:
            p.wait(KILL_WAIT)
        except subprocess.TimeoutExpired:
            L.killpg(p)
            p.wait()

    def stop_added(self, e):
        """An added proc is not ours (no PID): ask it to ctl stop. -> (0 or 1, English)."""
        rc, out = L.call_capture(e['target'], ['ctl', 'stop'], b'', timeout=10)
        if rc == L.NO_TRAILER:      # v0.0.9 rule 6: no trailer = it did not answer in full
            out = 'it did not answer in full: ' + out
        return (1 if rc else 0), out

    # ----- the calls -----
    def get(self, i):
        with self.lock:
            return self.procs.get(i)

    def cmd(self, argv, stdin, out):
        if not argv:
            raise L.UsageError(USAGE)
        sub, rest = argv[0], argv[1:]
        if sub == 'exec':
            p = L.AP('kernel exec')
            p.add_argument('--cwd')
            p.add_argument('target')
            a = p.parse_args(rest)
            bad = L.path_check('kernel exec', a.target, 'this kernel only takes (absolute) unix paths')
            if bad:
                return self.fail(out, bad[1], bad[0])
            cwd = None
            if a.cwd is not None:
                bad = L.path_check('kernel exec --cwd', a.cwd, 'a cwd is a unix folder')
                if bad:
                    return self.fail(out, bad[1], bad[0])
                cwd = os.path.normpath(a.cwd)
                if not os.path.isdir(cwd):
                    return self.fail(out, f'kernel exec --cwd: {cwd} is not a folder')
            target = os.path.normpath(a.target)
            m = L.method(target)
            if not m or m[0] != 'exec':
                return self.fail(out, f'cannot start {target}: it cannot be self-executed (no executable, no .exec)')
            with self.lock:
                pid_ = self.new_id(os.path.basename(target.rstrip('/')))
                os.makedirs(os.path.join(self.pdir, pid_))
                self.procs[pid_] = {'kind': 'exec', 'target': target, 'cwd': cwd, 'status': 'stopped', 'popen': None}
            rc, msg = self.launch(pid_)
            if rc:
                return self.fail(out, msg)
            out.write(pid_ + '\n')
            return 0
        if sub in ('start', 'wake', 'sleep', 'kill'):
            if len(rest) != 1:
                raise L.UsageError(f'usage: kernel {sub} <id>')
            i = rest[0]
            e = self.get(i)
            if not e:
                return self.fail(out, f'no proc "{i}"')
            return getattr(self, 'c_' + sub)(i, e, out)
        if sub == 'add':
            if len(rest) != 1:
                raise L.UsageError('usage: kernel add <target>')
            bad = L.path_check('kernel add', rest[0], 'this kernel only takes (absolute) unix paths')
            if bad:
                return self.fail(out, bad[1], bad[0])
            target = os.path.normpath(rest[0])
            if not L.method(target):
                return self.fail(out, f'cannot add {target}: nothing to call there (not an aos proc)')
            with self.lock:
                pid_ = self.new_id(os.path.basename(target.rstrip('/')))
                self.procs[pid_] = {'kind': 'add', 'target': target, 'cwd': None, 'status': 'running', 'popen': None}
                os.symlink(target, os.path.join(self.pdir, pid_))
            self.save()
            out.write(pid_ + '\n')
            return 0
        if sub == 'rm':
            p = L.AP('kernel rm')
            p.add_argument('--kill', action='store_true')
            p.add_argument('id')
            a = p.parse_args(rest)
            return self.c_rm(a.id, a.kill, out)
        if sub == 'ls':
            p = L.AP('kernel ls')
            p.add_argument('-l', '--long', action='store_true')
            a = p.parse_args(rest)
            with self.lock:
                for i in sorted(self.procs):
                    e = self.procs[i]
                    out.write(f'{i}\t{e["status"]}\t{e["target"]}\n' if a.long else i + '\n')
            return 0
        if sub == 'log':
            if rest:
                raise L.UsageError('usage: kernel log')
            with open(self.logpath, 'rb') as fh:
                out.write(fh.read())
            return 0
        if sub == 'procs':
            if not rest:
                raise L.UsageError('usage: kernel procs <id> <argv...>')
            if not self.get(rest[0]):      # v0.1.2: no such proc -> 127 (as "nothing to call there")
                return self.fail(out, f'no proc "{rest[0]}"', 127)
            # v0.1.2 + call format v0.0.9 rule 6: call_stream strips the proc's trailer and gives its N; serve sends ours
            return L.call_stream(os.path.join(self.pdir, rest[0]), rest[1:], stdin, out.write)
        raise L.UsageError(f'unknown command "{sub}"; {USAGE}')

    def c_start(self, i, e, out):
        if e['kind'] != 'exec':
            return self.fail(out, f'{i} was added, not started by this kernel: there is nothing here to run')
        if e['status'] != 'stopped':
            hint = f'; "kernel wake {i}" wakes it' if e['status'] == 'sleeping' else ''
            return self.fail(out, f'{i} is {e["status"]}, not stopped{hint}')
        rc, msg = self.launch(i)
        return self.fail(out, msg) if rc else 0

    def c_wake(self, i, e, out):
        if e['status'] != 'sleeping':
            return self.fail(out, f'{i} is {e["status"]}, not sleeping')
        rc, msg = self.launch(i)
        return self.fail(out, msg) if rc else 0

    def c_sleep(self, i, e, out):
        if e['kind'] != 'exec':
            return self.fail(out, f'{i} was added, not started by this kernel: it cannot be put to sleep (and woken) here')
        if e['status'] != 'running':
            return self.fail(out, f'{i} is {e["status"]}, not running')
        with self.lock:
            e['status'] = 'sleeping'
        self.terminate(e)
        self.save()
        return 0

    def c_kill(self, i, e, out):
        """kernel v0.1.0 kill: nothing printed on success; afterwards the proc is kept, stopped (v0.1.4)."""
        if e['status'] == 'stopped':
            return self.fail(out, f'{i} is stopped already')
        if e['kind'] == 'add':
            rc, msg = self.stop_added(e)
            if rc:
                return self.fail(out, f'{i} did not stop: {msg.strip()}')
            with self.lock:
                e['status'] = 'stopped'
        else:
            with self.lock:
                e['status'] = 'stopped'
            self.terminate(e)
        self.save()
        return 0

    def c_rm(self, i, kill, out):
        """v0.1.3: rm on an exec'd proc is refused (its root lives here); rm --kill stops it and deletes its root. An added
        one: rm takes the link away; --kill asks it to ctl stop first."""
        with self.lock:
            e = self.procs.get(i)
            if not e:
                return self.fail(out, f'no proc "{i}"')
            if e['kind'] == 'exec' and not kill:
                return self.fail(out, f'{i} was started by this kernel and its root lives here ({os.path.join(self.pdir, i)}); '
                                      f'rm alone would leave it behind. Use "kernel rm --kill {i}" to stop it and delete '
                                      'its root (history and all).')
            self.procs.pop(i)
        path = os.path.join(self.pdir, i)
        rc, msg = 0, ''
        if e['kind'] == 'add':
            try:
                os.unlink(path)
            except OSError:
                pass
            if kill and e['status'] != 'stopped':
                rc, msg = self.stop_added(e)
        else:
            e['status'] = 'stopped'
            self.terminate(e)
            shutil.rmtree(path, ignore_errors=True)
        self.save()
        return self.fail(out, f'{i} did not stop: {msg.strip()}') if rc else 0
