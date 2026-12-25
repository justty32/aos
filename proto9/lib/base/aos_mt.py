# Metatable lookup for the aos command: what X's meta "mapping" points at, prefixes, candidates, owner, recursion guard, exec target.
import json
import os
import stat as _stat

import aos_box
import aos_json

OPS = ('stat', 'read', 'write', 'create', 'remove', 'wstat', 'exec')
NAMES = {'read': ('ls', 'read')}
MAPPED = {'exec': '.exec', 'read': '.ls', 'decl': '.decl'}     # operation (or decl: aos-spec/base/decl) -> its key in "mapping"
KEYS = ('.exec', '.ls', '.sock', '.decl')             # the keys this version reads; others are left for later
META_MAX = 1 << 20
STUB_MAX = 4096      # bytes: a stub is far smaller; a bigger .exec is not read whole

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
    return aos_json.loads(b.decode('utf-8'))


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
    """AOS_MTPP has a refused segment (contains ..)."""

    def __init__(self, segment):
        super().__init__(segment)
        self.segment = segment


def mtpp_msg(segment):
    return 'AOS_MTPP: "%s" is refused (a prefix may not contain ..)' % segment


def prefixes(env):
    """The prefixes of AOS_MTPP in order, "." last. One starting with / is a place of its own: the same programs for every folder."""
    out = []
    for seg in env.get('AOS_MTPP', '').split(':'):
        if not seg:
            continue
        if '..' in seg:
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
    if not argv or not os.path.isdir(t) or find_mt(t, 'exec', env) or not _plain(argv[0]):
        return None
    d = os.path.join(t, argv[0])
    f = find_mt(d, 'exec', env) if os.path.isdir(d) else None
    return (f, os.path.abspath(d)) if f else None


def _plain(w):
    return bool(w) and '/' not in w and w not in ('.', '..')


def _lookup(t, argv, env):
    """What the files say `aos exec t argv...` runs -> (file, obj or None, the words it gets) or None."""
    x = exec_target(t, env)
    if x:
        return x[0], x[1], list(argv)
    a = attached(t, argv, env)
    return (a[0], a[1], list(argv[1:])) if a else None


def _inside(t, got):
    """aos_box.place of t, or of the file or folder got (_lookup) would run."""
    return aos_box.place(t) or got and (aos_box.place(got[0]) or got[1] and aos_box.place(got[1])) or None


def pick(t, argv, env):
    """What `aos exec t argv...` runs for someone at this end: (file, obj or None, the words it gets) or None. Shut in a
    namespace, only a program of the install for the folder (aos_box.program): nothing inside says what runs out here."""
    hit = aos_box.place(t)
    if hit is None:
        got = _lookup(t, argv, env)
        if got is None or not _inside(t, got):
            return got
    if hit and hit[2]:
        return None
    d = hit[0] if hit else os.path.realpath(t)
    f = aos_box.program(d)
    if f:
        return f, d, list(argv)
    if argv and _plain(argv[0]):
        d = os.path.join(d, argv[0])
        f = aos_box.program(d)
        if f:
            return f, d, list(argv[1:])
    return None


def _shut_line(t, b):
    if b is None:
        return '%s: cannot tell whether it is in an instance shut in a namespace: nothing run; to talk to it: aos req %s ...' % (t, t)
    return ('%s is in an instance shut in a namespace (%s/ns/list.json): a program from inside it is not run out here; '
            'to talk to it: aos req %s ...' % (t, b, t))


def shut_why(t, argv, env):
    """The refusal line when pick gives nothing only because t is shut in (the files do say something), else None."""
    if pick(t, argv, env) is not None:
        return None
    got = _lookup(t, argv, env)
    hit = got and _inside(t, got)
    return _shut_line(t, hit[1]) if hit else None


def shut_mt(d, f):
    """The refusal line when the metatable f of the folder d (find_mt) is inside a namespace, else None."""
    hit = aos_box.place(d) or aos_box.place(f)
    return _shut_line(d, hit[1]) if hit else None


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
    """AOS_OBJ when AOS_OP is exec and this program (argv0) is that folder's exec metatable: the file itself (a link to it,
    a meta "mapping" naming it), or the folder's stub of it ("Links into the install" in aos-spec/proc/portable: the stub
    tells the program its folder, and a view of the folder, as aos-mount makes, may show the stub with no meta.json).
    Shut in a namespace: nothing in the folder is read, argv0 has to be the program aos_box names for it.
    -> the folder, or None."""
    env = os.environ
    obj = env.get('AOS_OBJ')
    if env.get('AOS_OP') != 'exec' or not obj or not os.path.isdir(obj):
        return None
    hit = aos_box.place(obj)
    if hit:
        f = None if hit[2] else aos_box.program(hit[0])
        return obj if f and os.path.realpath(f) == os.path.realpath(argv0) else None
    try:
        f = find_mt(obj, 'exec', env)
    except MtppError:
        return None
    if f and (os.path.realpath(f) == os.path.realpath(argv0) or _is_stub_of(f, argv0)):
        return obj
    return None


def _is_stub_of(f, argv0):
    """f (followed through links) is the stub stub_text writes for the program argv0."""
    try:
        with open(f, 'rb') as fh:
            have = fh.read(STUB_MAX + 1)
    except OSError:
        return False
    if not have.startswith(b'#!/bin/sh\n') or len(have) > STUB_MAX:
        return False
    progs = {os.path.abspath(argv0), os.path.realpath(argv0)}
    return any(have == stub_text(stub_target(p)).encode() for p in progs)


