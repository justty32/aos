#!/usr/bin/env python3
"""inowatch.py --mode write|read --seconds N --out LOG [--flat DIR]... DIR...
Recursive inotify watcher via ctypes. Each event = one TSV line: t_monotonic  t_wall  MASKNAMES  cookie  path.
--flat DIR: watch only that dir (not recursive), e.g. /tmp. Stops after N seconds or when file STOPFILE exists (--stop)."""
import ctypes, ctypes.util, os, struct, sys, time, select, argparse
libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
M = dict(ACCESS=0x1, MODIFY=0x2, ATTRIB=0x4, CLOSE_WRITE=0x8, CLOSE_NOWRITE=0x10, OPEN=0x20,
         MOVED_FROM=0x40, MOVED_TO=0x80, CREATE=0x100, DELETE=0x200, DELETE_SELF=0x400, MOVE_SELF=0x800,
         Q_OVERFLOW=0x4000, IGNORED=0x8000, ISDIR=0x40000000)
WRITE = M['CREATE']|M['MODIFY']|M['CLOSE_WRITE']|M['MOVED_FROM']|M['MOVED_TO']|M['DELETE']|M['ATTRIB']|M['DELETE_SELF']|M['MOVE_SELF']
READ = M['OPEN']|M['ACCESS']|M['CLOSE_NOWRITE']|M['CREATE']|M['MOVED_TO']
def names(mask): return "|".join(k for k, v in M.items() if mask & v)
ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="write"); ap.add_argument("--seconds", type=float, default=30)
ap.add_argument("--out", required=True); ap.add_argument("--flat", action="append", default=[])
ap.add_argument("--stop", default=None); ap.add_argument("dirs", nargs="*")
a = ap.parse_args()
mask = WRITE if a.mode == "write" else READ
fd = libc.inotify_init1(0o4000)  # IN_NONBLOCK
wd2path = {}
def add(path, recursive=True):
    w = libc.inotify_add_watch(fd, os.fsencode(path), mask)
    if w < 0: return
    wd2path[w] = path
    if recursive:
        try:
            for e in os.scandir(path):
                if e.is_dir(follow_symlinks=False): add(e.path)
        except OSError: pass
for d in a.dirs: add(os.path.abspath(d))
for d in a.flat: add(os.path.abspath(d), recursive=False)
flat = set(os.path.abspath(d) for d in a.flat)
out = open(a.out, "w", buffering=1)
out.write("# watching %d dirs mode=%s start_wall=%.3f\n" % (len(wd2path), a.mode, time.time()))
t0 = time.monotonic(); end = t0 + a.seconds
poll = select.poll(); poll.register(fd, select.POLLIN)
while time.monotonic() < end:
    if a.stop and os.path.exists(a.stop): break
    if not poll.poll(200): continue
    try: buf = os.read(fd, 1 << 20)
    except BlockingIOError: continue
    i = 0; now = time.monotonic(); wall = time.time()
    while i < len(buf):
        wd, m, cookie, ln = struct.unpack_from("iIII", buf, i)
        name = buf[i+16:i+16+ln].rstrip(b"\0").decode(errors="replace"); i += 16 + ln
        base = wd2path.get(wd, "?wd%d" % wd)
        p = os.path.join(base, name) if name else base
        if p == os.path.abspath(a.out): continue
        out.write("%.4f\t%.4f\t%s\t%d\t%s\n" % (now - t0, wall, names(m), cookie, p))
        if (m & M['ISDIR']) and (m & (M['CREATE']|M['MOVED_TO'])) and base not in flat: add(p)
out.write("# end %.3f\n" % (time.monotonic() - t0)); out.close()
