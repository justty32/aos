#!/bin/bash
# run.sh: the quad agent, cuts 1-5 -- start quad-agent (agent + proc + kernel) in a scratch kernel, measure it, use its kernel side, end it both ways; then a boss that manages agents and programs with its tools (spawn, ps, stop, kill, run; nested, adopted); definitions called as tools (short-lived) and as kernel recipes; a running agent's funcs/ mounted as tools (fan-out, reporting up); the edges (recursion, cycles, one deadline down a chain, a dead kernel side, the risks printed); the fixtures. usage: ./run.sh > out.txt 2>&1
cd "$(dirname "$0")" || exit 2
[ -n "$RUN_SH_CAPPED" ] || RUN_SH_CAPPED=1 exec timeout -k 10 500 "$0" "$@"   # the whole run is capped: nothing here may hang
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
[ -z "$(env | grep '^AOS_')" ] || { echo "run.sh: AOS_ variables left" >&2; exit 2; }
export PYTHONDONTWRITEBYTECODE=1 FAKE_LLM_DELAY=0.05
umask 022
ME=$PWD; PY=$(cd ../../py && pwd); X=$(cd .. && pwd)
SCR=$HOME/.aos/scratch/quad-1206; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/run-XXXXXX") || exit 2       # left in place on purpose (this script deletes no files)
. "$PY/tests/aos-home.sh" "$W/home" || exit 2   # scratch AOS_HOME: tool -> py, iface -> proto9/iface (interfaces need it)
K=$W/K0; BG=(); NOTE=()                          # BG: PIDs this script started; NOTE: PIDs to see gone at the end
stop() { for p in "${BG[@]}"; do kill "$p" 2>/dev/null; done; wait 2>/dev/null; }
trap stop EXIT
trap 'echo "run.sh: stopped by a signal (the 500 s cap?)"; exit 124' TERM
short() { sed "s|$W/||g; s|$ME/||g; s|$PY/|py/|g; s|$X/|experiments/|g; s|/proc/[0-9][0-9]*|/proc/<PID>|g; s|aos_pid: [0-9]*|aos_pid: <PID>|; s|PID [0-9][0-9]*|PID <N>|g; s|agent\[[0-9]*\] [0-9.]*|agent[<PID>] <t>|; s|/sys/fs/cgroup[^ ]*/aos-[0-9]*-|<my cgroup>/aos-<K0 PID>-|g; s|aos-kernel\[[0-9]*\]|aos-kernel[<PID>]|g; s|\"pid\": [0-9]*|\"pid\": <N>|g; s|QUAD_DEADLINE=[0-9]\{6,\}[0-9.]*|QUAD_DEADLINE=<now + 1.5 s>|"; }
run() {  # run <command...>: print it, its output, its exit
  local out e
  out=$(timeout -k 5 60 "$@" 2>&1); e=$?          # each command capped at 60 s (a call that waits on another can hang)
  echo "\$ $*" | short
  [ -n "$out" ] && printf '%s\n' "$out" | short | sed 's/^/  /'
  echo "  -> $e"
}
upto() { for i in $(seq 100); do eval "$1" && return 0; sleep 0.05; done; echo "(timed out waiting for: $1)"; return 1; }
alive() { local n=0 p; for p in "$@"; do [ -d "/proc/$p" ] && ! grep -q '^State:.*Z' "/proc/$p/status" 2>/dev/null && n=$((n+1)); done; echo "$n of $# still alive"; }
kernel_of() { local c; for c in $(cat /proc/$1/task/$1/children 2>/dev/null); do grep -q aos-kernel /proc/$c/cmdline 2>/dev/null && echo "$c"; done; }
pidof_cell() { readlink "$1/.aos/proc" | sed 's|/proc/||'; }
kpid() { sed -n 's/.*kernel up: PID \([0-9]*\).*/\1/p' "$1" | tail -1; }
ICK=$PY/iface-check
names() { "$PY/tool-ls" "$1" 2>/dev/null | python3 -c 'import json,sys; print(" ".join(t["name"] for t in json.load(sys.stdin)))'; }
M=$X/iface-modules-1205/iface; AR=$X/iface-way2-1206/agent-running

