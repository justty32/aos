# Metatable lookup for the aos command: prefixes, candidates, owner, recursion guard, exec target.
import os

OPS = ('stat', 'read', 'write', 'create', 'remove', 'wstat', 'exec')
NAMES = {'read': ('ls', 'read')}


class MtppError(Exception):
    """AOS_MTPP has a refused segment (starts with / or contains ..)."""

    def __init__(self, segment):
        super().__init__(segment)
        self.segment = segment


def mtpp_msg(segment):
    return 'AOS_MTPP: "%s" is refused (a prefix may not start with / or contain ..)' % segment


def prefixes(env):
    out = []
    for seg in env.get('AOS_MTPP', '').split(':'):
        if not seg:
            continue
        if seg.startswith('/') or '..' in seg:
            raise MtppError(seg)
        while seg.startswith('./'):
            seg = seg[2:]
        if seg and seg not in out:
            out.append(seg)
    if '.' not in out:
        out.append('.')
    return out


def candidates(d, op, env):
    for p in prefixes(env):
        for n in NAMES.get(op, (op,)):
            yield os.path.join(d, p + n)
            if not p.endswith('/') and p != '.':
                yield os.path.join(d, p, n)


def usable(f):
    return os.path.isfile(f) and os.access(f, os.X_OK)


def find_mt(d, op, env):
    if not os.path.isdir(d):
        return None
    for f in candidates(d, op, env):
        if usable(f):
            return f
    return None


def owner(p, op):
    if op in ('create', 'remove', 'wstat'):
        return os.path.dirname(os.path.abspath(p.rstrip('/') or '/'))
    return p


def _busy_line(op, d):
    return '%s %s' % (op, os.path.abspath(d))


def busy(env, op, d):
    return _busy_line(op, d) in env.get('AOS_MT_BUSY', '').split('\n')


def mark(env, op, d):
    new = dict(env)
    old = new.get('AOS_MT_BUSY', '')
    new['AOS_MT_BUSY'] = (old + '\n' if old else '') + _busy_line(op, d)
    return new


def exec_target(t, env):
    """Return (file, obj) or None. obj is None when t itself is the file to run."""
    if os.path.isfile(t) and os.access(t, os.X_OK):
        return (t, None)
    if os.path.isdir(t):
        f = find_mt(t, 'exec', env)
        if f:
            return (f, os.path.abspath(t))
    return None


def exec_env(env, obj):
    new = dict(env)
    if obj is None:
        new.pop('AOS_OBJ', None)
        new.pop('AOS_OP', None)
    else:
        new['AOS_OBJ'] = obj
        new['AOS_OP'] = 'exec'
    return new


def cannot_run_why(t, env):
    if not os.path.exists(t):
        return '%s: no such file or folder' % t
    if os.path.isdir(t):
        try:
            prefixes(env)
        except MtppError as e:
            return mtpp_msg(e.segment)
        return '%s is a folder with no exec metatable: nothing to run (to look inside: aos ls %s)' % (t, t)
    if os.path.isfile(t) and not os.access(t, os.X_OK):
        return '%s is not executable (to see what is in it: aos read %s)' % (t, t)
    return '%s cannot be run' % t


def runnable(t):
    try:
        return exec_target(t, os.environ) is not None
    except MtppError:
        return False


def obj_of_self(argv0):
    env = os.environ
    obj = env.get('AOS_OBJ')
    if env.get('AOS_OP') != 'exec' or not obj or not os.path.isdir(obj):
        return None
    try:
        f = find_mt(obj, 'exec', env)
    except MtppError:
        return None
    if f and os.path.realpath(f) == os.path.realpath(argv0):
        return obj
    return None
