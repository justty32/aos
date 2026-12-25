# nslist.py: the namespace list of aos-spec/proc/ns -- read and check one list file, merge several into one, write the record.
# "The list", "fs: which paths can be seen", "Merging", "Not started when it cannot be done" in aos-spec/proc/ns (main and
# main-detail). Only what the list says; what this machine can do and how it is done is nsbwrap.py. A failure raises
# NsError with English that names the list file and the key (never a value of env: "The explanation gives only keys and
# paths").
import json, os, pwd, re, stat, sys

KEYS = ('fs', 'net', 'ps', 'ipc', 'mem', 'cpu', 'env', 'shell')
FS_KEYS = ('rest', 'ro', 'rw', 'hide')
SHELL_KEYS = ('net', 'sock')            # what the command of the shell tool gets besides files (nsinner.py)
RESTS = ('hidden', 'ro', 'open')            # strictest first ("Merging": hidden is strictest, open is loosest)
PLACES = ('sys', 'home')                    # names of places ("Names of places" in the details)
SYS_DIRS = ('/usr', '/etc', '/bin', '/sbin', '/lib', '/lib64')
ENV_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
MEM_TEXT = re.compile(r'([0-9]+(?:\.[0-9]+)?)([KMG])')
UNITS = {'K': 1 << 10, 'M': 1 << 20, 'G': 1 << 30}
MAX_BYTES = 1 << 20      # a list file is not read past this
PATH_MAX = 4095          # bytes of a path (Linux)
CPU_MIN = 0.01           # the smallest cpu a list may give (CPUs' worth): less would not get a proc started in time
DEVICE_RO = 'a read-only mount does not stop writing to a device; list it in "rw"'


class NsError(Exception):
    """The list cannot be done: English naming the list file and the key ("Not started when it cannot be done")."""


def home_dir():
    """`home`: the home folder of the account that runs it ($HOME; the password entry when there is none)."""
    h = os.environ.get('HOME', '')
    return h if h.startswith('/') else pwd.getpwuid(os.getuid()).pw_dir


def place_paths(p):
    """A path as written in a list -> the absolute paths it stands for (sys: those of SYS_DIRS that are there)."""
    if p == 'sys':
        return [d for d in SYS_DIRS if os.path.lexists(d)]
    if p == 'home':
        return [home_dir()]
    if p.startswith('home/'):
        return [os.path.normpath(os.path.join(home_dir(), p[len('home/'):]))]
    return [p]


def under(p, root):
    return p == root or root == '/' or p.startswith(root + '/')


def mem_bytes(v):
    """mem as written (a positive integer, or "<number>K|M|G") -> bytes, or None when it is not one of those."""
    if isinstance(v, int) and not isinstance(v, bool):
        return v if v > 0 else None
    m = MEM_TEXT.fullmatch(v) if isinstance(v, str) else None
    n = float(m.group(1)) * UNITS[m.group(2)] if m else 0
    return int(n) if 1 <= n <= sys.float_info.max else None      # many digits make inf