echo "# 0. start: a plain kernel K0 (py/aos-kernel), then K0/exec defs/quad -> P = K0/procs/quad"
"$PY/aos-kernel" "$K" 2>"$W/K0.log" & K0P=$!; BG+=("$K0P")
upto '[ -e "$K/exec" ]'
"$K/exec" "$ME/defs/quad" 2>"$W/quad.log" & BG+=("$!")
"$K/exec" "$PY/alice" 2>"$W/alice0.log" & BG+=("$!")        # a plain py/agent next to it, for contrast
P=$K/procs/quad
upto '[ -e "$P/say" ] && [ -e "$K/procs/alice/say" ]'
echo "\$ find $P" | short
(cd "$P" && find . -mindepth 1 -not -path './.aos/proc/*' -printf '%M %P -> %l\n') | sed 's/ -> $//' | sort -k2 | short | sed 's/^/  /'
run cat "$P/state"
run cat "$P/.aos/kernel/exec"
QP=$(pidof_cell "$P"); QK=$(kpid "$W/quad.log")
echo "(quad-agent PID and its kernel's PID are known; the kernel's parent is the agent: $([ "$(awk '/^PPid/{print $2}' /proc/$QK/status)" = "$QP" ] && echo yes || echo NO))"

echo; echo "# 1. measure P: it fits every interface of cut 1 at once"
for a in "$AR" "$M/agent-release" "$M/proc-release" "$M/kernel-release" "$M/kernel-ns" iface/kernel-13 iface/quad-running; do run "$ICK" "$a" "$P"; done
echo "-- contrast: a plain agent (alice), a plain kernel (K0), the source folder defs/quad"
run "$ICK" iface/quad-running "$K/procs/alice"
run "$ICK" iface/kernel-13 "$K"
run "$ICK" "$M/kernel-release" "$K"
run "$ICK" iface/kernel-13 "$ME/defs/quad"
run "$ICK" "$M/agent-src-demo" "$ME/defs/quad"

echo; echo "# 2. the agent side works as py/agent does (fake model, tool through tool-call)"
run "$P/ask" 'use echo {"text": "hi"}'
run "$P/ctl"

echo; echo "# 3. the kernel side: start things in P, look, kill"
"$P/exec" sleep 60 2>>"$W/bg.log" & BG+=("$!")
"$P/exec" "$PY/alice" 2>"$W/alice1.log" & BG+=("$!")
upto '[ -e "$P/procs/sleep/.aos/proc" ] && [ -e "$P/procs/alice/say" ]'
run ls "$P/procs"
run "$ICK" "$M/proc-demo" "$P/procs/sleep"
run "$ICK" "$AR" "$P/procs/alice"
run "$P/procs/alice/ask" 'use upper {"text": "inner"}'
run "$P/.aos/kernel/exec" true
run "$P/.aos/kernel/exec" sh -c 'echo "in P as $AOS_NAME"; exit 3'
run "$P/.aos/kernel/exec" --obey=frob true
run "$P/procs_ctl" kill sleep
run test -e "$P/procs/sleep"
run cat "$P/ns"
echo "-- aos-kernel will not enter the cell of a live proc that is not its parent (P is quad-agent's, not this shell's)"
run "$PY/aos-kernel" "$P"

echo; echo "# 4. end it from outside: K0/procs_ctl kill quad takes the agent, its kernel and all started in it"
"$P/exec" sleep 61 2>>"$W/bg.log" & BG+=("$!")
upto '[ -e "$P/procs/sleep/.aos/proc" ]'
S1=$(pidof_cell "$P/procs/sleep"); A1=$(pidof_cell "$P/procs/alice")
NOTE+=("$QP" "$QK" "$S1" "$A1")
run "$K/procs_ctl" kill quad
run test -e "$P"
echo "(quad-agent, its kernel, sleep and alice started in it: $(alive "$QP" "$QK" "$S1" "$A1"))"

