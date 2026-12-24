# aos_mv_checks.py: the reading half of aos-mv: the install's modules, what registry and disk show, and every reason to refuse.
import json
import os
import re
import shlex
import sys
import time

sys.dont_write_bytecode = True

M = {}      # the install's modules, filled by load()


def aos_home():
    return os.path.normpath(os.environ.get('AOS_HOME') or os.path.join(os.path.expanduser('~'), 'aos', 'home'))


def load():
    """Modules from $AOS_HOME/lib. AOS_HOME is set for kernreg (kept paths are written $AOS_HOME/<rest>) and aos-refs."""
    home = os.environ['AOS_HOME'] = aos_home()
    lib = os.path.join(home, 'lib')
    if not os.path.isfile(os.path.join(lib, 'proc', 'kernel', 'kernreg.py')):
        raise ImportError(f'no aos install at {home} (set AOS_HOME)')
    sys.path[1:1] = [os.path.join(lib, *p) for p in (('base',), ('base', 'req'), ('proc', 'kernel'), ('agent', 'eca'))]
    for name in ('aos_req', 'kernreg', 'kernold', 'kernexec', 'kernenv', 'ecascreen'):
        M[name] = __import__(name)


def req(target, *words, timeout=60):
    """-> (exit code, text) of one request, stdin empty, no argv of any process holds it."""
    return M['aos_req'].capture(target, list(words), timeout=timeout)


def last_line(text):
    return (text.strip().split('\n')[-1] if text.strip() else '(no text)')[:300]


def under(path, top):
    return path == top or path.startswith(top.rstrip('/') + '/')


def inside(path, top):
    """path, as written or realpath'd, is at or under top (top is already real)."""
    return isinstance(path, str) and path.startswith('/') and (
        under(os.path.normpath(path), top) or under(os.path.realpath(path), top))


def split_proc(path):
    """K/kernel/procs/<id> -> (realpath of K, id); None when it is not of that form."""
    m = re.match(r'^(.*)/kernel/procs/([^/]+)$', os.path.normpath(path))
    if not path.startswith('/') or not m or m[2] in ('.', '..'):
        return None
    return os.path.realpath(m[1] or '/'), m[2]


def proc_path(k, i):
    return os.path.join(k, 'kernel', 'procs', i)


def registry(k):
    return M['kernreg'].read(os.path.join(k, 'kernel'))


def entries_under(top, seen=()):
    """-> (proc path, entry) of every proc of the kernel at top and below it."""
    if not os.path.isfile(os.path.join(top, 'kernel', 'registry.json')):
        return
    for i, e in registry(top).items():
        p = proc_path(top, i)
        yield p, e
        if e['kind'] == 'exec' and os.path.realpath(p) not in seen:
            yield from entries_under(p, (*seen, os.path.realpath(p)))


def agent_dirs(top):
    for d, dirs, _ in os.walk(top):
        if 'agent' in dirs:
            yield d


def running_under(old):
    """old (it runs) and every proc below it that runs: a stopped one keeps an old agent/status and past timers."""
    return [old] + [p for p, e in entries_under(old) if e['kind'] == 'exec' and e['status'] == 'running']


def busy_agents(old):
    """-> (agent folder, first word of its status, its "background:" line or '') of every one busy, stopping or with that line."""
    out = []
    for d in running_under(old):
        try:
            with open(os.path.join(d, 'agent', 'status'), encoding='utf-8', errors='replace') as fh:
                lines = fh.read().split('\n')
        except OSError:
            continue
        # a CLI that stays leaves line 1 idle or paused, and moving the agent would end its background work
        first, back = lines[0].strip(), next((x for x in lines[1:] if x.startswith('background:')), '')
        if first in ('busy', 'stopping') or back:
            out.append((d, first, back))
    return out


