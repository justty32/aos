# kernexec.py: the kernel's `exec` call -- its flags checked where they come in, then the start; the flags `set` has too are checked here for both.
# aos-spec/proc/kernel main ("exec") and the branch exec.md; --log: log.md; --ns: the branch kernel.md of aos-spec/proc/ns.
# A refused call starts nothing and leaves nothing (no proc id, nothing in ls, no instance).
import json, os, re

import aos_lib as L
import aos_plain
import kernenv
import kernfd
import kernns
import kernreg

NAME_RE = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}')      # "exec --name": no "/", never "." or ".."
WIN_RESERVED = re.compile(r'(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?', re.I)      # device names, any case, any extension
NOT_RUN = 'cannot start {t}: it cannot be run (not an executable, no exec metatable)'
GRACE_WAIT_MAX = 86400      # seconds --grace-wait takes at most: a day
SETTINGS = ('env', 'nsopt', 'log', 'args', 'boot_behavior', 'end_behavior', 'grace_wait')      # what a proc keeps besides its target and cwd; only there when given


def shown(path):
    """A path for a line a person reads: a control character, newline and TAB too, as "?" (as aos-link does). "ls -j" keeps it."""
    return aos_plain.plain(path).replace('\n', '?').replace('\t', '?')


def exec_of(target):
    """(m, why): m = L.exec_target(target, os.environ) = (file, obj) or None; why = the English tail when AOS_MTPP is bad."""
    try:
        return L.exec_target(target, os.environ), ''
    except L.MtppError:
        return None, ': ' + shown(L.cannot_run_why(target, os.environ))


def name_why(name):
    """'' when name can be a proc id ("exec --name" in the details of exec.md), else why. The names Windows cannot hold
    as a folder are refused only on Windows: on unix they are ordinary names."""
    if not NAME_RE.fullmatch(name):
        return ('ASCII letters, digits, "_", "-" and "." only, not starting with "-" or ".", 1 to 64 of them')
    if name == 'help':      # "A user-chosen name used as a level cannot be help" in aos-spec/base/call-help: `kernel procs <id> ...` uses it as a level
        return 'help is the word every level answers, so it cannot be a proc id'
    if os.name == 'nt' and (name.endswith('.') or WIN_RESERVED.fullmatch(name)):
        return 'this file system cannot hold it as a folder name (a reserved device name, or ending in ".")'
    return ''


def made_id(base, taken):
    """A proc id made up from base (the target's name), under the rules of --name; taken(n): is n in use."""
    base = ''.join(c if c.isascii() and (c.isalnum() or c in '_-.') else '_' for c in base) or 'proc'
    if base[0] in '-.':
        base = '_' + base[1:]
    i, tail = 1, ''
    while True:
        n = base[:64 - len(tail)] + tail
        if not name_why(n) and not taken(n):
            return n
        if i > 1 and name_why(n):      # a device name with an extension (Windows) stays refused with every number
            base = '_' + base
        i += 1
        tail = f'-{i}'


def split(p, rest):
    """rest cut at the first "--": (the words before it, the target and its arguments after it, None without "--")."""
    if '--' not in rest:
        return rest, None
    i = rest.index('--')
    if not rest[i + 1:]:
        p.error('no target after "--"')
    return rest[:i], rest[i + 1:]


def setting_flags(p):
    """The flags exec and set share, added to the parser p."""
    for f in ('--cwd', '--log', '--boot-behavior', '--end-behavior', '--grace-wait'):
        p.add_argument(f)
    p.add_argument('--env', action='append')
    p.add_argument('--ns', action='append')


