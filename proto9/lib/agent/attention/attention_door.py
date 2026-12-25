# attention_door.py: a door per asker: a socket that takes only the asking calls, for one root, and the record of the doors.
# "A door per asker" in aos-spec/agent/attention/as-attention. U/attention/doors.json is the record (the authority);
# U/attention/door/<name>/.sock is made from it at every serve. The folder is never deleted and made again on a restart: a
# namespace list binds it. Only the socket goes when the node stops or attention is taken off. No link is ever followed.
import hashlib
import io
import json
import os
import re
import time

import aos_file
import aos_lib as L
from attention_help import HELP

VERBS = ('ask', 'notify', 'check', 'listen', 'status', 'rm', 'help')
NAME_RE = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}')
BODY_MAX = 256 << 10
LINE_MAX = 64 << 10
WAIT, CONNS = 10, 32      # seconds for a whole request; calls at once on one door
LISTEN_MAX = 3600      # seconds one call may wait for an answer: a caller that went away gives its place back
SAY_EVERY = 60      # a refused verb is logged at most once in this many s, per door and verb
USAGE = 'usage: attention door add --from <root> [--name N] | ls | rm <name>'


def norm(p):
    """An absolute path with "..", "." and double slashes taken out (normpath alone keeps a leading "//")."""
    return os.path.normpath('/' + p.lstrip('/'))


def below(path, root):
    """path is root or under it, by name: "/a/bc" is not below "/a/b"."""
    p = norm(path)
    return p == root or p.startswith(root.rstrip('/') + '/')


def identity(door, what, frm, origin):
    """Who a call through door = (R, name, path) is from -> (from, origin): the account is always R."""
    root = door[0]
    if frm is None:
        frm = root
    if not frm.startswith('/') or not below(frm, root):
        raise L.UsageError(f'attention {what}: this door asks as {root}; --from {L.one_line(frm, 200)!r} is not that root or below it; nothing taken')
    if origin is not None and (not origin.startswith('/') or norm(origin) != root):
        raise L.UsageError(f'attention {what}: this door asks as {root}; --origin may only be that root; nothing taken')
    return norm(frm), root if norm(frm) != root or origin is not None else None


def owns(door, it):
    frm = it.get('from')
    return isinstance(frm, str) and frm.startswith('/') and below(frm, door[0])


def letter_to(A, it):
    """Where a letter about item it goes: its --from. One that came through a door goes no further than what the door asks
    as: when a link (the asker can make one there) leads out of that root, the letter goes to the root itself."""
    root = it.get('origin') or it['from']
    if not it.get('door') or it['from'] == root:
        return it['from']
    top = os.path.realpath(root)
    return it['from'] if os.path.realpath(it['from']) == top + it['from'][len(root):] else root


class Buf:
    """What a call through a door prints, sent only when A's lock is free again: a caller may be slow to read it."""

    def __init__(self):
        self.parts = []

    def write(self, s):
        self.parts.append(s)


def record_file(folder):
    return os.path.join(folder, 'doors.json')


def read(folder):
    """-> {name: {"from": R, "made": ts}}; no file: {}. Raises ValueError or OSError when it is there and cannot be used."""
    try:
        with open(record_file(folder), encoding='utf-8') as fh:
            doors = json.load(fh)
    except FileNotFoundError:
        return {}
    if not (isinstance(doors, dict) and all(NAME_RE.fullmatch(n) and isinstance(r, dict) and isinstance(r.get('from'), str)
                                            and r['from'].startswith('/') for n, r in doors.items())):
        raise ValueError(f'{record_file(folder)} is not {{name: {{"from": root}}}}')
    return doors


def write(folder, doors):
    aos_file.write_file(record_file(folder), json.dumps(doors, ensure_ascii=False, indent=1) + '\n')


def path_of(folder, name):
    return os.path.join(folder, 'door', name)


def real_folder(path):
    """Make the folder path when nothing is there; a link or anything else there is refused, never followed."""
    try:
        os.mkdir(path)
        return True
    except FileExistsError:
        if os.path.islink(path) or not os.path.isdir(path):
            raise OSError(f'{path} is a link or not a folder; it is not followed: take it away first') from None
        return False


def open_one(A, name):
    """Serve the door name, once -> True when its folder was made now. Raises OSError."""
    if name in A.doors:
        return False
    real_folder(os.path.join(A.folder, 'door'))
    path = path_of(A.folder, name)
    made = real_folder(path)
    limits = L.SockLimits(line_max=LINE_MAX, wait=WAIT, conns=CONNS, body_max=BODY_MAX + 1, whole=True)
    try:
        srv = L.serve(os.path.join(path, '.sock'), lambda argv, stdin, out: handle(A, name, argv, stdin, out), 'agent', limits)
    except OSError:
        if made:
            os.rmdir(path)
        raise
    A.doors[name] = srv
    A.host.a.srvs.append(srv)
    return made


def close_one(A, name):
    srv = A.doors.pop(name, None)
    if srv is None:
        return
    if srv in A.host.a.srvs:
        A.host.a.srvs.remove(srv)
    L.stop_serving(srv)


def open_all(A):
    """At every serve (start, ext add): each recorded door. One that cannot be made is logged and the rest go on."""
    with A.cv:
        try:
            doors = read(A.folder)
        except (OSError, ValueError) as e:
            A.log(f'no door is served: {e}')
            return
        for name in doors:
            try:
                open_one(A, name)
            except OSError as e:
                A.log(f'door {name} is not served: {e}')


