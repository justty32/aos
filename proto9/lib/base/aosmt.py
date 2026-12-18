# Metatable lookup for the aos command: what X's meta "mapping" points at, prefixes, candidates, owner, recursion guard, exec target, X's .cost (X's .decl: aosdecl).
import json
import os
import stat as _stat

OPS = ('stat', 'read', 'write', 'create', 'remove', 'wstat', 'exec')
NAMES = {'read': ('ls', 'read')}
MAPPED = {'exec': '.exec', 'read': '.ls', 'cost': '.cost', 'decl': '.decl'}     # operation (or cost, decl: aos-spec/base/cost, decl) -> its key in "mapping"
KEYS = ('.exec', '.ls', '.sock', '.cost', '.decl')             # the keys this version reads; others are left for later
META_MAX = 1 << 20

warn = None     # the aos command sets this to say one line; unset (kernel, agent), warnings are dropped


def _warn(s):
    if warn:
        warn(s)


def _regular(p):
    try:
        return _stat.S_ISREG(os.stat(p).st_mode)
    except OSError:
        return False


def json_file(p):
    """A JSON value from the regular file p (at most META_MAX bytes); raises OSError or ValueError."""
    fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as fh:
        b = fh.read(META_MAX + 1)
    if len(b) > META_MAX:
        raise ValueError('bigger than %d bytes' % META_MAX)
    return json.loads(b.decode('utf-8'))


HOME = '$AOS_HOME/'


def home_path(v, env=None):
    """A path written in a file (.aosm "meta", meta "mapping"; "The meta key in .aosm" in aos-spec/base): one starting with
    $AOS_HOME/ gets that part replaced by AOS_HOME's value. -> the path, or None: AOS_HOME is not in env."""
    if not v.startswith(HOME):
        return v
    h = (os.environ if env is None else env).get('AOS_HOME')
    return os.path.join(h, v[len(HOME):]) if h else None


def aosm_meta(m, d, env=None):
    """X's own meta from a .aosm read as the JSON object m, for the folder d ("The meta key in .aosm" in aos-spec/base): the string
    form, or the object form's "." entry (the string is short for it). -> (path, why): path None and why '' when it
    points nowhere (no "meta", or an object with no "."): the caller's default; why set when it is written wrong."""
    v = m.get('meta')
    if v is None and 'meta' not in m:
        return None, ''
    if isinstance(v, dict):
        if '.' not in v:
            return None, ''
        v = v['.']
    if not isinstance(v, str) or not v:
        return None, '"meta" is not a path to a meta file'
    h = home_path(v, env)
    if h is None:
        return None, '"meta" starts with $AOS_HOME/ but AOS_HOME is not set'
    return os.path.normpath(os.path.join(d, h)), ''


def meta_of(d):
    """The path of d's meta ("A domain's meta" in aos-spec/base): d/meta.json unless d/.aosm's "meta" points elsewhere (aosm_meta);
    None when the .aosm's "meta" is written wrong (one warning). A .aosm that is not a regular JSON object: one warning,
    d/meta.json."""
    dflt = os.path.join(d, 'meta.json')
    a = os.path.join(d, '.aosm')
    if not os.path.exists(a):
        return dflt
    if not _regular(a):
        _warn('%s: not a regular file; using %s' % (a, dflt))
        return dflt
    try:
        m = json_file(a)
    except (OSError, ValueError) as e:
        _warn('%s: cannot read it as JSON (%s); using %s' % (a, ' '.join(str(e).split()), dflt))
        return dflt
    if not isinstance(m, dict):
        _warn('%s: not a JSON object; using %s' % (a, dflt))
        return dflt
    p, why = aosm_meta(m, d)
    if why:
        _warn('%s: %s; no mapping for %s' % (a, why, d))
        return None
    return p or dflt


def meta_map(d):
    """({key: path} for the keys of KEYS that d's meta "mapping" points at, the meta's absolute path). A meta not there,
    not a regular file, not a JSON object, or with no "mapping": nothing, said nothing. Values count from d (joined to d
    as given; absolute ones as they are; $AOS_HOME/ as in home_path)."""
    if not os.path.isdir(d):
        return {}, None
    p = meta_of(d)
    if p is None or not _regular(p):
        return {}, None
    p = os.path.abspath(p)
    try:
        doc = json_file(p)
    except (OSError, ValueError):
        return {}, None
    if not isinstance(doc, dict) or 'mapping' not in doc:
        return {}, None
    mp = doc['mapping']
    if not isinstance(mp, dict):
        _warn('%s: "mapping" is not a JSON object; ignored' % p)
        return {}, None
    out = {}
    for k in KEYS:
        if k not in mp:
            continue
        v = mp[k]
        if not isinstance(v, str) or not v:
            _warn('%s: "mapping" "%s" is not a path; ignored' % (p, k))
            continue
        h = home_path(v)
        if h is None:
            _warn('%s: "mapping" "%s" starts with $AOS_HOME/ but AOS_HOME is not set; ignored' % (p, k))
            continue
        f = os.path.join(d, h)
        out[k] = f if '..' in h.split('/') else os.path.normpath(f)
    return out, p


def mapped(d, op):
    """(file, meta) when d's meta "mapping" points somewhere for op, else None (for which)."""
    k = MAPPED.get(op)
    if not k:
        return None
    m, p = meta_map(d)
    return (m[k], p) if k in m else None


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
    ps = prefixes(env)
    m = mapped(d, op)
    if m:
        yield m[0]
    seen = os.path.abspath(m[0]) if m else None
    for p in ps:
        for n in NAMES.get(op, (op,)):
            f = os.path.join(d, p + n)
            if os.path.abspath(f) != seen:
                yield f
            f = os.path.join(d, p, n)
            if not p.endswith('/') and p != '.' and os.path.abspath(f) != seen:
                yield f


def usable(f):
    return os.path.isfile(f) and os.access(f, os.X_OK)


def find_mt(d, op, env):
    if not os.path.isdir(d):
        return None
    for f in candidates(d, op, env):
        if usable(f):
            return f
    return None


def find_cost(d, env):
    """X's .cost (".cost" in aos-spec/base/cost, its details): looked up as a metatable named cost, but the first place that holds a file
    wins, executable or not (links followed; a folder there is absent). Only a folder has one. -> the path, or None."""
    if not os.path.isdir(d):
        return None
    return next((f for f in candidates(d, 'cost', env) if os.path.isfile(f)), None)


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


def attached(t, argv, env):
    """The attached program `aos exec t <word> ...` reaches ("aos exec" in aos-spec/base/cmd; "Words that need
    the caller's side" in aos-spec/base/call): t a folder with no exec metatable of its own, t/<first word> a folder that has one. Only the first
    word is looked at, and only a plain name. -> (file, the folder t/<word>) or None."""
    if not argv or not os.path.isdir(t) or find_mt(t, 'exec', env):
        return None
    w = argv[0]
    if not w or '/' in w or w in ('.', '..'):
        return None
    d = os.path.join(t, w)
    f = find_mt(d, 'exec', env) if os.path.isdir(d) else None
    return (f, os.path.abspath(d)) if f else None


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