def settings(a, words, what, none):
    """The flags of setting_flags in a, and words (the target and its arguments, or None), checked. -> (a dict of the ones
    given: target, args, cwd, env, log, nsopt, boot_behavior, end_behavior, grace_wait; '') or (None, (exit code, why)). what, none: the call, and
    what a refusal did, for the text."""
    d = {}
    if a.log is not None:      # one file name in its instance's top level, kept with the proc
        why = L.log_name_why(a.log)
        if why:
            return None, (2, f'{what} {why}; {none}')
        d['log'] = a.log
    if words is not None:
        bad = L.path_check(what, shown(words[0]), 'this kernel only takes (absolute) unix paths')
        if bad:
            return None, bad
        d['target'], d['args'] = os.path.normpath(words[0]), list(words[1:])
    if a.cwd is not None:
        bad = L.path_check(f'{what} --cwd', shown(a.cwd), 'a cwd is a unix folder')
        if bad:
            return None, bad
        d['cwd'] = os.path.normpath(a.cwd)
        if not os.path.isdir(d['cwd']):
            return None, (1, f'{what} --cwd: {shown(d["cwd"])} is not a folder')
    if a.boot_behavior is not None:
        if a.boot_behavior not in kernreg.BOOTS:
            return None, (2, f'{what} --boot-behavior {a.boot_behavior}: it takes {", ".join(kernreg.BOOTS)}; {none}')
        d['boot_behavior'] = a.boot_behavior
    if a.end_behavior is not None:
        if a.end_behavior not in kernreg.ENDS:
            return None, (2, f'{what} --end-behavior {a.end_behavior}: it takes {", ".join(kernreg.ENDS)}; {none}')
        d['end_behavior'] = a.end_behavior
    if a.grace_wait is not None:
        if not (a.grace_wait.isascii() and a.grace_wait.isdigit() and len(a.grace_wait) <= 9 and int(a.grace_wait) <= GRACE_WAIT_MAX):
            return None, (2, f'{what} --grace-wait {a.grace_wait}: it takes whole seconds, 0 to {GRACE_WAIT_MAX}; {none}')
        d['grace_wait'] = int(a.grace_wait)
    if a.env is not None:
        d['env'], why = kernenv.parse(a.env, what, none)
        if d['env'] is None:
            return None, (1, why)
    if a.ns is not None:
        for f in a.ns:
            why = kernns.ns_file_why(f, what, none)
            if why:
                return None, (1, why)
        d['nsopt'] = list(dict.fromkeys(os.path.normpath(f) for f in a.ns))      # "Count the same file only once"
    return d, ''


def parse(rest):
    """exec's words -> (a dict of what the proc keeps, '') or (None, (exit code, why)). UsageError for a flag that is not
    one of exec's."""
    p = L.AP('kernel exec', allow_abbrev=False)
    setting_flags(p)
    p.add_argument('--name')
    p.add_argument('--stopped', action='store_true')
    p.add_argument('--like')
    p.add_argument('--staging', action='store_true')
    p.add_argument('target', nargs='?')
    head, words = split(p, rest)
    a = p.parse_args(head)
    if words is not None and a.target is not None:
        p.error('the target goes after "--", before its arguments')
    if words is None and a.target is not None:
        words = [a.target]
    if not a.stopped and (a.like is not None or a.staging):
        p.error('--like and --staging require --stopped')
    if a.like is not None and words is not None:
        p.error('--like does not take a target')
    if a.like is None and words is None:
        p.error('the following arguments are required: target')
    given, bad = settings(a, words, 'kernel exec', 'nothing was started')
    if given is None:
        return None, bad
    if a.name is not None and name_why(a.name):
        return None, (1, f'kernel exec --name: {json.dumps(a.name)} is not a name this kernel takes: {name_why(a.name)}; '
                         'nothing was started')
    d = {'target': None, 'name': a.name, 'stopped': a.stopped, 'like': a.like, 'staging': a.staging}
    if a.like is None:
        d['cwd'] = None
        if not given['args']:      # none: as if not given
            given.pop('args')
    d.update(given)
    return d, ''


