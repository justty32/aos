#!/usr/bin/env python3
# cmd-ep.py: more fake endpoints for the tests of base/cmd (those that req/test/fakeep.py does not serve): a gated reply, an early close, a hold, FIFO pairs at any names.
# Usage: cmd-ep.py gate PATH GATE | early PATH | hold PATH | fifos IN OUT REPLY LOG. Runs until killed. Exit 2 for bad usage.
#   gate: unix socket PATH; reads the request to its end, sends "o 2\nab" and "e 2\ncd" at once, waits until the file GATE exists (at most 8 s), then sends "x 3\n".
#   early: unix socket PATH; sends "o 2\nokx 0\n" and closes without reading the request. hold: unix socket PATH; accepts, reads nothing, says nothing (20 s).
#   fifos: makes the FIFOs IN and OUT; per request reads IN to its end, writes it to LOG, appends a line to LOG.hits, writes the bytes of the file REPLY to OUT.
import os, socket, sys, time


def listen(path):
    s = socket.socket(socket.AF_UNIX); s.bind(path); s.listen(8)
    return s


def main(a):
    if len(a) < 2:
        sys.exit(2)
    mode = a[0]
    if mode == 'fifos' and len(a) == 5:
        for p in a[1:3]:
            os.mkfifo(p)
        while True:
            with open(a[1], 'rb') as f:
                buf = f.read()
            with open(a[4], 'wb') as f:
                f.write(buf)
            with open(a[4] + '.hits', 'a') as f:
                f.write('x\n')
            with open(a[2], 'wb') as f:
                f.write(open(a[3], 'rb').read())
    if mode not in ('gate', 'early', 'hold') or (mode == 'gate' and len(a) != 3):
        sys.exit(2)
    s = listen(a[1])
    while True:
        c, _ = s.accept()
        if mode == 'early':
            c.sendall(b'o 2\nokx 0\n'); c.close(); continue
        if mode == 'hold':
            time.sleep(20); continue
        while c.recv(65536):
            pass
        c.sendall(b'o 2\nab'); c.sendall(b'e 2\ncd')
        for _ in range(160):
            if os.path.exists(a[2]):
                break
            time.sleep(0.05)
        try:
            c.sendall(b'x 3\n')
        except OSError:
            pass
        c.close()


main(sys.argv[1:])