def due_timers(old, margin):
    out, now = [], time.time()
    for d in running_under(old):
        p = os.path.join(d, 'agent', 'timer', 'list.json')
        try:
            with open(p, encoding='utf-8') as fh:
                timers = json.load(fh).get('timers') or []
        except FileNotFoundError:
            continue
        except (OSError, ValueError, AttributeError) as x:
            out.append(f'{p} cannot be read ({type(x).__name__}); look at it')
            continue
        for t in timers:
            nxt = t.get('next') if isinstance(t, dict) else None
            if isinstance(nxt, (int, float)) and nxt <= now + margin:
                when = 'due already' if nxt <= now else f'due in {nxt - now:.0f} s'
                out.append(f'timer "{t.get("name")}" of {d} is {when}; wait until it has run')
    return out


def screens(old):
    """-> the roots at or under old whose screen has a tmux process (found by its -L name in /proc)."""
    names = {M['ecascreen'].screen_name(d): d for d in {old, *agent_dirs(old)}}
    found = {}
    for n in os.listdir('/proc'):
        if not n.isdigit():
            continue
        try:
            with open(f'/proc/{n}/comm') as fh:
                if not fh.read().startswith('tmux'):
                    continue
            with open(f'/proc/{n}/cmdline', 'rb') as fh:
                words = fh.read().decode('utf-8', 'replace').replace('\0', ' ').split()
        except OSError:
            continue
        for w in words:
            if w in names:
                found[w] = names[w]
    return found


def caller_inside(old):
    """-> the names by which this process or one above it says it is at or under old."""
    out = []
    for pid in M['kernold'].ancestors():
        try:
            with open(f'/proc/{pid}/environ', 'rb') as fh:
                env = fh.read().split(b'\0')
        except OSError:
            continue
        for kv in env:
            k, _, v = kv.decode('utf-8', 'replace').partition('=')
            if k in ('AOS_AGENT_SELF', 'AOS_PROC_SELF', 'AOS_KERNEL') and inside(v, old):
                out.append(f'{k} of pid {pid}')
    return out


def left_alive(*paths):
    """-> English for what still runs at or under these roots, '' when nothing does."""
    skip = M['kernold'].ancestors()
    found = [x for p in paths for x in M['kernold'].procs_under(p, skip)]
    return M['kernold'].left_text(found) if found else ''


def new_env(e, old, new, overrides):
    """The env of the moved proc: values that are old or start with old/ get new; --env wins."""
    env = {n: (new + v[len(old):] if under(v, old) else v) for n, v in (e.get('env') or {}).items()}
    env.update(overrides)
    return env


def facts(e, env):
    return {'target': e['target'], 'cwd': e.get('cwd'), 'env': env, 'log': e.get('log'), 'nsopt': e.get('nsopt') or []}


def stage_of(c):
    """What registry and disk show: 'new', 'staged' (entry made, folder not moved), 'moved' (folder moved, not
    published), 'published' (b is there, a is gone), or None with why it is in the way."""
    st, e_old, e_new = c.kn_reg.get(c.staging), c.ko_reg.get(c.a), c.kn_reg.get(c.b)
    old_there, tmp_there = os.path.lexists(c.old), os.path.lexists(c.tmp)
    full = os.path.isdir(c.tmp) and not os.path.islink(c.tmp) and bool(os.listdir(c.tmp))
    taken = e_new is not None or os.path.lexists(c.new)
    if st is None and not tmp_there:
        if e_new is not None and os.path.isdir(c.new) and e_old is None and not old_there:
            return 'published', ''
        return 'new', ''
    in_way = f'the staging name {c.tmp} exists and is not a cut move of this one'
    if st is None or not st.get('staging') or taken:
        return None, in_way + '; look at it, or give --staging-name'
    if not old_there and full:
        return 'moved', ''
    if os.path.isdir(c.old) and not os.path.islink(c.old) and not full and e_old is not None and e_old['kind'] == 'exec':
        if facts(st, st.get('env') or {}) == facts(e_old, new_env(e_old, c.old, c.new, c.overrides)):
            return 'staged', ''
        return None, in_way + ' (its start facts differ); give the --env of the first run, or kernel rm --kill it'
    return None, in_way + f'; look where the content is (ls -A {c.old} {c.tmp})'


