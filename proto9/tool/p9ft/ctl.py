# ctl.py: the control socket of a running p9ft (<mountpoint>.ctl, next to the mount point, never inside the read-only tree): list, set and remove top folders while mounted.
"""Server: serve(path, tree, log) runs a thread answering one request per connection. Client: call(path,
argv) -> (rc, text). A request is one JSON line ["view", "a=x,b"] / ["unview", "a"] / ["view"]; the reply one JSON
line {"rc": n, "out": "..."}. rc: 0 done, 1 refused (nothing changed), 2 bad words (nothing changed)."""
import json, os, socket, threading

import rules as R


def path_for(mnt):
    return os.path.abspath(mnt).rstrip('/') + '.ctl'


def describe(t):
    out = ''.join(n + ('=' + i if i else '') + '\n' for n, i in t.list_views())
    return out + f'have: {",".join(t.have) or "-"}\nnohave: {",".join(t.nohave) or "-"}\n'


def handle(argv, t):
    nohave = t.nohave
    if argv == ['view']:
        return 0, describe(t)
    if len(argv) != 2 or argv[0] not in ('view', 'unview'):
        return 2, 'error: usage: view | view NAME[=IFACE][,...] | unview NAME[,...]\n'
    if argv[0] == 'view':
        try:
            items = R.parse_views(argv[1])
        except ValueError as e:
            return 2, f'error: {e}\n'
        if len({n for n, _ in items}) != len(items):
            return 2, 'error: view: the same name twice\n'
        if any(i in nohave for _, i in items if i):
            return 1, f'error: view: an interface that is in --nohave ({",".join(nohave)}) would keep nothing\n'
        for n, i in items:
            t.set_view(n, i)
        return 0, describe(t)
    names = argv[1].split(',')
    have_now = [n for n, _ in t.list_views()]
    missing = [n for n in names if n not in have_now]
    if missing:
        return 1, f'error: unview: no top folder named {",".join(missing)} (there are: {",".join(have_now)})\n'
    if not set(have_now) - set(names):
        return 1, 'error: unview: that would take away every top folder; add another first (view NAME)\n'
    for n in names:
        t.drop_view(n)
    return 0, describe(t)


def serve(path, t, log):
    """Bind path (a stale socket nobody answers is replaced; a live one means another p9ft: OSError)."""
    if os.path.lexists(path):
        try:
            rc, _ = call(path, ['view'])
        except OSError:
            rc = None
        if rc is not None:
            raise OSError(f'{path} answers already: another p9ft runs on this mount point')
        os.unlink(path)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(path)
    os.chmod(path, 0o600)
    s.listen(4)

    def loop():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            with c:
                try:
                    c.settimeout(5)
                    buf = b''
                    while not buf.endswith(b'\n'):
                        b = c.recv(65536)
                        if not b:
                            break
                        buf += b
                    argv = json.loads(buf.decode())
                    if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
                        raise ValueError('want a JSON list of strings')
                    rc, out = handle(argv, t)
                    if rc == 0 and argv[0] in ('view', 'unview') and len(argv) == 2:
                        log(f'{argv[0]} {argv[1]}')
                        if argv[0] == 'view':
                            warn_missing(t, [i for _, i in R.parse_views(argv[1]) if i], log)
                except Exception as e:      # a bad request must not stop the server
                    rc, out = 2, f'error: bad request: {type(e).__name__}: {e}\n'
                try:
                    c.sendall(json.dumps({'rc': rc, 'out': out}).encode() + b'\n')
                except OSError:
                    pass

    threading.Thread(target=loop, daemon=True).start()
    return s


def warn_missing(t, names, log):
    """One log line for the interfaces no proc in the tree fits (most likely a typo); nothing is refused."""
    gone = t.missing(names)
    if gone:
        log(f'warning: no proc under {t.root} fits {",".join(gone)} (yet): a folder keeping only {"it" if len(gone) == 1 else "them"} shows nothing')


def stop(s, path):
    """Close the control socket and take its file away (called once at the start of the shutdown and again at the end)."""
    if s is not None:
        s.close()
    try:
        os.unlink(path)
    except OSError:
        pass


def call(path, argv):
    """Send argv to the p9ft at path; (rc, text). OSError when nobody answers there."""
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    c.settimeout(10)
    with c:
        c.connect(path)
        c.sendall(json.dumps(argv).encode() + b'\n')
        buf = b''
        while True:
            b = c.recv(65536)
            if not b:
                break
            buf += b
    r = json.loads(buf.decode())
    return r['rc'], r['out']
