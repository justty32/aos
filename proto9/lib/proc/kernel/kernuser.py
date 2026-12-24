# kernuser.py: K/kernel/user.json, where whoever set the tree up names the user node and who answers there, and the env a proc gets from it.
# aos-spec/proc/kernel/user.md. Read again before every start; written wrong = the proc is not started. (value, why) as kernenv.
import json, os, stat, unicodedata

FILE = 'user.json'                      # K/kernel/user.json
NODE_ENV, ANSWERS_ENV = 'AOS_USER_KERNEL', 'AOS_USER_ANSWERS'
KEYS = ('node', 'answers', 'procs')     # of the file
ENTRY_KEYS = ('node', 'answers')        # of one entry of "procs"
MAX_BYTES = 64 * 1024                   # a file written by hand; more is not one
ANSWERS_MAX = 100                       # characters of "answers"
NOT_ONE_LINE = ('Cc', 'Cs', 'Zl', 'Zp')  # control, lone surrogate (cannot go into an env), line and paragraph separator


class _Bad(Exception):
    """What is wrong in the file, without its path."""


def _text(where, v):
    if not isinstance(v, str):
        raise _Bad(f'{where}: a string')
    if any(unicodedata.category(c) in NOT_ONE_LINE for c in v):
        raise _Bad(f'{where}: one line with no control characters')
    return v


def _entry(root, d, keys, at):
    """d: the file or one "procs" entry, at: the key path of d with a trailing "." -> {node: absolute, answers} of it."""
    for k in d:
        if k not in keys:
            raise _Bad(f'{at}{json.dumps(k)} is not a key here (the keys: {", ".join(keys)})')
    out = {}
    if 'node' in d:
        where = f'{at}"node"'
        p = _text(where, d['node'])
        if not p or p == '~' or p.startswith('~/'):
            raise _Bad(f'{where}: a path, absolute or relative to the kernel\'s root ("~" is not expanded)')
        out['node'] = os.path.normpath(os.path.join(root, p))
    if 'answers' in d:
        where = f'{at}"answers"'
        w = _text(where, d['answers'])
        if not 1 <= len(w) <= ANSWERS_MAX:
            raise _Bad(f'{where}: 1 to {ANSWERS_MAX} characters')
        out['answers'] = w
    return out


def _parse(root, path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)      # never waits on a fifo
        with os.fdopen(fd, 'rb') as fh:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise _Bad('not a regular file')
            b = fh.read(MAX_BYTES + 1)
    except OSError as x:
        raise _Bad(f'cannot be read ({x.strerror or type(x).__name__})')
    if len(b) > MAX_BYTES:
        raise _Bad(f'more than {MAX_BYTES} bytes')
    try:
        d = json.loads(b.decode('utf-8'))
    except (ValueError, RecursionError) as x:
        raise _Bad(f'not JSON in UTF-8 (line {getattr(x, "lineno", "?")})')
    if not isinstance(d, dict):
        raise _Bad('a JSON object')
    procs = d.get('procs', {})
    if not isinstance(procs, dict):
        raise _Bad('"procs": a JSON object, proc id -> {node, answers}')
    out = _entry(root, {k: v for k, v in d.items() if k != 'procs'}, KEYS, '')
    out['procs'] = {}
    for name, e in procs.items():
        at = f'"procs".{json.dumps(name)}'
        if not isinstance(e, dict):
            raise _Bad(f'{at}: a JSON object (keys: {", ".join(ENTRY_KEYS)})')
        out['procs'][name] = _entry(root, e, ENTRY_KEYS, at + '.')
    return out


def load(root):
    """root: the kernel's root K (absolute). -> ({node?, answers?, procs}, '') with every node absolute, ({procs: {}}, '')
    without the file, or (None, why in English: the file and the key)."""
    path = os.path.join(root, 'kernel', FILE)
    if not os.path.lexists(path):
        return {'procs': {}}, ''
    try:
        return _parse(root, path), ''
    except _Bad as x:
        return None, f'{path}: {x}'


def for_proc(root, proc_id):
    """For one start of proc_id under the kernel at root. -> (env, '') or (None, why as load), where env(base, own) is the
    env the proc gets before the kernel's own names: base = the kernel's env (perhaps filtered by a list), own = its
    --env. AOS_USER_KERNEL: its "procs" entry > own > the file's node > base. AOS_USER_ANSWERS: its entry > the file >
    not set, whatever base or own hold."""
    d, why = load(root)
    if d is None:
        return None, why
    entry = d['procs'].get(proc_id, {})

    def env(base, own):
        out = dict(base)
        if 'node' in d:
            out[NODE_ENV] = d['node']
        out.update(own)
        if 'node' in entry:
            out[NODE_ENV] = entry['node']
        out.pop(ANSWERS_ENV, None)
        w = entry.get('answers', d.get('answers'))
        if w is not None:
            out[ANSWERS_ENV] = w
        return out
    return env, ''


def own_node(root):
    """The file's top "node" alone, for the tools of an agent that is the kernel at root -> (path or None, why as load)."""
    d, why = load(root)
    return (None, why) if d is None else (d.get('node'), '')