echo; echo "# 5. end it from inside: ctl stop -> it stops its kernel (which ends what it started), then ends"
"$K/exec" "$ME/defs/quad" 2>"$W/quad2.log" & BG+=("$!")
upto '[ -e "$P/say" ]'
"$P/exec" sleep 62 2>>"$W/bg.log" & BG+=("$!")
"$P/exec" "$PY/alice" 2>"$W/alice2.log" & BG+=("$!")
upto '[ -e "$P/procs/sleep/.aos/proc" ] && [ -e "$P/procs/alice/say" ]'
QP=$(pidof_cell "$P"); QK=$(kpid "$W/quad2.log"); S2=$(pidof_cell "$P/procs/sleep"); A2=$(pidof_cell "$P/procs/alice")
NOTE+=("$QP" "$QK" "$S2" "$A2")
run "$P/ctl" stop
upto '[ ! -e "$P" ]' && echo "(K0/procs/quad is gone)"
echo "(quad-agent, its kernel, sleep and alice started in it: $(alive "$QP" "$QK" "$S2" "$A2"))"
echo "-- quad-agent's log, kernel lines:"
grep -h "kernel up\|stopped\|aos-kernel\[" "$W/quad2.log" | short | sed 's/^/  /'

echo; echo "# 6. the two-line change in py/aos-kernel, alone: a proc that starts aos-kernel on its own folder"
mkdir -p "$W/self/.aos"
run bash -c 'ln -s /proc/$$ "$0/.aos/proc"; "$1" "$0" 2>/dev/null & k=$!
  for i in $(seq 100); do [ -S "$0/.sock" ] && break; sleep 0.05; done
  echo "started: $(ls "$0" | tr "\n" " ")"; kill $k; wait $k; echo "kernel exit $?"
  echo "left: $(ls -A "$0" | tr "\n" " ")| .aos/proc still mine: $([ "$(readlink "$0/.aos/proc")" = /proc/$$ ] && echo yes || echo no)"' "$W/self" "$PY/aos-kernel"

echo; echo "# 7. fixtures (iface-test)"
run "$PY/iface-test" iface/kernel-13 iface/kernel-13-cases
run "$PY/iface-test" iface/quad-running iface/quad-running-cases
run "$PY/iface-test" iface/quad-src iface/quad-src-cases


echo; echo "# 8. a: boss, a quad agent that manages agents with its tools (spawn, ps, stop, kill) -- all through its own kernel side"
"$K/exec" "$ME/defs/boss" 2>"$W/boss.log" & BG+=("$!")
B=$K/procs/boss
upto '[ -e "$B/say" ]'
echo "(boss's tools the model is shown: $(names "$B/tools"))"
run "$ICK" "$AOS_HOME/iface/tools" "$B/tools"
run "$B/ask" 'use spawn {"def": "worker", "name": "w1"}'
run "$B/ask" 'use spawn {"def": "worker", "name": "w2"}'
run ls "$B/procs"
for a in "$AR" "$M/proc-release" iface/quad-running; do run "$ICK" "$a" "$B/procs/w1"; done
run "$ICK" iface/quad-running "$B"
run "$B/ask" 'use ps {}'
run "$B/procs/w1/ask" 'use upper {"text": "w1 works"}'
W1=$(pidof_cell "$B/procs/w1"); W1K=$(kpid "$B/.spawn/w1.log"); W2=$(pidof_cell "$B/procs/w2"); W2K=$(kpid "$B/.spawn/w2.log")
NOTE+=("$W1" "$W1K" "$W2" "$W2K")
run "$B/ask" 'use kill {"name": "w1"}'
run test -e "$B/procs/w1"
echo "(w1 and its kernel: $(alive "$W1" "$W1K"))"
run "$B/ask" 'use stop {"name": "w2"}'
run test -e "$B/procs/w2"
echo "(w2 and its kernel: $(alive "$W2" "$W2K"))"
echo "-- refused: a name that is not a plain name (inputSchema), a def that is not there, a name that is taken"
run "$B/ask" 'use spawn {"def": "worker", "name": "../x"}'
run "$B/ask" 'use spawn {"def": "nowhere", "name": "w9"}'
run "$B/ask" 'use spawn {"def": "worker", "name": "w3"}'
run "$B/ask" 'use spawn {"def": "worker", "name": "w3"}'
run "$B/ask" 'use kill {"name": "w3"}'

