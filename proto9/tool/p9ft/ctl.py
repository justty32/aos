# ctl.py: the control socket of a running p9ft (<mountpoint>.ctl, next to the mount point, never inside the read-only tree): list, set and remove top folders while mounted.
"""Server: serve(path, tree, log) runs a thread answering one request per connection. Client: call(path,
argv) -> (rc, text). A request is one JSON line ["view", "a=x,b"] / ["unview", "a"] / ["view"]; the reply one JSON
line {"rc": n, "out": "...", "conn": the server's FUSE connection number or null}. rc: 0 done, 1 refused (nothing
changed), 2 bad words (nothing changed)."""
import json, os, socket, threading

import mntinfo
import rules as R


def path_for(mnt):
    return os.path.abspath(mnt).rstrip('/') + '.ctl'


def describe(t):
    def one(n, i):
        if t.flat is None:
            return ''
        return ' (the mount point itself)' if n == t.flat else f' (in @-{n})'
    out = ''.join(n + ('=' + i if i else '') + one(n, i) + '\n' for n, i in t.list_views())
    return out + f'have: {",".join(t.have) or "-"}\nnohave: {",".join(t.nohave) or "-"}\n'


def handle(argv, t):
    nohave = t.nohave
    if argv == ['view']:
        return 0, describe(t)
    if len(argv) != 2 or argv[0] not in ('view', 'unview'):
        return 2, 'error: usage: view | view NAME[=SPEC][,...] | unview NAME[,...]\n'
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
    if t.flat is not None:              # mounted with one --view: that one stays, the others are @-NAME
        if t.flat in names:
            return 1, (f'error: unview: {t.flat} is the mount point itself (mounted with one --view) and stays while '
                       f'mounted; to change what it keeps: view {t.flat}=SPEC\n')
        others = [n for n in have_now if n != t.flat]
        missing = [n for n in names if n not in others]
        if missing:
            there = ','.join('@-' + n for n in others) if others else None
            return 1, (f'error: unview: no {",".join("@-" + n for n in missing)} in the mount point '
                       f'({"there are: " + there if there else "there are none"})\n')
        for n in names:
            t.drop_view(n)
        return 0, describe(t)
    missing = [n for n in names if n not in have_now]
    if missing:
        return 1, f'error: unview: no top folder named {",".join(missing)} (there are: {",".join(have_now)})\n'
    if not set(have_now) - set(names):
        return 1, 'error: unview: that would take away every top folder; add another first (view NAME)\n'
    for n in names:
        t.drop_view(n)
    return 0, describe(t)


_bound = {}      # socket -> (st_dev, st_ino) of the file it bound


def serve(path, t, log, conn=None, at=None):
    """Bind path. A socket nobody listens on is replaced; one that answers, or may have a listener, is left alone: OSError.
    conn: this server's connection number, told in every reply; at: the mount point as the mount table writes it. A p9ft
    that answers with a number not now mounted on at was unmounted lazily: its path is taken over."""
    if os.path.lexists(path):
        try:
            theirs = _reply(path, ['view']).get('conn')
        except (ConnectionRefusedError, FileNotFoundError):      # the only two that mean nobody listens
            if os.path.lexists(path):
                os.unlink(path)
        except (OSError, ValueError) as e:      # busy (a full queue, a timeout) or a reply cut short: it may be alive
            raise OSError(f'{path} did not answer ({e}): a busy p9ft may be there, so the socket is left alone; '
                          f'mount again when it is free') from e
        else:
            if theirs is None or at is None or theirs == mntinfo.conn(at):      # no number: an older p9ft
                raise OSError(f'{path} answers already: another p9ft runs on this mount point')
            if os.path.lexists(path):
                os.unlink(path)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    mntinfo.unix_addr(path, s.bind)
    os.chmod(path, 0o600)
    made = os.lstat(path)
    _bound[s] = (made.st_dev, made.st_ino)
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
                            t.warn_missing([i for _, i in R.parse_views(argv[1]) if i])
                except Exception as e:      # a bad request must not stop the server
                    rc, out = 2, f'error: bad request: {type(e).__name__}: {e}\n'
                try:
                    c.sendall(json.dumps({'rc': rc, 'out': out, 'conn': conn}).encode() + b'\n')
                except OSError:
                    pass

    threading.Thread(target=loop, daemon=True).start()
    return s


def stop(s, path):
    """Close the control socket and take its file away, only when it is still the very file s bound (called once at the
    start of the shutdown and again at the end: the second time there is nothing left to do)."""
    if s is None:
        return
    mine = _bound.pop(s, None)
    try:
        now = os.lstat(path)        # before close(): while s is open its inode cannot be given to another file
        if (now.st_dev, now.st_ino) == mine:
            os.unlink(path)
    except OSError:
        pass
    s.close()


def call(path, argv):
    """Send argv to the p9ft at path; (rc, text). OSError when it cannot be reached or does not answer, ValueError when the reply is not whole."""
    r = _reply(path, argv)
    return r['rc'], r['out']


def _reply(path, argv):
    """The whole reply of call(), a dict."""
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    c.settimeout(10)
    with c:
        mntinfo.unix_addr(path, c.connect)
        c.sendall(json.dumps(argv).encode() + b'\n')
        buf = b''
        while True:
            b = c.recv(65536)
            if not b:
                break
            buf += b
    return json.loads(buf.decode())
