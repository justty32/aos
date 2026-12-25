# The seven aos operations: plan (find only, runs nothing) and main (plan, then run).
import errno
import os
import re
import stat as st
import subprocess
import sys

import aos_aspect
import aos_mt
import aos_sock

BASE = {'stat': 'stat', 'ls': 'read', 'read': 'read', 'cat': 'read', 'write': 'write',
        'create': 'create', 'touch': 'create', 'mkdir': 'create', 'remove': 'remove',
        'rm': 'remove', 'wstat': 'wstat', 'mv': 'wstat', 'exec': 'exec'}
CMDS = {'stat': 'stat', 'ls': 'ls', 'touch': 'touch', 'mkdir': 'mkdir', 'rm': 'rm', 'remove': 'rm'}


def _fail(msg, code):
    sys.stdout.flush()
    print('aos: ' + msg, file=sys.stderr)
    return code


def run_mt(f, d, op, argv, env):
    e = dict(env) if op == 'exec' else aos_mt.mark(env, op, d)
    e['AOS_OBJ'] = os.path.abspath(d)
    e['AOS_OP'] = op
    try:
        os.execve(f, [f] + list(argv), e)
    except OSError as ex:
        return _fail('cannot run %s: %s' % (f, ex.strerror), 126)


# ---- plan: never runs anything ----
# plan(op, args, env) -> dict with 'kind' and 'searched' (list of (dir, base op) looked at):
#   {'kind':'mt', 'file', 'dir', 'mop', 'argv'}   run metatable file
#   {'kind':'cmd', 'argv'}                        default: run an external command
#   {'kind':'builtin', 'name', 'args'}            default done by aos itself
#   {'kind':'refuse', 'code', 'msg'}              not done (msg has no 'aos: ' prefix)

def _mt(f, d, mop, argv, s):
    return {'kind': 'mt', 'file': f, 'dir': d, 'mop': mop, 'argv': argv, 'searched': s}


def _cmd(argv, s):
    return {'kind': 'cmd', 'argv': argv, 'searched': s}


def _bi(name, args, s):
    return {'kind': 'builtin', 'name': name, 'args': args, 'searched': s}


def _refuse(code, msg, s=()):
    return {'kind': 'refuse', 'code': code, 'msg': msg, 'searched': list(s)}


def _shut(why):      # nothing searched counts for aos which; no aspect hint after the line
    return dict(_refuse(126, why), shut=True)


def split_args(args):
    opts, paths, rest = [], [], False
    for a in args:
        if rest or not a.startswith('-'):
            paths.append(a)
        elif a == '--':
            rest = True
        else:
            opts.append(a)
    return opts, paths


def plan(op, args, env):
    try:
        return _plan(op, list(args), env)
    except aos_mt.MtppError as e:
        return _refuse(2, aos_mt.mtpp_msg(e.segment))


def _plan(op, args, env):
    if op not in BASE:
        return _refuse(2, 'unknown subcommand: %s' % op)
    if op == 'exec':
        return _plan_exec(args, env)
    if op == 'mv':
        return _plan_mv(args, env)
    if op == 'wstat':
        return _plan_wstat(args, env)
    opts, paths = split_args(args)
    mop = BASE[op]
    if not paths and op in ('stat', 'ls'):
        paths = ['.']
        args = args + paths      # the program that runs (stat has no default) gets cwd too
    if not paths and op == 'write' and opts:
        return _write_opt(opts)
    if not paths:
        return _refuse(2, '%s needs a path' % op)
    if op == 'write' and len(paths) > 1:
        return _refuse(2, 'write takes one path; nothing written')
    if len(paths) > 1:
        s = [(aos_mt.owner(p, mop), mop) for p in paths]
        for p, (d, _) in zip(paths, s):
            if aos_mt.find_mt(d, mop, env):
                return _refuse(2, '%s got more than one path and %s has a %s metatable: '
                               'give one path at a time; nothing done' % (op, p, mop), s)
        if mop == 'read' and op != 'ls':
            return _bi('cat', opts + paths, s)
        return _cmd(_default_cmd(op, args), s)
    p = paths[0]
    d = aos_mt.owner(p, mop)
    s = [(d, mop)]
    f = aos_mt.find_mt(d, mop, env)
    why = f and aos_mt.shut_mt(d, f)
    if why:
        return _shut(why)
    if f and not aos_mt.busy(env, mop, d):
        return _mt(f, d, mop, _mt_argv(op, p, opts), s)
    if mop == 'read' and op != 'ls':
        return _cmd(['ls'] + args, s) if os.path.isdir(p) else _bi('cat', [p], s)
    if op == 'write':
        return _write_opt(opts, s) if opts else _plan_write(p, env, s)
    return _cmd(_default_cmd(op, args), s)