def untold(A):
    """The expired items of doors whose letter was still to go when the node stopped (Attention.tell_later)."""
    with A.cv:
        for it in A.store.all():
            if it.get('untold') and it['state'] == 'expired':
                A.tell_later(it)


def close_all(A):
    with A.cv:
        for name in list(A.doors):
            close_one(A, name)


def still(A, door):
    """Under A's lock: whether door = (R, name, path) of a call is still served, and still asks as R."""
    try:
        rec = read(A.folder).get(door[1])
    except (OSError, ValueError):
        return False
    return rec is not None and door[1] in A.doors and norm(rec['from']) == door[0]


def handle(A, name, argv, stdin, out):
    """One call that came through the door name. stdin is read whole here, before A's lock is taken."""
    try:
        rec = read(A.folder).get(name)
    except (OSError, ValueError):
        rec = None
    if rec is None or A.closed:
        out.write(L.err_text('this door is closed; nothing done'))
        return 2
    words = argv[1:] if argv[:1] == ['attention'] else argv
    w = words[0] if words else ''
    if w not in VERBS:
        known = w if any(row.split(' ')[0] == w for row, _ in HELP) else '(an unknown word)'
        if time.monotonic() - A.door_said.get((name, known), -SAY_EVERY) >= SAY_EVERY:
            A.door_said[name, known] = time.monotonic()
            A.log(f'door {name}: refused {known}')
        out.write(L.err_text(f'this door takes only {", ".join(VERBS)} (everything else is for the node\'s own socket); nothing done'))
        return 2
    if any('\ud800' <= c <= '\udfff' for x in words for c in x):
        out.write(L.err_text('a word holds half a character (a lone surrogate); nothing taken'))
        return 2
    try:
        data = stdin.read() if w in ('ask', 'notify', 'check') and stdin is not None else b''
    except L.CutOff:
        if not (A.closed or name not in A.doors):      # the door is still there: the node is stopping
            raise
        out.write(L.err_text('this door is closed; nothing done'))      # taken off (door rm, ext rm) while the input was coming
        return 2
    if len(data) > BODY_MAX:
        out.write(L.err_text(f'the input is larger than {BODY_MAX} bytes; nothing taken'))
        return 2
    buf = Buf()
    try:
        return A.call(words, io.BytesIO(data), buf, door=(norm(rec['from']), name, path_of(A.folder, name)))
    finally:
        A.host.a.save()      # one that does not go through is the node's to say (its status and log): what was asked is taken all the same
        out.write(''.join(buf.parts))


def default_name(root):
    base = re.sub(r'[^A-Za-z0-9_.-]', '_', os.path.basename(root))[:55] or 'node'
    if not NAME_RE.fullmatch(base):
        base = '_' + base
    return f'{base}-{hashlib.sha256(root.encode("utf-8", "surrogateescape")).hexdigest()[:8]}'


def call(A, argv, stdin, out):
    """attention door add|ls|rm, from the node's full socket."""
    p = L.AP('attention door')
    p.add_argument('what', choices=('add', 'ls', 'rm'))
    p.add_argument('--from', dest='frm')
    p.add_argument('--name')
    p.add_argument('rest', nargs='*')
    a = p.parse_args(argv)
    if a.what == 'add':
        if a.rest or not a.frm or not a.frm.startswith('/') or not a.frm.isprintable():
            raise L.UsageError(f'{USAGE}   (--from: an absolute root, one line)')
    elif a.frm is not None or a.name is not None or len(a.rest) != (a.what == 'rm'):
        raise L.UsageError(USAGE)
    try:
        doors = read(A.folder)
        if a.what == 'ls':
            out.write(''.join(f'{n}\t{r["from"]}\t{path_of(A.folder, n)}\n' for n, r in sorted(doors.items())))
            return 0
        return add(A, doors, norm(a.frm), a.name, out) if a.what == 'add' else remove(A, doors, a.rest[0], out)
    except (OSError, ValueError) as e:
        out.write(L.err_text(f'attention door {a.what}: {e}; nothing done'))
        return 1


def add(A, doors, root, name, out):
    name = default_name(root) if name is None else name
    if not NAME_RE.fullmatch(name):
        raise L.UsageError('attention door add: --name is 1 to 64 of letters, digits, "_", ".", "-", not starting with "." or "-"')
    if A.closed:      # attention was taken off, or the node is stopping, while this call waited for the lock
        raise OSError('attention is stopping')
    old, served = doors.get(name), name in A.doors
    made = open_one(A, name)
    if old is None or old['from'] != root:
        try:
            write(A.folder, dict(doors, **{name: {'from': root, 'made': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}}))
        except OSError:
            if not served:
                close_one(A, name)
                if made:
                    os.rmdir(path_of(A.folder, name))
            raise
        A.log(f'door {name}: asks as {root}')
    if old is not None and old['from'] != root:
        out.write(f'door {name} asked as {old["from"]}; it asks as {root} now\n')
    out.write(path_of(A.folder, name) + '\n')
    return 0


def remove(A, doors, name, out):
    if name not in doors:
        out.write(L.err_text(f'attention door rm: no door {L.one_line(name, 80)} (attention door ls lists them); nothing done'))
        return 1
    for p in (os.path.join(A.folder, 'door'), path_of(A.folder, name)):
        if os.path.islink(p):
            raise OSError(f'{p} is a link; it is not followed: take it away first')
    close_one(A, name)
    write(A.folder, {n: r for n, r in doors.items() if n != name})
    try:
        os.rmdir(path_of(A.folder, name))
    except FileNotFoundError:
        pass
    except OSError as e:
        out.write(f'door {name}: its folder is left ({e.strerror})\n')
    A.log(f'door {name}: removed')
    return 0