def check_kernels(c, bad):
    """Both kernels answer and keep a registry. -> False when nothing more can be read."""
    for k in dict.fromkeys((c.ko, c.kn)):
        rc, text = req(k, 'kernel', 'ls', timeout=20)
        if rc:
            bad.append((f'kernel {k} does not answer ({last_line(text)})', 'start it'))
        elif not M['kernreg'].registry_on(os.path.join(k, 'kernel'))[0]:
            bad.append((f'kernel {k} has its registry switched off', 'switch it on, or move by hand'))
    return not bad


def check_caller(c, bad):
    who = caller_inside(c.old)
    if who:
        bad.append((f'the caller is at or under OLD ({who[0]})', 'run it from outside'))


def check_running(c, e, bad):
    """What only a running proc can be in the middle of."""
    if e['status'] == 'running':
        if not c.args.stop:
            bad.append((f'{c.a} is running', 'give --stop'))
        end = time.time() + c.args.wait
        while busy_agents(c.old) and time.time() < end:
            time.sleep(0.5)
        for d, first, back in busy_agents(c.old):
            todo = 'wait, or --wait SEC'
            if first not in ('busy', 'stopping'):
                bad.append((f'{d} has background work, a move would end it: "{back[:200]}"',
                            f'{todo}; or end that work on purpose: aos req {d} eca close'))
                continue
            if first == 'busy':
                todo += f'; if mail never leaves it a gap: aos req {d} agent ctl pause -t 600, then aos-mv again (aos-mv -h: "paused")'
            bad.append((f'in a round: {d} is {first}', todo))
        for why in due_timers(c.old, c.args.timer_margin):
            bad.append((why, 'or give a smaller --timer-margin'))
    found = screens(c.old)
    if found and not c.args.close_screen:
        name, d = next(iter(found.items()))
        bad.append((f'a screen is open: {name} of {d}', 'ask who uses it, then give --close-screen'))


def check_queues(c, e, bad):
    procs = [(c.old, e)] + [x for x in entries_under(c.old) if 'eca' in x[1]['target'] and 'kernel' in x[1]['target']]
    for p, entry in procs:
        if entry['status'] != 'running':
            continue
        rc, text = req(p, 'eca-kernel', 'queue', timeout=10)
        m = re.match(r'running .*?waiting (\d+)', text) if rc == 0 else None
        if m and int(m[1]):
            bad.append((f'the eca kernel {p} has {m[1]} waiting', 'wait until it says waiting 0'))


def check_places(c, e, env, bad):
    """Nothing the start needs may stay behind under the old path."""
    for label, v in [('target', e['target']), ('cwd', e.get('cwd'))] + [('--ns file', f) for f in e.get('nsopt') or []]:
        if inside(v, c.old):
            bad.append((f'the {label} of {c.a} is under OLD ({v})', 'give the proc one outside first'))
    for p, child in entries_under(c.old):
        named = [k for k in ('target', 'cwd') if inside(child.get(k), c.old)]
        named += ['--ns file' for f in child.get('nsopt') or [] if inside(f, c.old)]
        named += [f'env {n}' for n, v in (child.get('env') or {}).items() if inside(v, c.old)]
        if named:
            bad.append((f'{p} names OLD in its {", ".join(named)}', 'it would wake with the old path; change it first'))
    why = M['kernenv'].parse([f'{n}={v}' for n, v in env.items()])[1]
    if why:
        bad.append((why.replace('; nothing was started', ''), 'give --env to replace it'))
    if e.get('cwd') and not os.path.isdir(e['cwd']):
        bad.append((f'the cwd {e["cwd"]} is not a folder', 'make it first'))
    lists = []
    for k in (c.ko, c.kn):
        try:
            with open(os.path.join(k, 'kernel', 'ns.json'), 'rb') as fh:
                lists.append(fh.read())
        except FileNotFoundError:
            lists.append(None)
    if lists[0] != lists[1] and not c.args.ns_change:
        bad.append(('the two kernels have different kernel/ns.json', 'compare them, then give --ns-change'))


def check_target(c, bad):
    why = M['kernexec'].name_why(c.b)
    if why:
        bad.append((f'"{c.b}" is not a proc id: {why}', 'give another name'))
    why = M['kernexec'].name_why(c.staging)
    if why:
        bad.append((f'"{c.staging}" is not a staging name: {why}', 'give --staging-name'))
    if inside(c.kn, c.old):
        bad.append(('the new kernel is at or under OLD', 'pick a kernel outside it'))


