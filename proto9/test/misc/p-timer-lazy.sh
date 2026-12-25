#!/usr/bin/env bash
# p-timer-lazy.sh: with nothing to time an agent runs no timer proc; one is started when needed and ended when idle, no timer lost.
. "${0%/*}/../decl/lib.sh"
init timer-lazy "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r; E="--every 1h -- /bin/true"; D='{"every": "1h", "run": "/bin/true"}'
trap 'timeout 60 aos-shutdown "$R" &>/dev/null' 0
out=$(timeout 60 aos-boot "$R" 2>&1) || { echo "FAIL boot"; echo "$out"; fail=1; finish; exit; }
R=$(realpath "$R")
waitfor() { local end=$((SECONDS+$1)); shift; until "$@" &>/dev/null; do [ $SECONDS -ge $end ] && return 1; sleep 0.1; done; }
req() { timeout 40 aos req "$@"; }
X() { echo "$R/kernel/procs/$1"; }
mk() { req "$R" kernel exec --name "$1" --log log.txt "${2:-$H/src/fsm-text}" &>/dev/null; waitfor 10 req "$(X "$1")" agent status; }
mksrc() {      # DIR [TIMERS_JSON]
  mkdir -p "$1/agent/timer"; ln -sfn "$H/lib/agent/agent-src" "$1/.exec"
  echo '{"ext": ["agent"]}' >"$1/meta.json"; echo '{"ext": []}' >"$1/agent/meta.json"
  [ -z "$2" ] || echo "$2" >"$1/agent/timer/timers.json"; }
