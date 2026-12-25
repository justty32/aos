#!/usr/bin/env python3
# As host.py, but served by the repo's aos_serve (a thread per socket and per call). usage: hostserve.py DIR N <repo>/proto9/lib/base
import os, signal, sys, time
d, n, lib = sys.argv[1], int(sys.argv[2]), sys.argv[3]
sys.path[:0] = [lib, lib + '/req']
import counter, aos_serve
def mk(obj):
    def h(argv, stdin, out):
        rc, text = obj.call(argv, b'')
        out.write(text); return rc
    return h
for i in range(1, n + 1):
    r = '%s/%d' % (d, i)
    aos_serve.serve(r + '/.sock', mk(counter.Obj(r)))
open(d + '/ready', 'w').close()
signal.pause()
