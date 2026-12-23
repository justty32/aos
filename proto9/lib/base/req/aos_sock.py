# aos_sock: the two kinds of sock a caller connects to ("sock" in aos-spec/base/req): a unix socket, or a pointer file ("tcp 127.0.0.1:<port> <token>": send the token line, read "ok").
import os
import re
import socket
import stat

import aos_box

POINTER = re.compile(rb'tcp 127\.0\.0\.1:([0-9]{1,5}) (\S+)\n?')
UNIX_WAIT = 5      # seconds for connect() to a unix socket (a refused one fails at once)
TCP_WAIT = 1       # "cannot connect": a killed side's old port may never refuse; wait at most 1 s


class NotOk(Exception):
    """A pointer file's port did not say "ok" to the token: the caller's "incomplete reply" (125), not "cannot connect"."""


class NoAnswer(NotOk):
    """Someone took the connection at a pointer file's port and said nothing in time: most likely the agent itself, busy."""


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


def is_unix_sock(p):
    try:
        return stat.S_ISSOCK(os.stat(p).st_mode)
    except OSError:
        return False


def pointer(p):
    """(port, token) when p is a plain file holding just the pointer line, else None (a plain file on a sock's name
    with anything else in it is no sock). Only plain files are opened: a FIFO is never read here."""
    try:
        if not stat.S_ISREG(os.stat(p).st_mode):
            return None
        with open(p, 'rb') as f:
            b = f.read(512)
    except OSError:
        return None
    m = POINTER.fullmatch(b)
    if not m or not 0 < int(m.group(1)) < 65536:
        return None
    return int(m.group(1)), m.group(2)


def is_sock(p):
    """A sock of either kind: a unix socket, or a pointer file."""
    return is_unix_sock(p) or pointer(p) is not None


def connect(path):
    """A socket connected to the sock at path (for a pointer file: the token sent, "ok" read). Blocking, no timeout
    left on it. Raises OSError (the caller's "cannot connect"), also when path is no sock (any more), and in a shut-in
    instance when it is not a socket of that instance (aos_box.sock_fd); NotOk (125)."""
    fd = aos_box.sock_fd(path)
    if fd is None:
        return _connect(path, path)
    try:
        return _connect('/proc/self/fd/%d' % fd, path)
    finally:
        os.close(fd)


def _connect(path, name):
    unix = is_unix_sock(path)
    ptr = None if unix else pointer(path)
    if not unix and ptr is None:
        raise OSError(f'{name} is no longer a sock')
    if ptr is None:
        c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        c.settimeout(UNIX_WAIT)
    else:
        c = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        c.settimeout(TCP_WAIT)
    try:
        if ptr is None:
            unix_addr(path, c.connect)
        else:
            c.connect(('127.0.0.1', ptr[0]))
    except socket.timeout:
        c.close()
        raise OSError(f'no answer within {TCP_WAIT if ptr else UNIX_WAIT} s')
    except OSError:
        c.close()
        raise
    if ptr is not None:
        _hello(c, ptr[1])
    c.settimeout(None)
    return c


def _hello(c, token):
    """After connecting through a pointer file: send the token line, then one line "ok" must come back within TCP_WAIT
    ("sock" in aos-spec/base/req); no time limit after that. Anything else, or nothing: NotOk (the caller's 125: a
    reused port, or a wrong token, which the other side answers by closing). Read a byte at a time: no frame is eaten."""
    got = b''
    try:
        c.settimeout(TCP_WAIT)
        c.sendall(token + b'\n')
        while not got.endswith(b'\n') and len(got) < 8:
            b = c.recv(1)
            if not b:
                break
            got += b
    except socket.timeout as e:
        c.close()
        raise NoAnswer(f'no "ok" within {TCP_WAIT} s after the token ({e})')
    except OSError as e:
        c.close()
        raise NotOk(f'no "ok" within {TCP_WAIT} s after the token ({e})')
    if got != b'ok\n':
        c.close()
        raise NotOk(f'it answered the token with {got!r}, not "ok"' if got else 'it closed without saying "ok" to the token')