def _mt_argv(op, p, opts):
    if BASE[op] not in ('create', 'remove'):
        return opts
    name = os.path.basename(p.rstrip('/'))
    if BASE[op] == 'create' and op in ('create', 'mkdir'):
        isdir = op == 'mkdir' or '-d' in opts
        return [name] + (['-d'] if isdir else []) + [o for o in opts if o != '-d']
    return [name] + opts


def _default_cmd(op, args):
    if op in ('create', 'touch', 'mkdir'):
        if op == 'mkdir' or (op == 'create' and '-d' in args):
            return ['mkdir'] + ([a for a in args if a != '-d'] if op == 'create' else args)
        return ['touch'] + args
    return [CMDS[op]] + args


def _write_opt(opts, s=()):      # without a metatable write takes no options: taken and dropped, the file would be replaced
    return _refuse(2, 'write: unknown option %s; nothing written (a path starting with "-" goes after --)' % opts[0], s)


def _plan_write(p, env, s):
    if os.path.exists(p):
        m = os.stat(p).st_mode
        if aos_sock.is_sock(p):      # a unix socket, or a pointer file ("sock" in aos-spec/base/req)
            return _refuse(2, '%s is a socket: write does not send requests (use: aos req %s ...)' % (p, p), s)
        if st.S_ISDIR(m):
            return _refuse(2, '%s is a folder: nothing written' % p, s)
    else:
        pd = os.path.dirname(os.path.abspath(p))
        if aos_mt.find_mt(pd, 'create', env):
            return _refuse(2, '%s is not there and its folder has a create metatable: '
                           'make it first (aos create %s); nothing written' % (p, p), s + [(pd, 'create')])
    return _bi('write', [p], s)


def _plan_wstat(args, env):
    if len(args) != 2 or args[0].startswith('-') or not re.match(r'(name|mode)=', args[1]):
        return _refuse(2, 'usage: aos wstat P name=NEW | aos wstat P mode=OCTAL')
    p, a = args
    d = aos_mt.owner(p, 'wstat')
    s = [(d, 'wstat')]
    f = aos_mt.find_mt(d, 'wstat', env)
    why = f and aos_mt.shut_mt(d, f)
    if why:
        return _shut(why)
    if f and not aos_mt.busy(env, 'wstat', d):
        return _mt(f, d, 'wstat', [os.path.basename(p.rstrip('/')), a], s)
    return _wstat_default(p, a, s)


def _wstat_default(p, a, s):
    key, val = a.split('=', 1)
    if key == 'name':
        if not val or '/' in val:
            return _refuse(2, 'wstat name must be a plain name without /', s)
        return _bi('rename', [p, val], s)
    try:
        int(val, 8)
    except ValueError:
        return _refuse(2, 'wstat mode must be octal: %s' % val, s)
    return _bi('chmod', [p, val], s)


def _plan_mv(args, env):
    opts, paths = split_args(args)
    if len(paths) < 2:
        return _refuse(2, 'usage: aos mv [options] SOURCE... DEST')
    if len(paths) == 2:
        a, b = paths
        da, db = os.path.dirname(os.path.abspath(a)), os.path.dirname(os.path.abspath(b))
        if da == db and not os.path.isdir(b):
            s = [(da, 'wstat')]
            f = aos_mt.find_mt(da, 'wstat', env)
            why = f and aos_mt.shut_mt(da, f)
            if why:
                return _shut(why)
            if f and not aos_mt.busy(env, 'wstat', da):
                return _mt(f, da, 'wstat', [os.path.basename(a), 'name=' + os.path.basename(b)], s)
            return _cmd(['mv'] + args, s)
    dest = paths[-1]
    dd = dest if os.path.isdir(dest) else os.path.dirname(os.path.abspath(dest))
    dirs = [os.path.dirname(os.path.abspath(p)) for p in paths[:-1]] + [dd]
    s = [(d, o) for d in dirs for o in ('remove', 'create', 'wstat')]
    for d, o in s:
        if aos_mt.find_mt(d, o, env):
            return _refuse(2, 'mv across folders and %s has a %s metatable: not done '
                           '(rename inside one folder, or move it by hand)' % (d, o), s)
    return _cmd(['mv'] + args, s)


def _plan_exec(args, env):
    if not args:
        return _refuse(2, 'exec needs a path')
    x, argv = args[0], args[1:]
    got = aos_mt.pick(x, argv, env)
    if got is None:
        why = aos_mt.shut_why(x, argv, env)
        if why:
            return _shut(why)
        return _refuse(127 if not os.path.exists(x) else 126, aos_mt.cannot_run_why(x, env), _exec_places(x, argv))
    f, obj, words = got
    if obj is None:
        return _bi('exec', [x] + words, _exec_places(x, argv))
    attached = len(words) < len(argv)      # the attached program of the domain argv[0], with the words after it
    return _mt(f, obj, 'exec', words, [(x, 'exec'), (obj, 'exec')] if attached else [(x, 'exec')])


