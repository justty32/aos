#!/usr/bin/env bash
# p-stop-left.sh checks that a connection just closed cannot break stopping, so a stopping kernel leaves nothing it ran alive.
# Part a: lib/base/req/aos_serve.py alone. Part b: r / nk (kernel) / in, stopped five times while short calls keep coming.
# Part c: a kernel and an agent (ext kernel) whose stop_serving_all always fails still stop what they run. Part d: aos-shutdown after
# the top kernel was killed names what is left and does not say "down"; the next boot takes it back, nothing twice.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init stop-left "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W"
R=$W/r; NK=$R/kernel/procs/nk
hp=(); seen=()
mine() { [[ $1 =~ ^[1-9][0-9]*$ ]] && [ "$1" -gt 1 ] && { cat "/proc/$1/cmdline" "/proc/$1/environ" | tr '\0' '\n' | grep -Fq -- "$R"; } 2>/dev/null; }
alive() { kill -0 "$1" 2>/dev/null && [ "$(awk '{print $3}' "/proc/$1/stat" 2>/dev/null)" != Z ]; }
hush() { rm -f "$W/hammer"; [ ${#hp[@]} = 0 ] || wait "${hp[@]}"; hp=(); }
cleanup() { local p; hush; timeout 30 aos-shutdown "$R" >/dev/null 2>&1; for p in "${seen[@]}"; do mine "$p" && kill -KILL "$p"; done; true; }
trap cleanup EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }

# part a
timeout -k 1 30 python3 -I - "$H" "$W" >"$W/a.out" 2>&1 <<'PY'
import os, socket, sys, threading, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(sys.argv[1], 'lib', 'base'))
import aos_path, aos_serve
os.chdir(sys.argv[2])

def client(path):
    c = socket.socket(socket.AF_UNIX); c.settimeout(10); c.connect(path); c.sendall(b'x\n')
    return c

def until(f):
    end = time.monotonic() + 5
    while not f() and time.monotonic() < end:
        time.sleep(0.01)
    return f()

ended = threading.Event()
def waits(argv, stdin, out):
    stdin.readline()
    ended.set()
    return 0
s = aos_serve.serve('a.sock', waits)
a, b = socket.socketpair()
s.conns[a] = aos_serve._Raw(a)      # first in the list: the live one comes after it
a.close()
live = client('a.sock')
until(lambda: len(s.conns) == 2)
try:
    aos_serve.stop_serving_all([s], 0.1)
    print('closed-conn-stop ok')
except Exception as e:
    print('closed-conn-stop', type(e).__name__, e)
print('live-conn-ended', 'ok' if ended.wait(3) else 'no')

early = []      # connections closed while still in srv.conns
s2 = aos_serve.serve('b.sock', lambda argv, stdin, out: 0)
close = socket.socket.close
def watched(c):
    if c in s2.conns:
        early.append(c)
    close(c)
socket.socket.close = watched
for _ in range(20):
    c = client('b.sock')
    while c.recv(4096):
        pass
    c.close()
until(lambda: s2.busy == 0)
print('out-before-close', 'ok' if not early and s2.busy == 0 else f'{len(early)} closed while listed, busy {s2.busy}')
PY
for c in closed-conn-stop live-conn-ended out-before-close; do eq "$c" "$c ok" "$(grep "^$c" "$W/a.out" || tail -3 "$W/a.out")"; done

# part b
pids() { timeout 30 aos req "$1" kernel ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    p = json.loads(l).get("pid")
    if p: print(p)'; }
running() { [ "$(pids "$1" | wc -l)" = "$2" ]; }
printf '#!/bin/sh\nexec sleep 1000\n' >"$W/plain"; chmod +x "$W/plain"
for n in 1 2 3 4 5; do
  out=$(timeout 60 aos-boot "$R" 2>&1) || die "boot-$n" "$out"
  if [ $n = 1 ]; then
    out=$(timeout 30 aos req "$R" kernel exec --name nk "$H/src/kernel" 2>&1) || die nk "$out"
    upto 20 test -S "$NK/kernel/.sock" || die nk-up "$(ls -la "$NK")"
    out=$(timeout 30 aos req "$NK" kernel exec --name in "$W/plain" 2>&1) || die in "$out"
  fi
  upto 20 running "$R" 1 && upto 20 running "$NK" 1 || die "up-$n" "$(timeout 30 aos req "$R" kernel ls 2>&1)"
  p=($(cat "$R/kernel/pid") $(pids "$R") $(pids "$NK"))
  [ ${#p[@]} = 3 ] || die "pids-$n" "${p[*]}"
  for x in "${p[@]}"; do mine "$x" || die not-ours "pid [$x]"; seen+=("$x"); done
  : >"$W/hammer"
  for i in 1 2 3 4; do
    ( end=$((SECONDS+60)); while [ -e "$W/hammer" ] && [ $SECONDS -lt $end ]; do timeout 5 aos req "$R" state >/dev/null 2>&1; done ) &
    hp+=($!)
  done
  sleep 0.5
  out=$(timeout 60 aos-shutdown "$R" 2>&1); rc=$?
  hush
  left=; for x in "${p[@]}"; do ! alive "$x" || left+="$x "; done
  eq "stop-$n" 'rc=0 left=' "rc=$rc left=$left"
  [ $rc = 0 ] && [ -z "$left" ] || die "stopped-$n" "$out"
done

# part c
for n in kernel agent; do
  [ $n = kernel ] && run=$H/lib/proc/kernel/kernel as=$H/src/kernel/.exec || { run=$H/lib/agent/agent-src; as=$H/src/fsm-text/.exec; }
  cat >"$W/bad-$n" <<PY
#!/usr/bin/env python3
import runpy, sys
sys.dont_write_bytecode = True
sys.path.insert(0, '$H/lib/base')
import aos_path, aos_lib
def fails(*_): raise ValueError('made to fail')
aos_lib.stop_serving_all = fails
sys.argv = ['$as']
runpy.run_path('$run', run_name='__main__')
PY
  chmod +x "$W/bad-$n"
done
out=$(timeout 60 aos-boot "$R" 2>&1) || die boot-c "$out"
timeout 30 aos req "$R" kernel kill nk >/dev/null 2>&1
for n in kernel agent; do
  B=$R/kernel/procs/bad-$n
  out=$(timeout 30 aos req "$R" kernel exec --name bad-$n --log log "$W/bad-$n" 2>&1) || die "bad-$n" "$out"
  [ $n = kernel ] || out=$(timeout 30 aos req "$B" ext add kernel 2>&1) || die "bad-$n-ext" "$out"
  upto 20 test -S "$B/kernel/.sock" || die "bad-$n-up" "$(cat "$B/log")"
  out=$(timeout 30 aos req "$B" kernel exec --name in "$W/plain" 2>&1) || die "bad-$n-in" "$out"
  x=$(pids "$B"); mine "$x" || die "bad-$n-pid" "pid [$x]"; seen+=("$x")
  timeout 30 aos req "$B" ctl stop >/dev/null 2>&1
  over() { ! running "$R" "$1"; }; upto 30 over 1 || die "bad-$n-ends" "$(cat "$B/log")"
  eq "bad-$n-leaves-nothing" 'gone sleeping 1' "$(alive "$x" && echo alive || echo gone) $(python3 -I -c 'import json, sys
print(json.load(open(sys.argv[1]))["in"]["status"])' "$B/kernel/registry.json" 2>&1 | tail -1) $(grep -c 'BUG while stopping: ValueError: made to fail' "$B/log" | sed 's/^[1-9][0-9]*$/1/')"
done

# part d
timeout 30 aos req "$R" kernel start nk >/dev/null 2>&1; upto 20 running "$NK" 1 || die nk-again "$(ls -la "$NK")"
k=$(cat "$R/kernel/pid"); p=($(pids "$R") $(pids "$NK")); [ ${#p[@]} = 2 ] || die pids-d "${p[*]}"
for x in "$k" "${p[@]}"; do mine "$x" || die not-ours "pid [$x]"; seen+=("$x"); done
kill -KILL "$k"; upto 10 eval '! alive "$k"' || die killed-kernel "$k"
out=$(timeout 60 aos-shutdown "$R" 2>&1); rc=$?
eq left-not-down '1 0 2' "$rc $(grep -c 'shutdown: down' <<<"$out") $(for x in "${p[@]}"; do grep "left: $x (" <<<"$out"; done | wc -l)"
out=$(timeout 60 aos-boot "$R" 2>&1) || die boot-d "$out"
upto 20 running "$NK" 1; eq taken-back "${p[*]}" "$(pids "$R") $(pids "$NK")"
out=$(timeout 60 aos-shutdown "$R" 2>&1); rc=$?
eq then-down '0 1' "$rc $(grep -c "shutdown: down: $R" <<<"$out")"
finish
