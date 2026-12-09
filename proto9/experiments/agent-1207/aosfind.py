# aosfind.py: base spec call rules 2-5, which way a root is called (from aoslib.py, 12-09) -- long socket paths (unix_addr), self-exec / .sock / .in-.out (method), rule 4's lookup, deep first or shallow from .aosm (resolve).
import json, os, stat

from aosargs import err_text


def unix_addr(path, op):
    """op(addr) for a unix socket path (bind or connect). An AF_UNIX path holds at most 107 bytes, and roots nest
    (K/kernel/procs/<id>/kernel/procs/<id>/...); a longer one goes through /proc/self/fd/<the folder's fd>/<name> (Linux).
    A signal caught while it binds (EINTR: Python does not retry bind) tries again (a SIGTERM to an agent starting up)."""
    while True:
        try:
            return addr_once(path, op)
        except InterruptedError:
            continue


def addr_once(path, op):
    if len(path.encode()) < 100:
        return op(path)
    fd = os.open(os.path.dirname(path) or '.', os.O_RDONLY | os.O_DIRECTORY)
    try:
        return op(f'/proc/self/fd/{fd}/{os.path.basename(path)}')
    finally:
        os.close(fd)


def is_sock(p):
    try:
        return stat.S_ISSOCK(os.stat(p).st_mode)
    except OSError:
        return False


def is_fifo(p):
    try:
        return stat.S_ISFIFO(os.stat(p).st_mode)
    except OSError:
        return False


def is_exe_file(p):
    return os.path.isfile(p) and os.access(p, os.X_OK)


def method(p):
    """How p itself can be called (rules 2, 3, 5): ('exec', path) | ('sock', path) | ('inout', path-prefix) or None.
    Order: self-exec > .sock > .in/.out. N.sock == N/.sock and N.in/N.out == N/.in/N/.out (rule 4). .in/.out count
    only as two FIFOs (our own: what "write .in, read .out" means for a file is left to us, rule 7)."""
    if os.path.isdir(p):
        if is_exe_file(os.path.join(p, '.exec')):
            return ('exec', os.path.join(p, '.exec'))
    elif is_exe_file(p):
        return ('exec', p)
    if os.path.isdir(p) and is_sock(os.path.join(p, '.sock')):
        return ('sock', os.path.join(p, '.sock'))
    if is_sock(p):
        return ('sock', p)
    if is_sock(p + '.sock'):
        return ('sock', p + '.sock')
    if os.path.isdir(p) and is_fifo(os.path.join(p, '.in')) and is_fifo(os.path.join(p, '.out')):
        return ('inout', os.path.join(p, '.'))      # base: base+"in", base+"out"
    if is_fifo(p + '.in') and is_fifo(p + '.out'):
        return ('inout', p + '.')
    return None


def is_plain_file(p):
    """Rule 4, last part: a file that cannot be called (no exec bit, not a socket) is printed."""
    return os.path.isfile(p) and not os.access(p, os.X_OK)


def lookup_mode(root):
    """"deep" (the default since base spec 0.3.0 call rule 4) or "shallow" when ROOT/.aosm (JSON) says {"lookup": "shallow"}
    ("deep" there is the default too; a bad or missing .aosm is the default). Only the given root's .aosm is read."""
    try:
        with open(os.path.join(root, '.aosm'), encoding='utf-8') as fh:
            v = json.load(fh)
        return 'shallow' if isinstance(v, dict) and v.get('lookup') == 'shallow' else 'deep'
    except (OSError, ValueError):
        return 'deep'


def _name_ok(a):
    """Rule 4 (base spec 0.3.0): going down, only plain names: no "/", not starting with "-", not "." or "..", not empty."""
    return bool(a) and '/' not in a and a not in ('.', '..') and not a.startswith('-')


def _there(q):
    """Rule 4: going down stops where nothing is there; N/a.sock, or N/a.in with N/a.out, count as N/a being there."""
    return os.path.lexists(q) or method(q) is not None


def resolve(root, argv):
    """Rule 4 (base spec 0.3.0): (N, a b c) == (N/a, b c). Down only, never up. Deep (the default): walk down argv over
    plain names (_name_ok) while the next one is there, to the deepest N/a/b/c; try from there: callable (rules 2, 3:
    self-exec, .exec, .sock, .in/.out) -> the rest of argv to it; else one level back, and so on, N itself last. A plain
    file (no exec bit, not a socket) counts last: only when nothing on the way is callable and the deepest reached is such
    a file, calling it = printing it; the rest of argv and stdin are ignored. Shallow (N/.aosm "lookup": "shallow"): N
    callable -> all of argv to N; else N/a, and so on (a plain file met on the way is printed). .exec is nothing apart:
    N/a/.exec is N/a called. Returns (kind, target, rest_argv) with kind exec|sock|inout|file, or None."""
    root = os.path.abspath(root)
    if lookup_mode(root) == 'deep':
        chain, p = [(root, 0)], root
        for k, a in enumerate(argv):
            if not os.path.isdir(p) or not _name_ok(a):
                break
            q = os.path.join(p, a)
            if not _there(q):
                break
            p = q
            chain.append((p, k + 1))
        for p, k in reversed(chain):
            m = method(p)
            if m:
                return m[0], m[1], list(argv[k:])
        p, k = chain[-1]
        if is_plain_file(p):
            return 'file', p, list(argv[k:])
        return None
    p = root
    for k in range(len(argv) + 1):
        if k:
            if not os.path.isdir(p) or not _name_ok(argv[k - 1]):
                return None
            p = os.path.join(p, argv[k - 1])
        m = method(p)
        if m:
            return m[0], m[1], list(argv[k:])
        if is_plain_file(p):
            return 'file', p, list(argv[k:])
    return None


def nothing_to_call(root):
    return err_text(f'nothing to call at {root} (looked down only: no executable, .exec, .sock, .in/.out or plain file)')
