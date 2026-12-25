# kerncalls.py: the calls a kernel answers, a mixin of kernlib.Kernel (which has the registry, the serving, the running).
# aos-spec/proc/kernel: exec (kernexec.py), set (kernset.py), kill, add, rm (--mv: kernmv.py), ls [-l|-j] [-c K [-p P]], start,
# sleep, wake, procs, rename (kernrename.py), and help ("help" in aos-spec/base/call: HELP is the one list of words, for help and for a word
# it does not know). USAGE is the kernel's usage line.
import json, os

import aos_lib as L
from aos_req import find
import kernend
import kernexec
import kernfd
from kernfacts import is_kernel
import kernmv
import kernold
import kernreg
import kernrename
import kernset

KILL_WAIT = 5          # "kill lets it stop itself first" in aos-spec/proc/kernel: seconds after SIGTERM before SIGKILL, unless --grace-wait says
KERNEL_WAIT = 20       # the same in aos-spec/proc/kernel/impl for a proc that is a kernel too (PROC/kernel/ is there): it first puts its own to sleep
USAGE = ('usage: kernel exec [--stopped [--like <id>] [--staging]] [--cwd <abs>] [--name <id>] [--env NAME=VALUE]... [--log <name>] [--ns <list file>]... '
         '[--boot-behavior wake|stay|always] [--end-behavior stay|on-failure|always] [--grace-wait <seconds>] '
         '[<target> | -- <target> <argument>...] | set <id> [the same flags but --name, --stopped] [-- <target> [<argument>...]] | '
         'kill [--if-since <since>] <id> | '
         'add <target> | rm [--kill | --mv <folder>] <id> | ls [-l|-j] [-c <count> [-p <page>]] | start [--if-since <since>] <id> | sleep <id> | wake <id> | '
         'procs <id> <argv...> | rename <id> <new id>')
LS_USAGE = 'usage: kernel ls [-l|-j] [-c <count> [-p <page>]]'
HELP = [('exec [--stopped [--like <id>] [--staging]] [--cwd <abs>] [--name <id>] [--env NAME=VALUE]... [--log <name>] [--ns <list file>]... [--boot-behavior wake|stay|always] '
         '[--end-behavior stay|on-failure|always] [--grace-wait <seconds>] [<target> | -- <target> <argument>...]',
         'start a target as a new proc and print its proc id', [
             ('--stopped', 'register the instance without running it'),
             ('--like <id>', 'with --stopped, copy an exec proc\'s setup instead of giving a target'),
             ('--staging', 'with --stopped, prevent start and wake until rename publishes the instance'),
             ('--cwd <abs>', 'the folder it works in'), ('--name <id>', 'its proc id (else one is made from the target)'),
             ('--env NAME=VALUE', 'one more environment variable; can be given again'),
             ('--log <name>', 'one file name in its instance: its stdout and stderr go there'),
             ('--ns <list file>', 'what it may see and use (aos-spec/proc/ns); can be given again'),
             ('--boot-behavior wake|stay|always', 'when this kernel starts again: wake it if it was sleeping (the default); leave it; '
                                                  'start it even if it was stopped'),
             ('--end-behavior stay|on-failure|always', 'when it ends by itself: leave it (the default); start it again after an exit other than 0 '
                                                       'or a signal; after any end (limits: kernel/conf.json)'),
             ('--grace-wait <seconds>', f'how long it gets to stop by itself before it is killed (default {KILL_WAIT}, a kernel {KERNEL_WAIT})'),
             ('<target>', 'an absolute path: a program, or a folder with an exec metatable (an agent source)'),
             ('-- <target> <argument>...', 'the same, with the arguments it is started with')]),
        ("set <id> [--env NAME=VALUE|'']... [--log <name>|''] [--ns <list file>|'']... [--cwd <abs>|''] [--boot-behavior wake|stay|always] "
         "[--end-behavior stay|on-failure|always] [--grace-wait <seconds>|''] [-- <target> [<argument>...]]",
         'change what a stopped or sleeping proc keeps (env, log, lists, cwd, target and arguments), from its next start; what is not given stays', [
             ('--env NAME=VALUE', 'set this name, the others stay; \'\' first takes all away'),
             ('--ns <list file>', 'the whole new list of files; \'\' takes all away'),
             ("--log '', --cwd '', --grace-wait ''", 'take it away: no log, its instance, the default'),
             ('--end-behavior stay|on-failure|always', 'counts from its next end; given alone, on a running proc too'),
             ('-- <target> [<argument>...]', 'the target and all its arguments, both replaced')]),
        ('kill [--if-since <since>] <id>', 'stop a proc; it is kept, stopped (an added one is asked to ctl stop)'),
        ('add <target>', 'take in a running thing that accepts requests as a proc'),
        ('rm [--kill | --mv <folder>] <id>', 'take a proc out of the list (--kill: stop it and delete its instance)', [
            ('--mv <folder>', 'of a stopped or sleeping one: move its instance there (an absolute path not there yet)')]),
        ('ls [-l|-j] [-c <count> [-p <page>]]', 'list the procs, one per line (-l: id, state, target; -j: one JSON object each)'),
        ('start [--if-since <since>] <id>', 'start a stopped or sleeping proc again on its instance'),
        ('sleep <id>', 'stop a proc and record it sleeping, to be woken when the kernel starts again'),
        ('wake <id>', 'start a sleeping proc again'),
        ('procs <id> <argv...>', 'send the words after <proc id> to that proc as a request'),
        ('rename <id> <new id>', 'give a stopped or sleeping proc a new proc id'),
        L.HELP_ROW]