echo; echo "# 9. d: nested -- boss spawns mid (the boss definition again), mid spawns w; three levels"
run "$B/ask" 'use spawn {"def": "boss", "name": "mid"}'
MID=$B/procs/mid
run "$MID/ask" 'use spawn {"def": "worker", "name": "w"}'
run "$ICK" iface/quad-running "$MID"
run "$ICK" iface/quad-running "$MID/procs/w"
run "$MID/procs/w/ask" 'use echo {"text": "three levels down"}'
nest() { MP=$(pidof_cell "$MID"); MK=$(kpid "$B/.spawn/mid.log"); WP=$(pidof_cell "$MID/procs/w"); WK=$(kpid "$MID/.spawn/w.log"); NOTE+=("$MP" "$MK" "$WP" "$WK"); }
nest
echo "-- kill mid from boss: w goes with it"
run "$B/ask" 'use kill {"name": "mid"}'
echo "(mid, its kernel, w, its kernel: $(alive "$MP" "$MK" "$WP" "$WK"))"
echo "-- again, and stop mid politely: it stops its kernel, which ends w"
run "$B/ask" 'use spawn {"def": "boss", "name": "mid"}'
run "$MID/ask" 'use spawn {"def": "worker", "name": "w"}'
nest
run "$B/ask" 'use stop {"name": "mid"}'
echo "(mid, its kernel, w, its kernel: $(alive "$MP" "$MK" "$WP" "$WK"))"

echo; echo "# 10. l: boss starts plain programs in its kernel side (run) -- a shell for the model, fake model only"
run "$B/ask" 'use run {"argv": ["sleep", "60"]}'
run "$ICK" "$M/proc-demo" "$B/procs/sleep"
run "$B/ask" 'use run {"argv": ["sh", "-c", "sleep 70 & exec sleep 71"], "name": "pair"}'
PP=$(pidof_cell "$B/procs/pair")
upto '[ -n "$(cat /proc/$PP/task/$PP/children 2>/dev/null)" ]'
PK=$(cat /proc/$PP/task/$PP/children); NOTE+=("$PP" $PK)
echo "(pair is sleep 71; the sleep 70 it started in the background: $(alive $PK))"
run "$B/ask" 'use ps {}'
run "$B/ask" 'use kill {"name": "pair"}'
echo "(pair and the sleep it started: $(alive "$PP" $PK))"
run "$B/ask" 'use run {"argv": ["no-such-program-1206"]}'
run "$B/ask" 'use stop {"name": "sleep"}'
run "$B/ask" 'use kill {"name": "sleep"}'

echo; echo "# 11. e: adopting -- K0 starts wa and wb; boss puts them on its roster with procs_ctl add (wa: kill, wb: none)"
mkdir -p "$W/adopt"; ln -s "$ME/defs/worker" "$W/adopt/wa"; ln -s "$ME/defs/worker" "$W/adopt/wb"
"$K/exec" "$W/adopt/wa" 2>"$W/wa.log" & BG+=("$!")
"$K/exec" "$W/adopt/wb" 2>"$W/wb.log" & BG+=("$!")
upto '[ -e "$K/procs/wa/say" ] && [ -e "$K/procs/wb/say" ]'
WA=$(pidof_cell "$K/procs/wa"); WB=$(pidof_cell "$K/procs/wb"); NOTE+=("$WA" "$WB")
run "$B/procs_ctl" add wa "$K/procs/wa" kill
run "$B/procs_ctl" add wb "$K/procs/wb" none
echo "\$ ls -l $B/procs" | short
(cd "$B/procs" && find . -mindepth 1 -maxdepth 1 -printf '%M %P -> %l\n') | sed 's/ -> $//' | sort -k2 | short | sed 's/^/  /'
run "$ICK" "$M/proc-release" "$B/procs/wa"
run "$ICK" "$AR" "$B/procs/wa"
run "$ICK" iface/quad-running "$B"
run "$B/ask" 'use ps {}'
run "$B/ask" 'use kill {"name": "wa"}'
run test -e "$K/procs/wa"
run test -e "$B/procs/wa"
echo "(wa: $(alive "$WA"))"
run "$B/ask" 'use kill {"name": "wb"}'
echo "-- boss goes away: wb is not boss's to end; K0 started it and still has it"
BP=$(pidof_cell "$B"); BK=$(kpid "$W/boss.log"); NOTE+=("$BP" "$BK")
run "$K/procs_ctl" kill boss
echo "(boss and its kernel: $(alive "$BP" "$BK"); wb: $(alive "$WB"))"
run "$K/procs/wb/ask" 'use echo {"text": "wb still here"}'
run "$K/procs_ctl" kill wb
echo "(wb: $(alive "$WB"))"

