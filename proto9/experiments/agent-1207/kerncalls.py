# kerncalls.py: the calls a kernel answers (exec [--cwd] [--name] [--env] [--log], kill, add, rm, ls [-l|-j] [-c K [-p P]], start, sleep, wake, procs, rename) -- a mixin of kernlib.Kernel (which has the registry, the serving and the running of a proc); USAGE is the kernel's usage line.
import json, os, re, shutil

import aoslib as L
from aosreq import find
import kernenv     # exec --env (kernel rule 36)
import kernrename  # rename (kernel rule 37)

NOT_RUN = 'cannot start {t}: it cannot be run (not an executable, no exec metatable)'
NAME_OK = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}')      # kernel rule 35: exec --name; ASCII only, so no "/", "." or ".."


def exec_of(target):
    """(m, why): m = L.exec_target(target, os.environ) = (file, obj) or None; why = the English tail when AOS_MTPP is bad."""
    try:
        return L.exec_target(target, os.environ), ''
    except L.MtppError:
        return None, ': ' + L.cannot_run_why(target, os.environ)

USAGE = ('usage: kernel exec [--cwd <abs>] [--name <id>] [--env NAME=VALUE]... [--log <name>] <target> | kill <id> | '
         'add <target> | rm [--kill] <id> | ls [-l|-j] [-c <count> [-p <page>]] | start <id> | sleep <id> | wake <id> | '
         'procs <id> <argv...> | rename <id> <new id>')
LS_USAGE = 'usage: kernel ls [-l|-j] [-c <count> [-p <page>]]'


def positive(flag, v):
    """kernel rule 40: -c, -p take a whole number 1 or more. -> the number (None when not given), or UsageError."""
    if v is None:
        return None
    if not v.isdigit() or int(v) < 1:
        raise L.UsageError(f'kernel ls {flag} {v}: not a whole number 1 or more; {LS_USAGE}')
    return int(v)


def ls_json(i, e):
    """kernel rule 40: one proc as one JSON line: id, kind, status ("added" for an added one), target; cwd, log, ns, env
    only when there; env as its names only, never the values (kernel rule 36)."""
    d = {'id': i, 'kind': e['kind'], 'status': 'added' if e['kind'] == 'add' else e['status'], 'target': e['target']}
    for x in ('cwd', 'log', 'ns'):
        if e.get(x):
            d[x] = e[x]
    if e.get('env'):
        d['env'] = sorted(e['env'])
    return json.dumps(d, ensure_ascii=False)