def positive(flag, v):
    """-c, -p ("ls paging and -j" in aos-spec/proc/kernel/ls) take a whole number 1 or more. -> the number (None when not given), or UsageError."""
    if v is None:
        return None
    # int() refuses "²" (isdigit() takes it) and thousands of digits
    if not (v.isascii() and v.isdigit() and len(v) <= 18) or int(v) < 1:
        raise L.UsageError(f'kernel ls {flag} {v[:40]}: not a whole number 1 or more; {LS_USAGE}')
    return int(v)


def ls_json(i, e, lim):
    """One proc as one JSON line: id, kind, status ("added" for an added one), target; cwd, log, ns, env and the other settings only
    when there; ns: the list files its last start used, the shared one first ("ns in ls -j"); nsopt: its own --ns files, what the next
    start uses; env: names only, never the values; lim: the limits of --end-behavior (kernend.limits)."""
    d = {'id': i, 'kind': e['kind'], 'status': 'added' if e['kind'] == 'add' else e['status'], 'target': e['target']}
    for x in ('cwd', 'log', 'ns'):
        if e.get(x):
            d[x] = e[x] if x != 'ns' or isinstance(e[x], list) else [e[x]]
    if e.get('env'):
        d['env'] = sorted(e['env'])
    if e['kind'] == 'exec':
        for x in ('args', 'nsopt', 'boot_behavior', 'grace_wait'):
            if e.get(x) not in (None, [], 'wake'):
                d[x] = e[x]
        d.update(kernend.facts(e, lim))
        if e.get('staging'):
            d['staging'] = True
        if e.get('since') is not None:
            d['since'] = e['since']
        if e['status'] == 'running':
            if e.get('popen') is not None:
                d['pid'] = e['popen'].pid
        else:
            for x in ('exit', 'ran', 'by', 'clean'):
                if e.get(x) is not None:
                    d[x] = e[x]
            if e['status'] == 'sleeping' and e.get('unwoken'):
                d['unwoken'] = e['unwoken']
    return json.dumps(d, ensure_ascii=False)


