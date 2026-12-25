#!/usr/bin/env python3
# More of race.py: a write forced between check and rename, how wide that gap is, ms per write. usage: race2.py DIR (uses DIR/race, deleted after)
import json, os, shutil, statistics, sys, time, hashlib
import counter, race
race.E = sys.argv[1]; race.W = sys.argv[1] + '/race'; W = race.W
print('load', open('/proc/loadavg').read().split()[:3])
for s in ('editor', 'echo', 'ask-ifver', 'ask-getset'):
    race.trial('d', s)
def fresh(cls, mode, pad=0):
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
    o = cls(W, mode); o.mode = mode
    if pad: o.data['pad'] = 'x' * pad
    o.save(); return o
# a person's rename placed exactly between the object's check and its rename, 100 times
for mode, cls in (('b', counter.Obj), ('d', race.Versioned)):
    o = fresh(cls, mode); lost = 0
    for i in range(100):
        def hook():
            o.pre_rename = None
            d = json.load(open(o.path)); d['p%d' % i] = 1
            open(o.path + '.swp', 'w').write(json.dumps(d)); os.rename(o.path + '.swp', o.path)
        o.pre_rename = hook; o.change('count', lambda v: int(v) + 1); o.pre_rename = None
        o.fresh()
        theirs = any('.theirs' in n for n in os.listdir(W))
        lost += ('p%d' % i) not in o.data and not theirs
    print('forced write inside check..rename, mode %s: silently lost %d/100' % (mode, lost))
# how wide the windows are (us)
for pad in (0, 100000):
    for mode, cls in (('b', counter.Obj), ('d', race.Versioned)):
        o = fresh(cls, mode, pad); t = {}
        o.pre_rename = lambda: t.__setitem__('h', time.perf_counter())
        real = os.rename; a = []; b = []
        def ren(x, y):
            real(x, y); t['r'] = time.perf_counter()
        os.rename = ren
        for i in range(500):
            s = time.perf_counter(); o.change('count', lambda v: int(v) + 1)
            a.append((t['r'] - t['h']) * 1e6); b.append((t['r'] - s) * 1e6)
        os.rename = real
        print('pad %6d mode %s: check->rename median %.1f us p99 %.1f | change() start->rename median %.1f us' % (pad, mode, statistics.median(a), sorted(a)[495], statistics.median(b)))
# same size, same inode, written again at once: does (mtime_ns, ino, size) notice?
p = W + '/s.json'; miss = 0
for i in range(5000):
    with open(p, 'w') as f: f.write('A' * 20)
    x = os.stat(p); open(p, 'rb').read()
    with open(p, 'w') as f: f.write('B' * 20)
    y = os.stat(p); miss += (x.st_mtime_ns, x.st_ino, x.st_size) == (y.st_mtime_ns, y.st_ino, y.st_size)
print('stat signature blind to an immediate same-size in-place rewrite: %d/5000' % miss)
# cost per write, in process: 10 batches of 100
for pad in (0, 100000):
    for mode, cls in (('a', counter.Obj), ('b', counter.Obj), ('c', race.Report), ('d', race.Versioned), ('e', counter.Obj)):
        o = fresh(cls, mode if mode != 'c' else 'b', pad)
        if mode == 'c': o.mode = 'c'
        w = []; c = []
        for _ in range(12):
            s, u = time.perf_counter(), time.process_time()
            for _ in range(100): o.change('count', lambda v: int(v) + 1)
            w.append((time.perf_counter() - s) * 10); c.append((time.process_time() - u) * 10)
        print('pad %6d mode %s: ms/write lowest %.4f median %.4f cpu lowest %.4f' % (pad, mode, min(w[2:]), statistics.median(w[2:]), min(c[2:])))
print('load', open('/proc/loadavg').read().split()[:3])
shutil.rmtree(W)
