#!/usr/bin/env bash
# p-ns-end.sh checks that a box that ends kills only what was in it, not another box that starts at that moment (no kernel needed).
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init ns-end "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
BW=$(command -v bwrap) || { echo "SKIP ns-end: no bwrap"; echo "$NAME: 0 pass, 0 fail"; exit 0; }
# 320 short boxes, 8 at a time, without a pid namespace: the number of a box's mount namespace is given out again at once
timeout -k 1 200 python3 -I - "$H/lib/proc/ns/ns-run" "$BW" >"$W/out" 2>&1 <<'PY'
import collections, concurrent.futures, subprocess, sys
def box(_):
    p = subprocess.run([sys.executable, sys.argv[1], sys.argv[2], '--dev-bind', '/', '/', '--die-with-parent', '--', '/bin/sh', '-c',
                        'readlink /proc/self/ns/mnt; setsid sleep 60 >/dev/null 2>&1 & echo $!; sleep 0.05; echo ran'],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, start_new_session=True)
    return p.returncode, p.stdout.split()
with concurrent.futures.ThreadPoolExecutor(8) as ex:
    got = list(ex.map(box, range(320)))
bad = [g for g in got if g[0] != 0 or g[1][-1:] != ['ran']]
print('all-ran', 'ok' if not bad else f'{len(bad)} of {len(got)} did not end by themselves: {dict(collections.Counter(g[0] for g in bad))}')
print('numbers-used-again', 'ok' if len({g[1][0] for g in got if g[1]}) < len(got) else 'no: nothing was tested')
def left(pid):
    try:
        with open(f'/proc/{pid}/cmdline', 'rb') as f:
            return f.read() == b'sleep\x0060\0'
    except OSError:
        return False
def pids():
    return [w for g in got for w in g[1] if w.isdigit() and left(w)]
import time
end = time.monotonic() + 10
while pids() and time.monotonic() < end:
    time.sleep(0.1)
print('own-children-gone', 'ok' if not pids() else f'left: {pids()}')
PY
for c in all-ran numbers-used-again own-children-gone; do t "$c" 0 "$c ok" '' eval 'grep "^$c" "$W/out" || tail -3 "$W/out"'; done
finish