echo; echo "# 12. the two kernel layouts meet only at .aos/kernel/exec: aos-daemon's folder (aos-boot-1130/root, its recipe) measured"
R=$X/aos-boot-1130/root
run "$ICK" iface/kernel-13 "$R"
run "$ICK" "$M/kernel-demo" "$R"

echo; echo "# 13. b: boss calls a definition (defs/helper) as a tool -- a short-lived helper starts in boss's own kernel side, answers, is gone"
"$K/exec" "$ME/defs/boss" 2>"$W/boss2.log" & BG+=("$!")
upto '[ -e "$B/say" ]'
echo "(boss's tools the model is shown: $(names "$B/tools"))"
run "$B/ask" 'use helper {"text": "hi"}'
run ls "$B/procs"
echo "-- slowed down (the helper naps 2 s): while it runs it is boss/procs/helper and fits agent-running and quad-running"
"$B/ask" 'use helper {"text": "use nap {\"s\": 2}"}' > "$W/b-slow.out" 2>&1 & SA=$!; BG+=("$SA")
upto '[ -e "$B/procs/helper/say" ]'
HP=$(pidof_cell "$B/procs/helper"); HK=$(kernel_of "$HP"); NOTE+=("$HP" "$HK")
run "$ICK" "$AR" "$B/procs/helper"
run "$ICK" iface/quad-running "$B/procs/helper"
wait "$SA"; echo "\$ $B/ask 'use helper {\"text\": \"use nap {\\\"s\\\": 2}\"}'   (in the background) -> $?" | short
short < "$W/b-slow.out" | sed 's/^/  /'
run test -e "$B/procs/helper"
echo "(the helper and its kernel: $(alive "$HP" "$HK"))"
echo "-- arguments that do not fit helper.json: tool-call refuses, the helper is not started"
run "$B/ask" 'use helper {"txt": "hi"}'
echo "-- called by one that is not a kernel (a tool of alice runs with alice's environment), by nobody, with no JSON"
run env AOS_SELF="$K/procs/alice" "$ME/defs/helper/.aos/.exec" '{"text": "hi"}'
run env -u AOS_SELF "$ME/defs/helper/.aos/.exec" '{"text": "hi"}'
run env AOS_SELF="$B" "$ME/defs/helper/.aos/.exec" hi
echo "-- depth (limit 3): called by an agent at depth 3 -> refused before anything starts; at depth 2 -> starts at depth 3, answers"
run env AOS_SELF="$B" QUAD_DEPTH=3 "$ME/defs/helper/.aos/.exec" '{"text": "hi"}'
run env AOS_SELF="$B" QUAD_DEPTH=2 "$ME/defs/helper/.aos/.exec" '{"text": "from depth 2"}'
echo "-- deadline: already past -> 124 at once; 1.5 s away while the helper naps 5 s -> 124 in time, nothing left in boss"
run env AOS_SELF="$B" QUAD_DEADLINE=1 "$ME/defs/helper/.aos/.exec" '{"text": "hi"}'
T0=$(date +%s.%N)
run env AOS_SELF="$B" QUAD_DEADLINE="$(python3 -c 'import time; print(time.time() + 1.5)')" "$ME/defs/helper/.aos/.exec" '{"text": "use nap {\"s\": 5}"}'
echo "(it took under 4 s: $(python3 -c "import time; print('yes' if time.time() - $T0 < 4 else 'NO')"))"
upto '[ -z "$(ls "$B/procs")" ]'
run ls "$B/procs"
echo "-- boss is told to stop while a helper runs: stop waits for the step in hand (the helper), then all of it is gone"
"$B/ask" 'use helper {"text": "use nap {\"s\": 2}"}' > "$W/b-stop.out" 2>&1 & SA=$!; BG+=("$SA")
upto '[ -e "$B/procs/helper/say" ]'
HP=$(pidof_cell "$B/procs/helper"); HK=$(kernel_of "$HP"); BP=$(pidof_cell "$B"); BK=$(kpid "$W/boss2.log"); NOTE+=("$HP" "$HK" "$BP" "$BK")
run "$B/ctl" stop
wait "$SA"; echo "(the ask that was in hand: exit $?, $(short < "$W/b-stop.out"))"
echo "(boss, its kernel, the helper, its kernel: $(alive "$BP" "$BK" "$HP" "$HK"))"
run test -e "$B"

