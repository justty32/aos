#!/usr/bin/env python3
# N counters in one process, one loop. usage: host.py DIR N (make DIR/1 .. DIR/N first; each gets its own .sock); DIR/ready says it is up
import os, selectors, signal, sys
import counter
d, n = sys.argv[1], int(sys.argv[2])
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
sel = selectors.DefaultSelector()
for i in range(1, n + 1):
    r = '%s/%d' % (d, i)
    sel.register(counter.listen(r + '/.sock'), selectors.EVENT_READ, counter.Obj(r))
open(d + '/ready', 'w').close()
while True:
    for k, _ in sel.select():
        if counter.answer(k.fileobj.accept()[0], k.data):
            sel.unregister(k.fileobj); k.fileobj.close(); os.unlink(k.data.root + '/.sock')
