#!/usr/bin/env python3
# fakeep.py: a fake endpoint for the tests of base and base/req: it answers every request with a fixed reply and records what it got.
# Usage: fakeep.py unix PATH REPLY LOG | tcp PATH REPLY LOG ok|silent|bad|closed | fifo DIR REPLY LOG | stale PATH
#   unix: listens on the unix socket PATH. tcp: listens on 127.0.0.1, puts the pointer file PATH (token tok123) in place whole, then
#   answers the token line by the mode (ok: "ok" and goes on like unix; silent: nothing; bad: "no"; closed: closes). fifo: makes DIR/.in
#   and DIR/.out (FIFOs) and serves them. stale: binds PATH and exits at once, leaving a sock nobody answers.
# Per connection it reads the first line and stdin to the end of the input, writes them to LOG (the last request), appends a line to
# LOG.hits, and sends the bytes of the file REPLY as they are. Runs until killed. Exit: 0, 2 for bad usage.
import os, socket, sys

TOKEN = b'tok123'


def serve(c, reply, log):
    buf = b''
    while True:
        d = c.recv(65536)
        if not d:
            break
        buf += d
    with open(log, 'wb') as f:
        f.write(buf)
    with open(log + '.hits', 'a') as f:
        f.write('x\n')
    try:
        c.sendall(open(reply, 'rb').read())
    except OSError:
        pass
    c.close()


def main(a):
    if len(a) < 2:
        sys.exit(2)
    mode, path = a[0], a[1]
    if mode == 'stale':
        s = socket.socket(socket.AF_UNIX); s.bind(path); s.close(); return
    if mode == 'fifo':
        for n in ('.in', '.out'):
            os.mkfifo(os.path.join(path, n))
        while True:
            with open(os.path.join(path, '.in'), 'rb') as f:
                buf = f.read()
            with open(a[3], 'wb') as f:
                f.write(buf)
            with open(a[3] + '.hits', 'a') as f:
                f.write('x\n')
            with open(os.path.join(path, '.out'), 'wb') as f:
                f.write(open(a[2], 'rb').read())
    if len(a) < 4:
        sys.exit(2)
    reply, log = a[2], a[3]
    if mode == 'unix':
        s = socket.socket(socket.AF_UNIX); s.bind(path)
    elif mode == 'tcp' and len(a) == 5:
        s = socket.socket(socket.AF_INET); s.bind(('127.0.0.1', 0))
        tmp = path + '.tmp'
        with open(tmp, 'w') as f:
            f.write(f'tcp 127.0.0.1:{s.getsockname()[1]} {TOKEN.decode()}\n')
        os.rename(tmp, path)
    else:
        sys.exit(2)
    s.listen(8)
    while True:
        c, _ = s.accept()
        if mode == 'tcp':
            line = b''
            while not line.endswith(b'\n'):
                b = c.recv(1)
                if not b:
                    break
                line += b
            how = a[4]
            if line != TOKEN + b'\n' or how == 'closed':
                c.close(); continue
            if how == 'silent':
                continue
            c.sendall(b'ok\n' if how == 'ok' else b'no\n')
            if how != 'ok':
                c.close(); continue
        serve(c, reply, log)


main(sys.argv[1:])