class KernelCalls:
    """The calls of kernlib.Kernel (kernel rules 1-27): cmd(argv, stdin, out) dispatches; c_<sub> does one."""

    def get(self, i):
        with self.lock:
            return self.procs.get(i)

    def hold(self, i, status=None):
        """Look the proc i up and mark it busy in one step under self.lock: a call on it (exec, start, wake, kill, sleep;
        a kernel waking it) has not answered yet, and kernel rename counts it as running (kernel rule 37). -> its entry, or
        None (no such proc; or not in that status). Every hold is followed by one release."""
        with self.lock:
            e = self.procs.get(i)
            if e is None or (status and e['status'] != status):
                return None
            e['busy'] = e.get('busy', 0) + 1
            return e

    def release(self, e):
        with self.lock:
            e['busy'] -= 1

    def cmd(self, argv, stdin, out):
        if not argv:
            raise L.UsageError(USAGE)
        sub, rest = argv[0], argv[1:]
        if sub == 'exec':
            p = L.AP('kernel exec')
            p.add_argument('--cwd')
            p.add_argument('--name')
            p.add_argument('--env', action='append')
            p.add_argument('--log')
            p.add_argument('target')
            a = p.parse_args(rest)
            if a.log is not None:      # kernel rule 38: one file name in its root's top level, kept with the proc
                why = L.log_name_why(a.log)
                if why:
                    return self.fail(out, f'kernel exec {why}; nothing was started', 2)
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
            if a.name is not None and not NAME_OK.fullmatch(a.name):
                return self.fail(out, f'kernel exec --name: {json.dumps(a.name)} is not a name this kernel takes (kernel '
                                      'rule 35): ASCII letters, digits, "_", "-" and "." only, not starting with "-" or ".", '
                                      '1 to 64 of them; nothing was started')
            env, why = kernenv.parse(a.env)
            if env is None:
                return self.fail(out, why)
            target = os.path.normpath(a.target)
            m, why = exec_of(target)
            if not m:
                return self.fail(out, NOT_RUN.format(t=target) + why)
            with self.lock:
                pid_, taken = self.pick_id(a.name, target)
                if not taken:
                    os.makedirs(os.path.join(self.pdir, pid_))
                    # busy: no kernel rename until this call has answered (kernel rule 37)
                    e = self.procs[pid_] = {'kind': 'exec', 'target': target, 'cwd': cwd, 'status': 'stopped',
                                            'popen': None, 'done': None, 'busy': 1, **({'env': env} if env else {}),
                                            **({'log': a.log} if a.log is not None else {})}
            if taken:
                return self.fail(out, taken)
            try:
                rc, msg = self.launch(pid_)
            except BaseException:
                self.release(e)
                raise
            if rc:      # kernel rule 27: it does not count as started -- no id, not in ls (its root goes too)
                with self.lock:
                    self.procs.pop(pid_, None)
                shutil.rmtree(os.path.join(self.pdir, pid_), ignore_errors=True)
                self.save()
                return self.fail(out, msg)
            self.release(e)
            out.write(pid_ + '\n')
            return 0
        if sub in ('start', 'wake', 'sleep', 'kill'):
            if len(rest) != 1:
                raise L.UsageError(f'usage: kernel {sub} <id>')
            i = rest[0]
            e = self.hold(i)      # looked up and marked busy at once: a kernel rename cannot rename it in between
            if not e:
                return self.fail(out, f'no proc "{i}"')
            try:
                return getattr(self, 'c_' + sub)(i, e, out)
            finally:
                self.release(e)
        if sub == 'add':
            if len(rest) != 1:
                raise L.UsageError('usage: kernel add <target>')
            bad = L.path_check('kernel add', rest[0], 'this kernel only takes (absolute) unix paths')
            if bad:
                return self.fail(out, bad[1], bad[0])
            target = os.path.normpath(rest[0])
            if not find(target):
                return self.fail(out, f'cannot add {target}: it takes no requests (no .sock, no .in/.out)')
            with self.lock:
                pid_ = self.new_id(os.path.basename(target.rstrip('/')))
                self.procs[pid_] = {'kind': 'add', 'target': target, 'cwd': None, 'status': 'running', 'popen': None,
                                    'done': None}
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
            p.add_argument('-j', '--json', action='store_true')
            p.add_argument('-c')
            p.add_argument('-p')
            a = p.parse_args(rest)
            if a.long and a.json:
                raise L.UsageError(f'kernel ls: -l and -j do not go together; {LS_USAGE}')
            n, pg = positive('-c', a.c), positive('-p', a.p)
            if pg is not None and n is None:
                raise L.UsageError(f'kernel ls -p {a.p}: -p needs -c (how many a page); {LS_USAGE}')
            with self.lock:
                ids = sorted(self.procs)
                if n is not None:      # kernel rule 40: page pg (from 1) of n each; past the last page: nothing, exit 0
                    ids = ids[((pg or 1) - 1) * n:(pg or 1) * n]
                for i in ids:
                    e = self.procs[i]
                    if a.json:
                        out.write(ls_json(i, e) + '\n')
                        continue
                    st = 'added' if e['kind'] == 'add' else e['status']     # kernel rule 21: not read, not called
                    ns = '\tns' if e.get('ns') else ''      # a 4th column "ns": shut in by a namespace (kernns.py)
                    out.write(f'{i}\t{st}\t{e["target"]}{ns}\n' if a.long else i + '\n')
            return 0
        if sub == 'procs':
            if not rest:
                raise L.UsageError('usage: kernel procs <id> <argv...>')
            if not self.get(rest[0]):      # v0.1.2: no such proc -> 127 (as "nothing to call there")
                return self.fail(out, f'no proc "{rest[0]}"', 127)
            # kernel rule 13 + request rule 6: o stays o, e stays e; req_stream takes the proc's closing frame and gives
            # its N; serve sends ours
            rc = L.req_stream(os.path.join(self.pdir, rest[0]), rest[1:], stdin, out.write, out.err.write)
            e = self.get(rest[0]) or {}
            if rc == 127 and e.get('kind') == 'exec' and e.get('status') in ('stopped', 'sleeping'):
                out.write(f'({rest[0]} is {e["status"]}: nothing of it answers now; "kernel start {rest[0]}" runs it '
                          'again)\n')
            return rc
        if sub == 'rename':
            return kernrename.rename(self, rest, out)
        raise L.UsageError(f'unknown command "{sub}" (nothing done); {USAGE}')     # kernel rule 10

    def pick_id(self, name, target):
        """(id, why) for exec, under self.lock: no --name -> new_id(the basename), as before; --name N (kernel rule 35)
        -> N, or why (English) when a proc N is there already or K/kernel/procs/N is: a name given is never numbered."""
        if name is None:
            return self.new_id(os.path.basename(target.rstrip('/'))), ''
        if name in self.procs:
            e = self.procs[name]
            st = 'added' if e['kind'] == 'add' else e['status']
            return name, (f'kernel exec --name: there is a proc "{name}" already ({st}); nothing '
                          'was started. A name given is used as it is, never numbered: pick another, or rm that one first')
        if os.path.lexists(os.path.join(self.pdir, name)):
            return name, (f'kernel exec --name: {os.path.join(self.pdir, name)} is there already (not a proc of this '
                          'kernel); nothing was started')
        return name, ''

    def c_start(self, i, e, out):
        if e['kind'] != 'exec':
            return self.fail(out, f'{i} was added, not started by this kernel: there is nothing here to run')
        if e['status'] not in ('stopped', 'sleeping'):     # kernel rule 22: stopped or sleeping, both
            return self.fail(out, f'{i} is {e["status"]}, not stopped or sleeping')
        rc, msg = self.launch(i)
        return self.fail(out, msg + f' It is kept, {e["status"]}: "kernel start {i}" runs it again, "kernel rm --kill {i}" '
                                    'deletes it.') if rc else 0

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
            e['ending'] = 'sleeping'
        self.terminate(e)
        with self.lock:
            e['status'] = 'sleeping'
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
                e['ending'] = 'stopped'
            self.terminate(e)      # kernel rules 3, 30: it ended and what it left is taken away before we answer
            with self.lock:
                e['status'] = 'stopped'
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
            e['ending'] = 'stopped'
            self.terminate(e)
            shutil.rmtree(path, ignore_errors=True)
        self.save()
        return self.fail(out, f'{i} did not stop: {msg.strip()}') if rc else 0