def check_role(c, e, bad):
    """A role (`kernel srv`) goes with the proc: the new kernel must know the call."""
    if not e.get('srv'):
        return
    rc, text = req(c.kn, 'kernel', 'help', timeout=20)
    if rc or not re.search(r'(?m)^srv <id> <role>\t', text):
        bad.append((f'{c.a} has the role {e["srv"]} and the kernel {c.kn} has no "kernel srv" call',
                    'start that kernel again on this version, or take the role away first'))


def served(c):
    """-> (kernel root, id, role, S) of OLD and of every proc below it that has a role: it serves the tree of the kernel S."""
    procs = [(c.ko, c.a, c.entry)]
    procs += [(os.path.dirname(os.path.dirname(os.path.dirname(p))), os.path.basename(p), e) for p, e in entries_under(c.old)]
    procs = [x for x in procs if (x[2].get('srv') or x[2].get('srv_local')) and not x[2].get('staging')]
    if not procs:
        return []
    srv, out = __import__('aos_srv'), []
    for k, i, e in procs:
        try:
            got = srv.serves(k, e)
        except ValueError:      # it serves nothing
            got = None
        if got:
            out.append((k, i, *got))
    return out


def check_near_roles(c, bad):
    """A role for a sub-tree is kept as a distance above the holder's kernel: a move across that would serve another tree."""
    for k, i, role, s in served(c):
        srv = __import__('aos_srv')
        if under(s, c.old) or not srv.above(s):      # it moves along, or it is the top's
            continue
        take = shlex.join(['aos', 'req', k, 'kernel', 'srv', '--rm', i])
        give = shlex.join(['aos', 'req', k, 'kernel', 'srv', '--under', s, i, role])
        bad.append((f'{proc_path(k, i)} has the role {role} for the sub-tree of {s} only, which a move does not keep',
                    f'take it away first: {take}; after the move give it again, with the new paths (as they are now: {give})'))


def role_links(c):
    """-> the links and marks a kernel itself puts up for the roles at or under OLD: not to be repointed by hand."""
    out = set()
    for _, _, role, s in served(c):
        srv = __import__('aos_srv')
        folder = os.path.realpath(os.path.join(s, srv.place()))
        out.add(os.path.join(folder, role))
        if srv.above(s):
            out.add(os.path.join(folder, f'.{role}'))
    return out


def check_all(c):
    """-> (stage, [(why, what to do)]). Fills c.entry and c.env for the stages that have them."""
    bad = []
    if not check_kernels(c, bad):
        return None, bad
    c.ko_reg, c.kn_reg = registry(c.ko), registry(c.kn)
    check_caller(c, bad)
    stage, why = stage_of(c)
    if stage is None:
        return stage, bad + [(why, 'nothing was changed')]
    if stage not in ('new', 'staged'):
        return stage, bad
    check_target(c, bad)
    e = c.ko_reg.get(c.a)
    if e is None:
        return stage, bad + [(f'{c.ko} has no proc "{c.a}"', 'check OLD')]
    if e['kind'] != 'exec':
        return stage, bad + [(f'{c.a} is an added entry', 'kernel rm and add it instead')]
    if os.path.islink(c.old) or not os.path.isdir(c.old):
        return stage, bad + [(f'{c.old} is not a folder', 'look at it')]
    c.entry, c.env = e, new_env(e, c.old, c.new, c.overrides)
    if stage == 'new' and (c.b in c.kn_reg or os.path.lexists(c.new)):
        bad.append((f'NEW {c.new} exists', 'pick a free name'))
    procs = os.path.join(c.kn, 'kernel', 'procs')
    if os.stat(c.old).st_dev != os.stat(procs).st_dev:
        bad.append((f'{c.old} and {procs} are on different file systems', 'a move here would copy; not done'))
    check_running(c, e, bad)
    check_queues(c, e, bad)
    check_places(c, e, c.env, bad)
    check_role(c, e, bad)
    check_near_roles(c, bad)
    return stage, bad
