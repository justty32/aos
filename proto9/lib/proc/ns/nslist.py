# nslist.py: the namespace list of aos-spec/proc/ns -- read and check one list file, merge several into one, write the record.
# "The list", "fs: which paths can be seen", "Merging", "Not started when it cannot be done" in aos-spec/proc/ns (main and
# main-detail). Only what the list says; what this machine can do and how it is done is nsbwrap.py. A failure raises
# NsError with English that names the list file and the key (never a value of env: "The explanation gives only keys and
# paths").
import json, os, pwd, re

KEYS = ('fs', 'net', 'ps', 'mem', 'cpu', 'env')
FS_KEYS = ('rest', 'ro', 'rw', 'hide')
RESTS = ('hidden', 'ro', 'open')            # strictest first ("Merging": hidden is strictest, open is loosest)
PLACES = ('sys', 'home')                    # names of places ("Names of places" in the details)
SYS_DIRS = ('/usr', '/etc', '/bin', '/sbin', '/lib', '/lib64')
OWN_DIRS = ('/dev', '/proc', '/sys')        # rest "hidden": given by the cage itself, cannot be listed
ENV_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
MEM_TEXT = re.compile(r'([0-9]+(?:\.[0-9]+)?)([KMG])')
UNITS = {'K': 1 << 10, 'M': 1 << 20, 'G': 1 << 30}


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
    return [p]


def under(p, root):
    return p == root or root == '/' or p.startswith(root + '/')


def mem_bytes(v):
    """mem as written (a positive integer, or "<number>K|M|G") -> bytes, or None when it is not one of those."""
    if isinstance(v, int) and not isinstance(v, bool):
        return v if v > 0 else None
    m = MEM_TEXT.fullmatch(v) if isinstance(v, str) else None
    n = int(float(m.group(1)) * UNITS[m.group(2)]) if m else 0
    return n if n > 0 else None


def cpu_ok(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0


def _path_why(p):
    """Why the path p as written in fs cannot be one, or ''."""
    if not isinstance(p, str) or not p:
        return 'not a path (a string)'
    if p in PLACES:
        return ''
    if not p.startswith('/'):
        return 'not an absolute path, nor sys or home (~ and $NAME are not expanded)'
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
        if k not in KEYS:
            raise NsError(f'{where} is not a key of a list (the keys: {", ".join(KEYS)})')
        if k == 'fs':
            out['fs'] = _check_fs(lp, v)
        elif k == 'net' and v != 'off':
            raise NsError(f'{where}: the only value is "off"')
        elif k == 'ps' and v != 'own':
            raise NsError(f'{where}: the only value is "own"')
        elif k == 'mem' and mem_bytes(v) is None:
            raise NsError(f'{where}: a positive whole number of bytes, or a string such as "512M" or "2G" (K, M, G)')
        elif k == 'cpu' and not cpu_ok(v):
            raise NsError(f'{where}: a number greater than 0 (CPUs\' worth, e.g. 2 or 0.5)')
        elif k == 'env':
            if not isinstance(v, list):
                raise NsError(f'{where}: a JSON array of names')
            for n in v:
                if not isinstance(n, str) or not ENV_NAME.fullmatch(n):
                    raise NsError(f'{where}: an item is not a name (English letters, digits and "_", not starting with a '
                                  'digit)')
            v = list(dict.fromkeys(v))
        if k != 'fs':
            out[k] = v
    return out


def _check_fs(lp, v):
    if not isinstance(v, dict):
        raise NsError(f'{lp}: "fs" is a JSON object (keys: {", ".join(FS_KEYS)})')
    out = {}
    for k, x in v.items():
        where = f'{lp}: "fs"."{k}"'
        if k not in FS_KEYS:
            raise NsError(f'{where} is not a key of fs (the keys: {", ".join(FS_KEYS)})')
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
            if k != 'hide':
                for q in place_paths(p):
                    if not os.path.exists(q):
                        raise NsError(f'{where}: {q} does not exist (a path in ro or rw must exist)')
            ps.append(p)
        out[k] = list(dict.fromkeys(ps))
    return out


def read(lp):
    """The list file lp (an absolute path) read and checked -> the list (check). NsError when it cannot be read or is
    written wrong."""
    try:
        with open(lp, encoding='utf-8') as fh:
            d = json.load(fh)
    except FileNotFoundError:
        raise NsError(f'{lp}: no such file (the list is read again before every start)')
    except (OSError, UnicodeDecodeError) as x:
        raise NsError(f'{lp}: cannot be read ({x.strerror if isinstance(x, OSError) and x.strerror else type(x).__name__})')
    except ValueError as x:
        raise NsError(f'{lp}: not JSON (line {getattr(x, "lineno", "?")})')
    return check(lp, d)


def merge(lists):
    """lists: [(list file, list)] -> (the merged list, origin): "Merging" -- ro, rw, hide and env add up, rest takes the
    strictest, net and ps count if one writes them, mem and cpu the smaller. origin: key ('fs.rw', path) or a top key ->
    the first list file that wrote it (for the English when it cannot be done)."""
    m, origin = {}, {}
    for lp, d in lists:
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
                    for p in fv:
                        origin.setdefault(('fs.' + fk, p), lp)
                    fs[fk] = list(dict.fromkeys(fs.get(fk, []) + fv))
            elif k == 'env':
                m['env'] = list(dict.fromkeys(m.get('env', []) + v))
            elif k == 'mem':
                m['mem'] = min(m.get('mem', v), v, key=mem_bytes)
            elif k == 'cpu':
                m['cpu'] = min(m.get('cpu', v), v)
            else:
                m[k] = v
    return m, origin


def own_dirs_why(m, origin):
    """rest hidden: /dev, /proc, /sys are the cage's own and cannot be listed ("What fs always gives"). -> why, or ''."""
    if m.get('fs', {}).get('rest') != 'hidden':
        return ''
    for k in ('ro', 'rw'):
        for p in m['fs'].get(k, []):
            for q in place_paths(p):
                own = [d for d in OWN_DIRS if under(q, d)]
                if own:
                    return (f'{origin.get(("fs." + k, p), "?")}: "fs"."{k}": {q}: with "rest" "hidden" the cage gives '
                            f'its own {own[0]}; it cannot be listed')
    return ''


def record_text(m):
    """The record X/ns/list.json: the merged list, one JSON object ("The record is at X/ns/list.json")."""
    return json.dumps(m, ensure_ascii=False) + '\n'
