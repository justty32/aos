#!/usr/bin/env python3
"""box-srv.py: the server of ns-box without a kernel: a logging .sock for each NAME=DIR, .in/.out pipes for each NAME~DIR (log.NAME in the work folder), a TCP port as Q."""
import os, socket, sys, threading
sys.path.insert(0, sys.argv[1] + '/lib/base')
import aos_path  # noqa: F401
from aos_serve import serve
from aos_wire import frame, trailer
w = sys.argv[2]
def note(n, s):
    with open(w + '/log.' + n, 'a') as fh:
        fh.write(s + '\n')
def handler(n):
    def run(argv, stdin, out):
        note(n, ' '.join(argv))
        out.write('%s got %s\n' % (n, ' '.join(argv)))
        return 0
    return run
def pipes(n, d):
    while True:
        with open(d + '/.in', 'rb') as fh:
            line = fh.read().split(b'\n')[0].decode('utf-8', 'replace')
        note(n, line)
        with open(d + '/.out', 'wb') as fh:
            fh.write(frame(b'o', ('%s got %s\n' % (n, line)).encode()) + trailer(0))
for a in sys.argv[3:]:
    if '~' in a:
        n, d = a.split('~', 1)
        os.mkfifo(d + '/.in')
        os.mkfifo(d + '/.out')
        threading.Thread(target=pipes, args=(n, d), daemon=True).start()
    else:
        n, d = a.split('=', 1)
        serve(d + '/.sock', handler(n))
t = socket.socket()      # where a forged pointer file leads: a connection counts as reaching Q
t.bind(('127.0.0.1', 0))
t.listen(5)
with open(w + '/port', 'w') as fh:
    fh.write(str(t.getsockname()[1]))
while True:
    c, _ = t.accept()
    note('Q', 'tcp')
    c.close()