def stub_target(prog):
    """The text a stub and a meta "mapping" name a program of the install by: prog (an absolute path) as $AOS_HOME/<rest> when it
    is under AOS_HOME ("Kept paths" in aos-spec/proc/portable), else as it is."""
    import aos_path
    return aos_path.home_fold(prog)


def stub_text(target):
    """The stub of a folder that runs target (stub_target's text) for it ("Links into the install" in aos-spec/proc/portable):
    reads $AOS_HOME when it runs, tells the program the folder (AOS_OBJ, AOS_OP) as `aos exec` does."""
    import re
    import shlex
    home = target.startswith(HOME)
    if not home:
        q = shlex.quote(target)
    elif re.fullmatch(r'[A-Za-z0-9._/+@%-]+', target[len(HOME):]):
        q = '"%s"' % target
    else:
        q = '"$AOS_HOME"/' + shlex.quote(target[len(HOME):])
    guard = ': "${AOS_HOME:?is not set: export AOS_HOME=<the aos install> and run again}"\n' if home else ''
    return ('#!/bin/sh\n# Runs %s of the aos install for this folder (aos-spec/proc/portable, "Links into the install").\n%s'
            'd=$(cd "$(dirname "$0")" && pwd) || exit 126\nAOS_OBJ=$d AOS_OP=exec exec %s "$@"\n') % (target, guard, q)


def _read_at(fd, name):
    """-> the bytes of the regular file name in the folder fd (not through a link), or None when it is not there."""
    try:
        f = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    except FileNotFoundError:
        return None
    with os.fdopen(f, 'rb') as fh:
        return fh.read(META_MAX + 1)


def _put_at(fd, name, data, mode):
    """name in the folder fd becomes data (mode), made beside and renamed over, so one that runs it never sees half."""
    tmp = '%s.%d.new' % (name, os.getpid())
    try:
        f = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode, dir_fd=fd)
        with os.fdopen(f, 'wb') as fh:
            fh.write(data)
        os.chmod(tmp, mode, dir_fd=fd)
        os.rename(tmp, name, src_dir_fd=fd, dst_dir_fd=fd)
    except BaseException:
        try:
            os.unlink(tmp, dir_fd=fd)
        except OSError:
            pass
        raise


def place_stub(where, prog, strict=False):
    """In the folder where (a path, or an open folder fd: nothing in it is followed through a link) make its `.exec` the stub
    of prog and its meta.json "mapping" {".exec": <target>} ("Links into the install" in aos-spec/proc/portable), the other
    keys of the meta kept (strict: the meta is only that mapping, for a folder a shut-in proc might have written in). Done
    only for what differs (nothing is written, so a read-only folder with them right is fine). -> True when it wrote.
    OSError when it cannot; ValueError when meta.json is there and is not a JSON object (left as it is)."""
    target = stub_target(prog)
    fd = os.open(where, os.O_RDONLY | os.O_DIRECTORY) if isinstance(where, str) else where
    try:
        did = False
        want = stub_text(target).encode()
        st = None
        try:
            st = os.stat('.exec', dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        if not (st and _stat.S_ISREG(st.st_mode) and st.st_mode & 0o111 == 0o111 and _read_at(fd, '.exec') == want):
            if st and _stat.S_ISDIR(st.st_mode):
                raise IsADirectoryError(21, '.exec is a folder')
            _put_at(fd, '.exec', want, 0o755)
            did = True
        if strict:      # a .aosm there could send the meta somewhere else
            try:
                os.unlink('.aosm', dir_fd=fd)
                did = True
            except FileNotFoundError:
                pass
        try:
            raw = _read_at(fd, 'meta.json')
        except OSError:      # not a regular file (a link, a folder, a pipe): strict puts its own over it
            if not strict:
                raise
            raw = None
        cur = None
        if raw is not None:
            try:
                cur = aos_json.loads(raw.decode('utf-8'))
            except ValueError:
                cur = None
            if not isinstance(cur, dict):
                if not strict:
                    raise ValueError('meta.json is not a JSON object')
                cur = None
        new = {} if strict else dict(cur or {})
        mp = new.get('mapping')
        new['mapping'] = dict(mp if isinstance(mp, dict) and not strict else {}, **{'.exec': target})
        if cur != new:
            _put_at(fd, 'meta.json', (json.dumps(new) + '\n').encode(), 0o644)
            did = True
        return did
    finally:
        if fd is not where:
            os.close(fd)


def file_stub_text(rest, folder=False):
    """The stub that stands in a source folder where a tool or a hook of the install was linked ("Links into the install" in
    aos-spec/proc/portable): runs $AOS_HOME/<rest> with its words. folder: rest is a tool folder (tooldef.json and .exec): the
    word `tooldef` prints that file, anything else runs its .exec (the file form of "Calling a tool" in aos-spec/llm/tooldef)."""
    what = 'the tool folder' if folder else 'the program'
    guard = ': "${AOS_HOME:?is not set: export AOS_HOME=<the aos install> and run again}"\n'
    if not folder:
        return ('#!/bin/sh\n# Runs %s $AOS_HOME/%s of the aos install (aos-spec/proc/portable, "Links into the install").\n%s'
                'exec "$AOS_HOME/%s" "$@"\n') % (what, rest, guard, rest)
    return ('#!/bin/sh\n# Runs %s $AOS_HOME/%s of the aos install (aos-spec/proc/portable, "Links into the install"); '
            '`tooldef` prints its tooldef.json.\n%s[ "$1" = tooldef ] && exec cat "$AOS_HOME/%s/tooldef.json"\n'
            'exec "$AOS_HOME/%s/.exec" "$@"\n') % (what, rest, guard, rest, rest)