def pick_id(k, name, target):
    """(proc id, why) under k.lock: no --name -> a new one from the target's name; --name N -> N, or why (English) when
    a proc N or k.pdir/N is there already: a name given is never numbered."""
    if name is None:
        return k.new_id(os.path.basename(target.rstrip('/'))), ''
    if name in k.procs:
        e = k.procs[name]
        st = 'added' if e['kind'] == 'add' else e['status']
        return name, (f'kernel exec --name: there is a proc "{name}" already ({st}); nothing was started. A name given '
                      'is used as it is, never numbered: pick another, or rm that one first')
    if os.path.lexists(os.path.join(k.pdir, name)):
        return name, f'kernel exec --name: {os.path.join(k.pdir, name)} is there already (not a proc of this kernel); nothing was started'
    return name, ''


def drop(k, pid_):
    """The instance of an exec that did not stand goes; what stays of it is said in the log."""
    try:
        kernfd.remove(k.pdir, pid_)
    except FileNotFoundError:
        pass
    except (OSError, kernfd.LinkError) as x:
        k.log(f'{pid_} not started, but its instance {os.path.join(k.pdir, pid_)} could not be removed ({x})')


def c_exec(k, rest, out):
    """`exec` on kernel k: the proc id on stdout and 0, or not 0 and why ("target exits right after start": it does not
    count as started, its instance goes)."""
    d, bad = parse(rest)
    if d is None:
        return k.fail(out, bad[1], bad[0])
    warn = kernenv.tilde_warning(d.get('env'))
    target = d.pop('target')
    stopped, like, staging = d.pop('stopped'), d.pop('like'), d.pop('staging')
    if like is None:
        m, why = exec_of(target)
        if not m:
            return k.fail(out, NOT_RUN.format(t=shown(target)) + why)
    with k.lock:
        if like is not None:
            parent = k.procs.get(like)
            if parent is None or parent['kind'] != 'exec':
                return k.fail(out, f'kernel exec --like: {json.dumps(like)} is not an exec proc; nothing was created')
            target = parent['target']
            d.setdefault('cwd', parent['cwd'])
            for key in SETTINGS:
                if key not in d and parent.get(key) is not None:
                    value = parent[key]
                    d[key] = value.copy() if isinstance(value, (dict, list)) else value
            if d['cwd'] is not None:
                root = os.path.realpath(os.path.join(k.pdir, like))
                cwd = os.path.realpath(d['cwd'])
                if os.path.commonpath((root, cwd)) == root:
                    return k.fail(out, f'kernel exec --like: cwd {shown(d["cwd"])} is inside {root}; nothing was created')
        pid_, taken = pick_id(k, d.pop('name'), target)
        if not taken:
            try:
                os.makedirs(os.path.join(k.pdir, pid_))
            except OSError as x:
                return k.fail(out, f'kernel exec: cannot make the instance {os.path.join(k.pdir, pid_)} ({x.strerror or x}); nothing was started')
            # busy: no kernel rename until this call has answered
            e = k.procs[pid_] = {'kind': 'exec', 'target': target, 'status': 'stopped', 'popen': None, 'done': None,
                                 'busy': 1, **d}
            if stopped:
                kernreg.stamp(e)
                if staging:
                    e['staging'] = True
                try:
                    k.save()
                except OSError as x:
                    k.procs.pop(pid_)
                    drop(k, pid_)
                    return k.fail(out, f'kernel exec --stopped: cannot write the registry ({x}); nothing was created')
                finally:
                    k.release(e)
    if taken:
        return k.fail(out, taken)
    if stopped:
        out.write(warn + pid_ + '\n')
        return 0
    try:
        rc, msg = k.launch(pid_)
    except BaseException:
        k.release(e)
        raise
    if rc:
        with k.lock:
            k.procs.pop(pid_, None)
        drop(k, pid_)
        kernreg.save_or_say(k, f'{pid_} not started')
        return k.fail(out, msg)
    k.release(e)
    if msg:      # "When the registry list cannot be written" in aos-spec/proc/kernel/impl
        warn += (f'warning: kernel exec: the registry cannot be written ({L.one_line(msg)}): {pid_} runs, but this kernel will not know it '
                 'after it starts again\n')
    out.write(warn + pid_ + '\n')
    return 0