def cpu_ok(v):
    """A finite number of at least CPU_MIN (nan, inf and an int too big for a float are not)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and CPU_MIN <= v <= sys.float_info.max


def _path_why(p):
    """Why the path p as written in fs cannot be one, or ''."""
    if not isinstance(p, str) or not p:
        return 'not a path (a string)'
    try:
        size = len(p.encode('utf-8'))      # a lone surrogate ("\\ud800" in JSON): no call on the path, no log takes it. json.dumps of p is safe
    except UnicodeEncodeError:
        return 'cannot be written in UTF-8'
    if size > PATH_MAX:      # no such path; following one of many thousand names takes seconds
        return f'longer than {PATH_MAX} bytes'
    if p in PLACES:
        return ''
    if not p.startswith('/') and not p.startswith('home/'):
        return 'not an absolute path, nor sys, home or home/<rest> (~ and $NAME are not expanded)'
    if '..' in p.split('/'):
        return 'has ".." in it'
    if '\0' in p:
        return 'has a NUL in it'
    return ''


def check(lp, d):
    """d: what the list file lp holds (parsed JSON). -> d as a list: NsError when a key or value is not one the spec takes,
    or a path in ro or rw does not exist. Paths are kept as written, normalized ("/a//b/" -> "/a/b")."""
    if not isinstance(d, dict):
        raise NsError(f'{lp}: a list is a JSON object')
    out = {}
    for k, v in d.items():
        where = f'{lp}: "{k}"'
        if k not in KEYS:      # json.dumps: a key may be anything, a lone surrogate too
            raise NsError(f'{lp}: {json.dumps(k)} is not a key of a list (the keys: {", ".join(KEYS)})')
        if k == 'fs':
            out['fs'] = _check_fs(lp, v)
        elif k == 'net' and v != 'off':
            raise NsError(f'{where}: the only value is "off"')
        elif k == 'ps' and v != 'own':
            raise NsError(f'{where}: the only value is "own"')
        elif k == 'ipc' and v not in ('own', 'shared'):
            raise NsError(f'{where}: one of "own", "shared"')
        elif k == 'mem' and mem_bytes(v) is None:
            raise NsError(f'{where}: a positive whole number of bytes, or a string such as "512M" or "2G" (K, M, G)')
        elif k == 'cpu' and not cpu_ok(v):
            raise NsError(f'{where}: a finite number of at least {CPU_MIN} (CPUs\' worth, e.g. 2 or 0.5)')
        elif k == 'env':
            if not isinstance(v, list):
                raise NsError(f'{where}: a JSON array of names')
            for n in v:
                if not isinstance(n, str) or not ENV_NAME.fullmatch(n):
                    raise NsError(f'{where}: an item is not a name (English letters, digits and "_", not starting with a '
                                  'digit)')
            v = list(dict.fromkeys(v))
        elif k == 'shell':
            v = _check_shell(lp, v)
        if k != 'fs':
            out[k] = v
    return out


def _check_shell(lp, v):
    if not isinstance(v, dict):
        raise NsError(f'{lp}: "shell" is a JSON object (keys: {", ".join(SHELL_KEYS)})')
    out = {}
    for k, x in v.items():
        where = f'{lp}: "shell"."{k}"'
        if k not in SHELL_KEYS:
            raise NsError(f'{lp}: "shell".{json.dumps(k)} is not a key of shell (the keys: {", ".join(SHELL_KEYS)})')
        if k == 'net':
            if x not in ('on', 'off'):
                raise NsError(f'{where}: one of "on", "off"')
            out[k] = x
            continue
        if not isinstance(x, list):
            raise NsError(f'{where}: a JSON array of paths')
        for p in x:      # it need not exist: a sock is there only while its owner runs
            why = _path_why(p)
            if why:
                raise NsError(f'{where}: {json.dumps(p) if isinstance(p, str) else "an item"}: {why}')
        out[k] = list(dict.fromkeys(p if p in PLACES else os.path.normpath(p) for p in x))
    return out


def _check_fs(lp, v):
    if not isinstance(v, dict):
        raise NsError(f'{lp}: "fs" is a JSON object (keys: {", ".join(FS_KEYS)})')
    out = {}
    for k, x in v.items():
        where = f'{lp}: "fs"."{k}"'
        if k not in FS_KEYS:
            raise NsError(f'{lp}: "fs".{json.dumps(k)} is not a key of fs (the keys: {", ".join(FS_KEYS)})')
        if k == 'rest':
            if x not in RESTS:
                raise NsError(f'{where}: one of "hidden", "ro", "open"')
            out[k] = x
            continue
        if not isinstance(x, list):
            raise NsError(f'{where}: a JSON array of paths')
        ps = []
        for p in x:
            why = _path_why(p)
            if why:
                raise NsError(f'{where}: {json.dumps(p) if isinstance(p, str) else "an item"}: {why}')
            p = p if p in PLACES else os.path.normpath(p)
            for q in place_paths(p) if k != 'hide' else []:      # a hide of what is not there hides nothing
                if not os.path.exists(q):
                    raise NsError(f'{where}: {q} does not exist (a path in ro or rw must exist)')
            ps.append(p)
        out[k] = list(dict.fromkeys(ps))
    return out


def _once(lp, pairs):
    """object_pairs_hook of the list file lp: NsError when one object writes a key twice."""
    d = {}
    for k, v in pairs:
        if k in d:
            raise NsError(f'{lp}: {json.dumps(k)} is written twice in one object')
        d[k] = v
    return d


def read(lp):
    """The list file lp (an absolute path) read and checked -> the list (check). NsError when it cannot be read or is
    written wrong."""
    try:
        fd = os.open(lp, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)      # never waits on a fifo
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise NsError(f'{lp}: not a regular file')
            with os.fdopen(fd, 'rb', closefd=False) as fh:
                raw = fh.read(MAX_BYTES + 1)
        finally:
            os.close(fd)
        if len(raw) > MAX_BYTES:
            raise NsError(f'{lp}: more than {MAX_BYTES} bytes')
        d = json.loads(raw.decode('utf-8'), object_pairs_hook=lambda pairs: _once(lp, pairs))
    except FileNotFoundError:
        raise NsError(f'{lp}: no such file (the list is read again before every start)')
    except (OSError, UnicodeDecodeError) as x:
        raise NsError(f'{lp}: cannot be read ({x.strerror if isinstance(x, OSError) and x.strerror else type(x).__name__})')
    except ValueError as x:
        raise NsError(f'{lp}: not JSON (line {getattr(x, "lineno", "?")})')
    except RecursionError:
        raise NsError(f'{lp}: not JSON that can be read (nested too deep)')
    return check(lp, d)


def _expanded(paths):
    """Paths as written -> [(path, its real path)] of every path they stand for."""
    return [(q, os.path.realpath(q)) for p in paths for q in place_paths(p)]


def _beaten(q, rq, own, others):
    """True when the entry q (real rq) of a list file loses to a hide: own, the [(path, real)] hidden by the same file (only
    that very path: something named deeper is given back), others, by the other files (that path or anything below)."""
    return any(q == h or rq == rh for h, rh in own) or any(under(q, h) or under(rq, rh) for h, rh in others)


def merge(lists):
    """lists: [(list file, list)] -> (the merged list, origin): "Merging" -- ro, rw, hide and env add up, rest takes the
    strictest, net and ps count if one writes them, ipc is "own" when one file wants it so (also one of rest hidden
    that does not write it), mem and cpu the smaller, shell adds up its socks and its net
    is "off" when one says so. A ro or rw entry beaten by a hide (_beaten) is left out unless another
    file gives the same one unbeaten, so the merged list reads by the rule of one file: the deepest wins, hide wins a tie.
    origin: ('fs.rw', path) or a top key -> the first list file that wrote it (for the
    English when it cannot be done); 'judged' -> {path of ro or rw: the real path it was judged by}; 'beaten' ->
    [(kind, path, real path)] of the entries a hide beat."""
    m, origin = {}, {'judged': {}, 'beaten': []}
    hides = [_expanded(d.get('fs', {}).get('hide', [])) for _, d in lists]
    for i, (lp, d) in enumerate(lists):
        others = [h for j, hs in enumerate(hides) if j != i for h in hs]
        for k, v in d.items():
            origin.setdefault(k, lp)
            if k == 'fs':
                fs = m.setdefault('fs', {})
                v = dict(v, rest=v.get('rest', 'hidden'))      # fs without rest means hidden
                for fk, fv in v.items():
                    origin.setdefault('fs.' + fk, lp)
                    if fk == 'rest':
                        fs['rest'] = min(fs.get('rest', 'open'), fv, key=RESTS.index)
                        continue
                    if fk != 'hide':
                        fv = [p for p in fv if _given(p, fk, hides[i], others, origin)]
                    for p in fv:
                        origin.setdefault(('fs.' + fk, p), lp)
                    fs[fk] = list(dict.fromkeys(fs.get(fk, []) + fv))
            elif k == 'env':
                m['env'] = list(dict.fromkeys(m.get('env', []) + v))
            elif k == 'shell':
                s = m.setdefault('shell', {})
                if 'net' in v:
                    s['net'] = 'off' if 'off' in (v['net'], s.get('net')) else 'on'
                if 'sock' in v:
                    s['sock'] = list(dict.fromkeys(s.get('sock', []) + v['sock']))
            elif k == 'ipc':
                m['ipc'] = 'own' if any(_wants_ipc(x) == 'own' for _, x in lists) else 'shared'
            elif k == 'mem':
                m['mem'] = min(m.get('mem', v), v, key=mem_bytes)
            elif k == 'cpu':
                m['cpu'] = min(m.get('cpu', v), v)
            else:
                m[k] = v
    if m.get('net') == 'off' and m.get('shell', {}).get('net') == 'on':      # the shell gets no more than its agent
        m['shell']['net'] = 'off'
    if m and set(m) <= {'mem', 'cpu'} and any(d == {} for _, d in lists):      # "{}" shuts in: limits beside it keep that
        m['fs'] = {'rest': 'open'}
    return m, origin


def _wants_ipc(d):
    """What one list file says of ipc: as written, else "own" with rest "hidden" (the default with fs), else None."""
    return d.get('ipc', 'own' if d.get('fs', {'rest': 'open'}).get('rest', 'hidden') == 'hidden' else None)


def _given(p, kind, own, others, origin):
    """Whether the entry p (as written in ro or rw) of one file is left in: some path it stands for is not beaten."""
    qs = _expanded([p])
    left = False
    for q, rq in qs:
        origin['judged'][q] = rq
        if _beaten(q, rq, own, others):
            origin['beaten'].append((kind, q, rq))
        else:
            left = True
    return left or not qs


def is_device(p):
    try:
        m = os.stat(p).st_mode
    except OSError:
        return False
    return stat.S_ISCHR(m) or stat.S_ISBLK(m)


def _own_why(kind, q, r):
    """rest hidden: why the listed path q (real r) cannot be given because of /dev, /proc, /sys ("What fs always gives"), or
    ''. Judged by the path as written and by where it leads."""
    for d in ('/proc', '/sys'):
        if under(q, d) or under(r, d):
            return f'with "rest" "hidden" the cage gives its own {d}; it cannot be listed'
    if not (under(q, '/dev') or under(r, '/dev')):
        return ''
    cannot = 'with "rest" "hidden" the cage gives its own /dev; '
    if _terminal(q, r):
        return cannot + 'it has terminals of its own, so /dev/pts and /dev/ptmx cannot be listed'
    if '/dev' in (q, r):
        return cannot + '/dev itself cannot be listed; name the devices in it one by one'
    if os.path.isdir(r):
        return cannot + 'a folder under /dev cannot be listed; name the devices in it one by one'
    if not (under(r, '/dev') and is_device(r)):
        return cannot + 'not a device: of /dev only a device, named by itself, can be listed'
    return DEVICE_RO if kind == 'ro' else ''


def _terminal(q, r):
    return any(under(x, '/dev/pts') or x == '/dev/ptmx' for x in (q, r))


def own_dirs_why(m, origin):
    """What cannot be listed because the cage gives its own: rest hidden or ro, /tmp itself, /dev/pts and /dev/ptmx; rest
    hidden, /dev, /proc and /sys except a single device in rw. And for every rest a device named in ro, which a read-only mount
    would not protect. -> why, or ''."""
    fs = m.get('fs')
    if fs is None:
        return ''
    rest = fs.get('rest', 'hidden')
    tmp = os.path.realpath('/tmp')
    for k in ('ro', 'rw'):
        for p in fs.get(k, []):
            for q, r in _expanded([p]):
                why = ''
                if rest != 'open' and (q == '/tmp' or r == tmp):
                    why = (f'with "rest" "{rest}" /tmp inside is the proc\'s own temp folder, empty at each start, so the outside /tmp '
                           'cannot be listed; list a path below it')
                elif rest == 'hidden':
                    why = _own_why(k, q, r)
                elif rest == 'ro' and _terminal(q, r):
                    why = 'with "rest" "ro" the cage gives its own /dev; it has terminals of its own, so /dev/pts and /dev/ptmx cannot be listed'
                if not why and k == 'ro' and under(r, '/dev') and is_device(r):
                    why = DEVICE_RO
                if why:
                    return f'{origin.get(("fs." + k, p), "?")}: "fs"."{k}": {q}: {why}'
    return ''


def record_text(m):
    """The record X/ns/list.json: the merged list, one JSON object ("The record is at X/ns/list.json")."""
    return json.dumps(m, ensure_ascii=False) + '\n'