class KernelCalls:
    """The calls of kernlib.Kernel (aos-spec/proc/kernel): cmd(argv, stdin, out) dispatches; c_<sub> does one."""

    def get(self, i):
        with self.lock:
            return self.procs.get(i)

    def hold(self, i, status=None):
        """Look the proc i up and mark it busy in one step under self.lock: a call on it (exec, start, wake, kill, sleep;
        a kernel waking it) has not answered yet, and kernel rename counts it as running ("rename" in aos-spec/proc/kernel/rename). -> its entry, or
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
            raise L.unknown_word('', HELP, 'kernel')
        sub, rest = argv[0], argv[1:]
        rc = L.help_at(argv, HELP, out, 'kernel')      # "help" in aos-spec/base/call
        if rc is not None:
            return rc
        if sub == 'exec':
            return kernexec.c_exec(self, rest, out)
        if sub == 'set':
            return kernset.c_set(self, rest, out)
        if sub in ('start', 'wake', 'sleep', 'kill'):
            conditional = sub in ('start', 'kill')
            expected = None
            if conditional and rest[:1] == ['--if-since'] and len(rest) == 3:
                expected, i = rest[1:]
            elif len(rest) == 1 and not (conditional and rest[0] == '--if-since'):
                i = rest[0]
            else:
                flag = ' [--if-since <since>]' if conditional else ''
                raise L.UsageError(f'usage: kernel {sub}{flag} <id>')
            e = self.hold(i)      # looked up and marked busy at once: a kernel rename cannot rename it in between
            if not e:
                return self.fail(out, f'no proc "{i}"')
            try:
                if conditional:
                    return getattr(self, 'c_' + sub)(i, e, out, expected=expected)
                return getattr(self, 'c_' + sub)(i, e, out)
            finally:
                self.release(e)
        if sub == 'add':
            if len(rest) != 1:
                raise L.UsageError('usage: kernel add <target>')
            bad = L.path_check('kernel add', kernexec.shown(rest[0]), 'this kernel only takes (absolute) unix paths')
            if bad:
                return self.fail(out, bad[1], bad[0])
            target = os.path.normpath(rest[0])
            if not find(target):
                return self.fail(out, f'cannot add {kernexec.shown(target)}: it takes no requests (no .sock, no .in/.out)')
            with self.lock:
                pid_ = self.new_id(os.path.basename(target.rstrip('/')))
                try:      # the link first: a proc is never listed without one
                    os.symlink(target, os.path.join(self.pdir, pid_))
                except OSError as x:
                    return self.fail(out, f'cannot add {kernexec.shown(target)}: its link could not be made ({x.strerror or x})')
                self.procs[pid_] = {'kind': 'add', 'target': target, 'cwd': None, 'status': 'running', 'popen': None,
                                    'done': None}
                try:
                    self.save()
                except OSError as x:      # kept only if it is written down: nothing of it stays
                    self.procs.pop(pid_)
                    os.unlink(os.path.join(self.pdir, pid_))
                    return self.fail(out, f'cannot add {kernexec.shown(target)}: cannot write the registry ({x}); nothing was added')
            out.write(pid_ + '\n')
            return 0
        if sub == 'rm':
            p = L.AP('kernel rm')
            p.add_argument('--kill', action='store_true')
            p.add_argument('--mv', metavar='<folder>')
            p.add_argument('id')
            a = p.parse_args(rest)
            if a.mv is not None:
                if a.kill:
                    p.error('--kill deletes the instance, --mv keeps it: not both')
                return kernmv.c_mv(self, a.id, a.mv, out)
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
            lim = kernend.limits(os.path.join(self.dir, kernreg.CONF))
            rows = []      # written unlocked: a reader may stall
            with self.lock:
                ids = sorted(self.procs)
                if n is not None:      # "ls paging and -j" in aos-spec/proc/kernel/ls; past the last: nothing
                    ids = ids[((pg or 1) - 1) * n:(pg or 1) * n]
                for i in ids:
                    e = self.procs[i]
                    if a.json:
                        rows.append(ls_json(i, e, lim) + '\n')
                        continue
                    st = 'added' if e['kind'] == 'add' else e['status']     # "Added procs in ls -l" in aos-spec/proc/kernel
                    more = kernend.column(e, lim) if a.long and e['kind'] == 'exec' else ''
                    rows.append(f'{i}\t{st}\t{kernexec.shown(e["target"])}' + (f'\t{more}' if more else '') + '\n' if a.long else i + '\n')
            out.write(''.join(rows))
            return 0
        if sub == 'procs':
            if not rest:
                raise L.UsageError('usage: kernel procs <id> <argv...>')
            if not self.get(rest[0]):      # no such proc -> 127 (as "nothing to call there")
                return self.fail(out, f'no proc "{rest[0]}"', 127)
            # "procs" in aos-spec/proc/kernel, "Forwarding replies" in aos-spec/base/req: o stays o, e stays e; req_stream takes the proc's closing frame and gives
            # its N; serve sends ours
            rc = L.req_stream(os.path.join(self.pdir, rest[0]), rest[1:], stdin, out.write, out.err.write)
            e = self.get(rest[0]) or {}
            if rc == 127 and e.get('kind') == 'exec' and e.get('status') in ('stopped', 'sleeping'):
                out.write(f'({rest[0]} is {e["status"]}: nothing of it answers now; "kernel start {rest[0]}" runs it '
                          'again)\n')
            return rc
        if sub == 'rename':
            return kernrename.rename(self, rest, out)
        raise L.unknown_word(sub, HELP, 'kernel')

    def c_start(self, i, e, out, expected=None):
        if e['kind'] != 'exec':
            return self.fail(out, f'{i} was added, not started by this kernel: there is nothing here to run')
        if e.get('staging'):
            return self.fail(out, f'{i} is being written (staging): kernel rename publishes it')
        if e['status'] not in ('stopped', 'sleeping'):     # "start" in aos-spec/proc/kernel: stopped or sleeping, both
            return self.fail(out, f'{i} is {e["status"]}, not stopped or sleeping')
        rc, msg = self.launch(i, ('stopped', 'sleeping'), expected=expected)
        return self.fail(out, msg + f' It is kept, {e["status"]}: "kernel start {i}" runs it again, "kernel rm --kill {i}" '
                                    'deletes it.') if rc else 0

    def c_wake(self, i, e, out):
        if e.get('staging'):
            return self.fail(out, f'{i} is being written (staging): kernel rename publishes it')
        if e['status'] != 'sleeping':
            return self.fail(out, f'{i} is {e["status"]}, not sleeping')
        rc, msg = self.launch(i, ('sleeping',))
        return self.fail(out, msg) if rc else 0

    def c_sleep(self, i, e, out):
        if e['kind'] != 'exec':
            return self.fail(out, f'{i} was added, not started by this kernel: it cannot be put to sleep (and woken) here')
        with self.lock:
            waits = kernend.pending(e)      # it ended by itself and is to be started again: it stays asleep instead
            status = e['status']
            # tested and marked under one lock: a kill that is going on stays a kill
            killed = status == 'running' and e.get('ending') == 'stopped'
            if waits:
                e['by'] = 'sleep'
                e.pop('late', None)
                e.pop('unwoken', None)
                kernreg.stamp(e)      # both that wait to start it see by this that it is no longer theirs
            elif status == 'running' and not killed:
                e['ending'] = 'sleeping'
                e['why'] = 'sleep'
                p = e.get('popen')
        if waits:
            kernreg.save_or_say(self, f'{i} put to sleep')
            return 0
        if status != 'running':
            return self.fail(out, f'{i} is {status}, not running')
        if killed:
            self.wait_ended(e)
            return self.fail(out, f'{i} was not put to sleep: a kill that was already going on stopped it')
        self.terminate(e)
        with self.lock:
            if e.get('popen') is p:      # a newer start owns the entry otherwise
                self.mark_ended(e, p, 'sleeping')
        kernreg.save_or_say(self, f'{i} put to sleep')
        return 0

    def _old_process(self, i, e):
        # kernlib imports this mixin, so importing its PROC_ENV here would create a cycle.
        return kernold.still_there(os.path.join(self.pdir, i), e.get('pid'), 'AOS_PROC_SELF', e.get('pid_start'))

    def c_kill(self, i, e, out, expected=None):
        """kill ("kill" in aos-spec/proc/kernel): nothing printed on success; afterwards the proc is kept, stopped ("Kept after stopping"). An added one is
        asked to ctl stop; its state is not recorded (someone else starts it, the kernel would not hear of it)."""
        if e['kind'] == 'add' and expected is None:
            rc, msg = self.stop_added(e)
            return self.fail(out, f'{i} did not stop: {msg.strip()}') if rc else 0
        why = None
        with self.lock:
            if expected is not None and e.get('since') != expected:
                why = f'{i}: since differs (expected {expected}, found {e.get("since")}); nothing changed.'
            elif expected is not None and e['kind'] != 'exec':
                why = f'{i} was added, not started by this kernel: --if-since requires an exec proc'
            elif e['status'] == 'stopped':
                why = f'{i} is stopped already'
            elif expected is not None and e['status'] != 'running':
                why = f'{i} is {e["status"]}, not running'
            elif e['status'] == 'sleeping':      # no run to end: it is kept, stopped; the facts of its last run stay
                old = self._old_process(i, e)
                if old:
                    why = (f'{i} is {e["status"]} here, but its process from before this kernel started is still alive ({old}): '
                           'not killed, nothing changed; this kernel cannot stop a process it did not start')
                else:
                    before = dict(e)
                    if kernend.pending(e):      # what keeps it down is this kill, no longer its own end
                        e['by'] = 'kill'
                    e['status'] = 'stopped'
                    kernreg.stamp(e)
                    why = ''
                    try:      # nothing ends here: the record is all this kill does
                        self.save()
                    except OSError as x:
                        e.clear()
                        e.update(before)
                        why = f'cannot write the registry ({x}): {i} is still sleeping, nothing changed'
            else:
                e['ending'] = 'stopped'
                e['why'] = 'kill'
                p = e.get('popen')
        if why == '':
            return 0
        if why is not None:
            return self.fail(out, why)
        self.terminate(e)      # "kill lets it stop itself first", "Cleanup when a proc ends" in aos-spec/proc/kernel: it ended and what it left is taken away before we answer
        with self.lock:
            if e.get('popen') is p:      # a newer start owns the entry otherwise
                self.mark_ended(e, p, 'stopped')
        kernreg.save_or_say(self, f'{i} killed')
        return 0

    def c_rm(self, i, kill, out):
        """rm on an exec'd proc is refused ("rm does not delete exec-started procs" in aos-spec/proc/kernel) (its root lives here); rm --kill stops it and deletes its root. An added
        one: rm takes it off the list and its link away; --kill then asks it to ctl stop."""
        path = os.path.join(self.pdir, i)
        with self.lock:
            e = self.procs.get(i)
            if not e:
                return self.fail(out, f'no proc "{i}"')
            if e['kind'] == 'exec' and not kill:
                return self.fail(out, f'{i} was started by this kernel and its root lives here ({os.path.join(self.pdir, i)}); '
                                      f'rm alone would leave it behind. Use "kernel rm --kill {i}" to stop it and delete '
                                      f'its root (history and all), or "kernel rm --mv <folder> {i}" once it is stopped to move it there.')
            if e['kind'] == 'add':
                self.procs.pop(i)
                try:
                    self.save()
                except OSError as x:      # it would be back at the next start
                    self.procs[i] = e
                    return self.fail(out, f'cannot write the registry ({x}): {i} is still on the list, nothing changed')
                try:
                    os.unlink(path)
                except OSError:
                    pass
            else:
                p = e.get('popen')
                if p is None or e['status'] != 'running':
                    old = self._old_process(i, e)
                    return self._rm_instance(i, path, out, old=old)
                e['ending'] = 'stopped'
                e['why'] = 'kill'
                e['busy'] = e.get('busy', 0) + 1  # keep rename from moving the root while terminate waits
        if e['kind'] == 'exec':
            try:
                self.terminate(e)
                with self.lock:
                    if self.procs.get(i) is not e or e.get('popen') is not p:
                        return self.fail(out, f'{i} changed while stopping; its instance was not deleted by this call')
                    self.mark_ended(e, p, 'stopped')
                    return self._rm_instance(i, path, out, stopped=True)
            finally:
                self.release(e)
        rc, msg = self.stop_added(e) if kill else (0, '')
        return self.fail(out, f'{i} did not stop: {msg.strip()}') if rc else 0

    def _rm_instance(self, i, path, out, old=None, stopped=False):
        # Under self.lock, keep the entry until the instance has actually gone.
        found = kernold.procs_under(path, (os.getpid(),))
        if old or found:
            if stopped:
                kernreg.save_or_say(self, f'{i} stopped')
            what = old or kernold.left_text(found)
            change = 'stopped, but nothing deleted' if stopped else 'nothing changed'
            # start and kill end only what a kernel below takes back; a detached child of the proc itself would get one more each time
            if not old and is_kernel(path) and not kernold.procs_under(path, (os.getpid(),), first=True, lower=False):
                how = (f'To end them: "kernel start {i}", then "kernel kill {i}" (a kernel there takes back its own), '
                       f'then "kernel rm --kill {i}" again')
            else:
                pids = {pid for pid, _ in found}
                if old and old.startswith('pid '):      # still_there names it; a .sock that may be listened on has none
                    pids.add(int(old.split()[1]))
                kill = f' (kill {" ".join(map(str, sorted(pids)))})' if pids else ''
                how = f'To delete it: end these processes yourself{kill}, then "kernel rm --kill {i}" again'
            return self.fail(out, f'{i} was not deleted: still alive under its root {path}: {what}; {change}. {how}')
        try:
            kernfd.remove(self.pdir, i)      # also what the proc made read only
        except (OSError, kernfd.LinkError) as exc:
            if not isinstance(exc, FileNotFoundError) or os.path.lexists(path):
                if stopped:
                    kernreg.save_or_say(self, f'{i} stopped')
                return self.fail(out, f'{i} was not deleted: cannot remove {path}: {exc}')
        self.procs.pop(i)
        kernreg.save_or_say(self, f'{i} deleted')
        return 0