echo; echo "# 14. h: one source folder, both a tool and a kernel recipe (defs/quad, and the other definitions)"
run "$ICK" iface/kernel-13 "$ME/defs/quad"
run "$ICK" "$AOS_HOME/iface/tool" "$ME/defs/quad"
run "$ICK" "$AOS_HOME/iface/tools" "$ME/defs"
for d in quad boss worker helper; do run "$ICK" iface/quad-src "$ME/defs/$d"; done
run "$ICK" iface/quad-src "$PY/alice"
echo "-- as a tool, through tool-call with defs/ as the tools folder; the caller is K0 (any kernel can host it)"
run env AOS_SELF="$K" "$PY/tool-call" "$ME/defs" quad '{"text": "hi from a tool call"}'
run ls "$K/procs"
echo "-- as a kernel recipe: start one quad for a while, run CMD in its kernel side, end it all"
mkdir -p "$W/tmp"
run env TMPDIR="$W/tmp" "$ME/defs/quad/.aos/kernel/exec" sh -c 'echo "I am $AOS_NAME, in the kernel side of $(basename "$(dirname "$(dirname "$AOS_SELF")")")"
  p=$PPID; for i in 1 2 3; do echo $p >> "$0"; p=$(awk "/^PPid/{print \$2}" /proc/$p/status); done; exit 3' "$W/recipe.pids"
echo "(the quad's kernel, the quad agent, the recipe's own kernel: $(alive $(cat "$W/recipe.pids")))"; NOTE+=($(cat "$W/recipe.pids"))
run ls -A "$W/tmp"
run env TMPDIR="$W/tmp" "$ME/defs/quad/.aos/kernel/exec" true
run env TMPDIR="$W/tmp" "$ME/defs/quad/.aos/kernel/exec" no-such-program-1206
run "$ME/defs/quad/.aos/kernel/exec"
run ls -A "$W/tmp"

echo; echo "# 15. a tool past its time: K1, a second root kernel with QUAD_TOOL_TIMEOUT=2 in its environment"
QUAD_TOOL_TIMEOUT=2 "$PY/aos-kernel" "$W/K1" 2>"$W/K1.log" & K1P=$!; BG+=("$K1P")
upto '[ -e "$W/K1/exec" ]'
"$W/K1/exec" "$ME/defs/helper" 2>"$W/h1.log" & BG+=("$!")
upto '[ -e "$W/K1/procs/helper/say" ]'
H1=$(pidof_cell "$W/K1/procs/helper"); NOTE+=("$H1" "$(kpid "$W/h1.log")")
run "$W/K1/procs/helper/ask" 'use nap {"s": 5}'
run "$W/K1/procs/helper/ask" 'still there?'
kill -TERM "$K1P"; wait "$K1P" 2>/dev/null; echo "K1 exit $?"

echo; echo "# 16. c: boss calls what a running agent offers (its funcs/) as tools -- mount puts w1's funcs into boss's tools as w1-*"
"$K/exec" "$ME/defs/boss" 2>"$W/boss3.log" & BG+=("$!")
upto '[ -e "$B/say" ]'
run "$B/ask" 'use spawn {"def": "worker", "name": "w1"}'
run ls "$B/procs/w1/funcs"
run cat "$B/procs/w1/funcs/ask"
run "$ICK" "$AOS_HOME/iface/tools" "$B/procs/w1/funcs"
run "$ICK" iface/quad-running "$B/procs/w1"
run "$ICK" iface/quad-running "$B"
run "$B/procs/w1/funcs/state" '{}'
run "$B/ask" 'use mount {"name": "w1"}'
echo "(boss's tools the model is shown: $(names "$B/tools"))"
run cat "$B/tools/w1-ask.json"
run "$B/ask" 'use w1-ask {"text": "hello"}'
run "$B/ask" 'use w1-state {}'
run "$B/ask" 'use w1-greet {"who": "boss"}'
run "$B/ask" 'use w1-say {"text": "note this"}'
upto 'grep -q "note this" <("$B/procs/w1/prompts")'
run "$B/ask" 'use w1-prompts {}'
echo "-- refused: not on the roster; a plain program (no funcs/)"
run "$B/ask" 'use mount {"name": "nobody"}'
run "$B/ask" 'use run {"argv": ["sleep", "60"]}'
run "$B/ask" 'use mount {"name": "sleep"}'
run "$B/ask" 'use kill {"name": "sleep"}'
echo "-- w1 is killed: its w1-* links break; boss takes them away before its next model call (cut 5), runs on; a call to one is 127"
W1=$(pidof_cell "$B/procs/w1"); NOTE+=("$W1")
run "$B/ask" 'use kill {"name": "w1"}'
echo "(boss's tools the model is shown: $(names "$B/tools"); tool-ls left out $("$PY/tool-ls" "$B/tools" 2>&1 >/dev/null | grep -c 'left out'); left in boss/tools: $(ls "$B/tools" | grep -c '^w1-'))"
grep -h "took away broken" "$W/boss3.log" | short | sed 's/^/  /'
run "$B/ask" 'use w1-ask {"text": "anyone?"}'
run "$ICK" "$AR" "$B"
run "$B/ask" 'use unmount {"name": "w1"}'