has() { "${@:2}" | grep -q "$1"; }
tm() { local a=$1; shift; req "$(X "$a")" agent timer "$@" </dev/null; }
names() { tm "$1" ls | cut -f1 | sort | tr '\n' ' '; }
apid() { req "$R" kernel ls -j | python3 -c 'import json,sys
for r in map(json.loads, sys.stdin): r["id"] == sys.argv[1] and r.get("pid") and print(r["pid"])' "$1"; }
args() { tr '\0' '\n' 2>/dev/null <"/proc/$1/cmdline"; }
kids() { local p c; for p in $(cat /proc/$1/task/*/children 2>/dev/null); do
  c=$'\n'$(args $p)$'\n'; [[ $c == *timerproc* && $c == *$'\n'"$2"$'\n'* ]] && echo $p; done; }
tp() { kids "$(apid "$1")" "$(X "$1")"; }
np() { local p; p=$(apid "$1"); [ -n "$p" ] && kids "$p" "$(X "$1")" | wc -l || echo no-agent; }
ours() { [ -n "$1" ] && args "$1" | grep -qF "$W/"; }
mine() { [ -n "$1" ] && [ "$(readlink "/proc/$1/cwd")" = "$2" ]; }
nap() { req "$R" kernel sleep "$1" &>/dev/null || echo no-sleep; }
wake() { req "$R" kernel wake "$1" &>/dev/null || echo no-wake; waitfor 10 req "$(X "$1")" agent status; }
is() { [ "$(np "$1")" = "$2" ]; }

mk idle; tm idle add --name gone $E &>/dev/null; tm idle rm gone &>/dev/null; T0=$SECONDS
mksrc "$W/s-once" "{\"once\": {\"after\": \"1\", \"run\": [\"/bin/touch\", \"$W/once\"]}}"
mk once "$W/s-once"

c1() { mk fresh; sleep 1; echo "procs $(np fresh)"
  for f in "" -j; do o=$(tm fresh ls $f 2>&1); echo "ls$f $? [$o]"; done; echo "procs $(np fresh)"; }
t fresh-agent-has-none 0 $'procs 0\nls 0 []\nls-j 0 []\nprocs 0' "" c1

early() { d=$((T0+3-SECONDS)); [ $d -le 0 ] || sleep $d; echo "procs $(np idle)"; }
t idle-not-at-once 0 "procs 1" "" early

c2() { mk six; pids=() bad=0
  for i in 1 2 3 4 5 6; do tm six add $E >"$W/six.$i" 2>&1 & pids+=($!); done
  for p in "${pids[@]}"; do wait "$p" || bad=$((bad+1)); done
  echo "failed $bad"; sort "$W"/six.? | tr '\n' ' '; echo; echo "procs $(np six)"; }
t two-adds-one-proc 0 $'failed 0\nt1 t2 t3 t4 t5 t6 \nprocs 1' "" c2

c3() { mk first; echo "before $(np first)"; o=$(tm first add --after 1 -- /bin/touch "$W/hit" 2>&1); echo "$? $o procs $(np first)"
  waitfor 5 test -e "$W/hit" && echo hit; }
t add-answers-when-running 0 $'before 0\n0 t1 procs 1\nhit' "" c3

c4() { mk bad; echo "before $(np bad)"; o=$(tm bad add --every 1h /bin/true 2>&1); rc=$?
  echo "add $rc $(grep -c '^error:' <<<"$o")"
  mk bad2; echo "before $(np bad2)"; o=$(tm bad2 rm nosuch 2>&1); rc=$?; echo "rm $rc $(grep -c '^error:' <<<"$o")"; }
t bad-add-and-rm-unknown 0 $'before 0\nadd 2 1\nbefore 0\nrm 1 1' "" c4

c5() { mk kept; tm kept add --name k $E >/dev/null
  mk rmd; tm rmd add $E; tm rmd rm t1
  nap kept; nap rmd; wake kept; wake rmd; sleep 1
  echo "kept $(np kept) $(names kept)"; echo "rmd $(np rmd)"; tm rmd add $E; }
t restart 0 $'t1\nkept 1 k \nrmd 0\nt2' "" c5

c6() { mk late; tm late add --after 2 -- /bin/touch "$W/late-hit"; nap late; sleep 3
  [ -e "$W/late-hit" ] && echo too-early; wake late; waitfor 5 test -e "$W/late-hit" && echo hit; }
t missed-while-asleep 0 $'t1\nhit' "" c6

c7() { mksrc "$W/s-good" "{\"keep\": $D}"; mksrc "$W/s-broken" '{"keep": '
  mk good "$W/s-good"; waitfor 5 is good 1; echo "good $(np good) $(names good)"
  mk broken "$W/s-broken"
  waitfor 5 has timers.json req "$(X broken)" agent status && echo warned; }
t source-timers 0 $'good 1 keep \nwarned' "" c7

c8() { mksrc "$W/s-later"; mk later "$W/s-later"; sleep 1; echo "procs $(np later)"
  echo "{\"src\": $D}" >"$W/s-later/agent/timer/timers.json"
  tm later add --name hand $E; echo "[$(names later)]"
  nap later; wake later; waitfor 5 has ^src tm later ls; echo "[$(names later)]"; }
t source-not-applied-by-a-request 0 $'procs 0\nhand\n[hand ]\n[hand src ]' "" c8

other() { local p; p=$(tp "$1"); [ -n "$p" ] && [ "$p" != "$2" ]; }
c9() { mk kp; tm kp add --name k $E; p=$(tp kp)
  ours "$p" || { echo "unverified $p"; return; }
  kill -9 "$p"; waitfor 5 other kp "$p" && echo new; echo "procs $(np kp) $(names kp)"; }
t killed-proc-comes-back 0 $'k\nnew\nprocs 1 k ' "" c9

gone() { [ -z "$(args "$1")" ]; }
c10() { mk ka; tm ka add --name k $E; a=$(apid ka); p=$(tp ka)
  mine "$a" "$(X ka)" && ours "$p" || { echo "unverified $a $p"; return; }
  kill -9 "$a"; waitfor 8 gone "$p" && echo gone
  waitfor 10 req "$R" kernel start ka || echo no-start; waitfor 10 req "$(X ka)" agent status; waitfor 5 is ka 1
  echo "procs $(np ka) $(names ka)"; }
t killed-agent 0 $'k\ngone\nprocs 1 k ' "" c10

export PYTHONDONTWRITEBYTECODE=1
P="env PYTHONPATH=$H/lib/base:$H/lib/agent/timer:$H/lib/agent timeout 30 python3 -"; IMP='import sys, os, json, time, threading, subprocess, aos_path'
u1() { mkdir "$W/u1"; $P "$W/u1" <<PY
$IMP
code = ("import sys, runpy, aos_path, timerclock; timerclock.IDLE=1; del sys.argv[0]; "
        "runpy.run_path(sys.argv[0], run_name='__main__')")
P = subprocess.PIPE
p = subprocess.Popen([sys.executable, '-c', code, '$H/lib/agent/timer/timerproc', sys.argv[1]], stdin=P, stdout=P, stderr=subprocess.DEVNULL, text=True)
got = []
threading.Thread(target=lambda: [got.append(json.loads(l)) for l in p.stdout], daemon=True).start()
n = 0
def ask(*a):
    global n
    n += 1
    print(json.dumps({'id': n, 'argv': a, 'stdin': ''}), file=p.stdin, flush=True)
def idles(): return [m['idle'] for m in got if 'idle' in m]
ask('add', '--name', 'a', '--every', '1h', '--', '/bin/true')
time.sleep(2.5); print('with a timer', len(idles()))
ask('add', '--after', '1', '--', '/bin/sleep', '3'); ask('rm', 'a')
time.sleep(3.5); print('in a call', len(idles()))
end = time.time() + 6
while not idles() and time.time() < end:      # ls is not use
    ask('ls'); time.sleep(0.2)
time.sleep(0.2); print('count ok', bool(idles()) and 3 <= idles()[0] <= n)
p.stdin.close(); p.wait(10)
PY
}
t idle-says-count 0 $'with a timer 0\nin a call 0\ncount ok True' "" u1

cat >"$W/fake-proc" <<'PY'
import json, sys
def say(**d): print(json.dumps(d), flush=True)
say(ready=True)
n = 0
for line in sys.stdin:
    m = json.loads(line)
    if 'id' in m:
        n += 1
        say(id=m['id'], rc=0, out='')
        say(idle=n - (m['argv'][0] == 'stale'))
PY
u2() { mkdir "$W/u2"; $P "$W/u2" "$W/fake-proc" 2>&- <<PY
$IMP
import agenttimer
agenttimer.TIMERPROC = sys.argv[2]
class A:
    proc = cwd = sys.argv[1]
    src, stopping = None, False
    warn = emit = update_state = root = print
L = agenttimer.TimerLink(A()); L.start()
print(L.call(['stale'], b'')[0]); time.sleep(0.5); p = L.p
print('kept', p is not None and p.poll() is None)
print(L.call(['now'], b'')[0]); time.sleep(0.5); print('ended', p is not None and p.poll() is not None and L.p is None)
L.stop(); L.join(5)
PY
}
t link-keeps-a-proc-with-a-call-unanswered 0 $'0\nkept True\n0\nended True' "" u2

waitfor $((T0+75-SECONDS)) is idle 0; waitfor $((T0+78-SECONDS)) is once 0
c11() { echo "procs $(np idle)"; grep -c 'the timer proc was ended: no timers' "$(X idle)/log.txt"
  tm idle add --name again $E; echo "procs $(np idle)"; }
t ends-when-idle 0 $'procs 0\n1\nagain\nprocs 1' "" c11
c11b() { [ -e "$W/once" ] && echo ran; echo "procs $(np once)"; tm once add $E; echo "[$(names once)]"; }
t source-one-shot-not-added-again 0 $'ran\nprocs 0\nt1\n[t1 ]' "" c11b
finish