def _exec_places(x, argv):
    """The folders looked at for a metatable when exec finds none ("aos which -a")."""
    w = argv[0] if argv else ''
    sub = w not in ('', '.', '..') and '/' not in w and os.path.isdir(os.path.join(x, w))
    return [(x, 'exec')] + ([(os.path.join(x, w), 'exec')] if sub else [])


def describe(p):
    """One line (no 'aos: ' prefix) saying what plan p would do."""
    k = p['kind']
    if k == 'mt':
        return os.path.abspath(p['file'])
    if k == 'cmd':
        return 'default: ' + ' '.join(p['argv'])
    if k == 'builtin':
        return 'default: %s %s' % (p['name'], ' '.join(p['args']))
    return p['msg']


# ---- run ----

def _run_builtin(p, env):
    name, a = p['name'], p['args']
    try:
        if name == 'exec':
            os.execve(a[0], a, aos_mt.exec_env(env, None))
        elif name == 'write':
            if sys.stdin is None:
                return _fail('%s: stdin is closed; nothing written' % a[0], 1)
            _write(a[0])
        elif name == 'rename':
            os.rename(a[0], os.path.join(os.path.dirname(a[0]), a[1]))
        elif name == 'chmod':
            os.chmod(a[0], int(a[1], 8))
        elif name == 'cat':
            return _cat(a)
    except OSError as ex:
        if name == 'exec':
            return _fail('cannot run %s: %s' % (a[0], ex.strerror), 126)
        return _fail('%s: %s' % (a[0], ex.strerror), 1)
    return 0


def _write(x):
    """x becomes all of stdin. A regular file, or none yet, is written only after the end of the input, so an input that
    is stopped (a signal, a read error) leaves it as it was, or not there; the copy at the end is not atomic. It is the
    same file (link, mode, hard links), and one that cannot be written is told at once. Anything else is opened first."""
    try:
        m = os.stat(x).st_mode
    except FileNotFoundError:
        m = None
    if not x or x.endswith('/') or m is not None and not st.S_ISREG(m):
        with open(x, 'wb') as fh:
            fh.write(sys.stdin.buffer.read())
        return
    probe = None
    if m is None:
        d = os.path.dirname(os.path.realpath(x))
        os.stat(d)
        if not os.access(d, os.W_OK | os.X_OK):
            e = errno.EROFS if os.statvfs(d).f_flag & os.ST_RDONLY else errno.EACCES
            raise OSError(e, os.strerror(e))
    else:
        probe = os.open(x, os.O_WRONLY)      # held to the end: nothing is closed after writing before the content is there
    import select
    import shutil
    import tempfile
    try:
        with tempfile.SpooledTemporaryFile(max_size=8 << 20) as tmp:
            fd = sys.stdin.fileno()
            while True:
                try:
                    b = os.read(fd, 65536)
                except BlockingIOError:
                    select.select([fd], [], [])
                    continue
                if not b:
                    break
                tmp.write(b)
            tmp.seek(0)
            with open(x, 'wb') as fh:
                shutil.copyfileobj(tmp, fh, 8 << 20)
    finally:
        if probe is not None:
            os.close(probe)


def _cat(a):
    opts, paths = split_args(a)
    rc = 0
    for x in paths:
        if os.path.isdir(x):
            sys.stdout.flush()
            r = subprocess.call(['ls'] + opts + [x])
        else:
            try:
                with open(x, 'rb') as fh:
                    while True:
                        b = fh.read(65536)
                        if not b:
                            break
                        sys.stdout.buffer.write(b)
                r = 0
            except OSError as ex:
                r = _fail('%s: %s' % (x, ex.strerror), 1)
        rc = rc or r
    sys.stdout.flush()
    return rc


def main(op, args, env):
    p = plan(op, args, env)
    k = p['kind']
    if k == 'refuse':
        rc = _fail(p['msg'], p['code'])     # 126 for exec on a folder: no exec metatable (an AOS_MTPP refusal is 2)
        h = aos_aspect.hint('exec', args[0], args[1:]) if op == 'exec' and rc == 126 and not p.get('shut') else None
        return _fail(h, rc) if h else rc
    if k == 'mt':
        return run_mt(p['file'], p['dir'], p['mop'], p['argv'], env)
    if k == 'cmd':
        try:
            os.execvpe(p['argv'][0], p['argv'], env)
        except OSError as ex:
            return _fail('cannot run %s: %s' % (p['argv'][0], ex.strerror),
                         127 if ex.errno == errno.ENOENT else 126)
    return _run_builtin(p, env)