echo; echo "# 17. f: fan-out -- boss runs w1, w2 (spawn with mount); while it spawns w3, three uses land in that same round"
run "$B/ask" 'use spawn {"def": "worker", "name": "w1", "mount": true}'
run "$B/ask" 'use spawn {"def": "worker", "name": "w2", "mount": true}'
"$B/ask" 'use spawn {"def": "worker", "name": "w3", "mount": true}' > "$W/f1.out" 2>&1 & F1=$!; BG+=("$F1")
upto 'grep -q "stage: tool spawn" "$B/state"'
"$B/say" 'use w1-ask {"text": "one"}' >/dev/null
"$B/say" 'use w2-ask {"text": "two"}' >/dev/null
"$B/ask" 'use w3-ask {"text": "three"}' > "$W/f2.out" 2>&1 & F2=$!; BG+=("$F2")
wait "$F1"; e1=$?; wait "$F2"; e2=$?
echo "(the first ask, exit $e1, and the last, exit $e2, got the same answer: $(cmp -s "$W/f1.out" "$W/f2.out" && echo yes || echo NO))"
short < "$W/f1.out" | sed 's/^/  /'
echo "(boss's tools the model is shown: $(names "$B/tools"))"
echo "-- w2 is killed: the w2-* go out of the list, w1 and w3 go on"
W2=$(pidof_cell "$B/procs/w2"); NOTE+=("$W2")
run "$B/ask" 'use kill {"name": "w2"}'
echo "(boss's tools the model is shown: $(names "$B/tools"))"
run "$B/ask" 'use w2-ask {"text": "two?"}'
run "$B/ask" 'use w3-ask {"text": "three again"}'

echo; echo "# 18. k: reporting up -- boss gives w4 its own funcs/say (w4's tools get boss-say); w4 says done, boss hears it"
run "$B/ask" 'use spawn {"def": "worker", "name": "w4", "give": ["say"]}'
run cat "$B/procs/w4/tools/boss-say"
run "$ICK" "$AOS_HOME/iface/tools" "$B/procs/w4/tools"
run "$B/procs/w4/ask" 'use boss-say {"text": "w4: job done"}'
upto 'grep -q "answer to: w4: job done" <("$B/prompts")'
echo "\$ $B/prompts | tail -2" | short
"$B/prompts" | tail -2 | short | sed 's/^/  /'
run "$B/ask" 'use spawn {"def": "worker", "name": "w5", "give": ["nosuch"]}'
BP=$(pidof_cell "$B"); BK=$(kpid "$W/boss3.log"); NOTE+=("$BP" "$BK")
for n in w1 w3 w4 w5; do [ -e "$B/procs/$n/.aos/proc" ] && NOTE+=("$(pidof_cell "$B/procs/$n")"); done
run "$K/procs_ctl" kill boss

. ./run5.sh

echo; echo "# 24. end K0; nothing left"
CG=$(sed -n 's/^0:://p' /proc/$K0P/cgroup)
kill -TERM "$K0P"; wait "$K0P" 2>/dev/null; echo "K0 exit $?"
echo "(every PID noted above: $(alive "${NOTE[@]}"))"
run sh -c "ls -d /sys/fs/cgroup$CG/aos-$K0P-* 2>/dev/null | wc -l"
echo "(processes whose command line names the scratch folder: $(pgrep -fc -- "/[${W:1:1}]${W:2}"))"
run test -e "$K"
