#!/bin/bash
# run.sh: cut 1 of the quad agent -- start quad-agent (agent + proc + kernel) in a scratch kernel, measure its folder with each interface, use its kernel side, end it both ways, run the fixtures. usage: ./run.sh > out.txt 2>&1
cd "$(dirname "$0")" || exit 2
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
short() { sed "s|$W/||g; s|$ME/||g; s|$PY/|py/|g; s|$X/|experiments/|g; s|/proc/[0-9][0-9]*|/proc/<PID>|g; s|aos_pid: [0-9]*|aos_pid: <PID>|; s|PID [0-9][0-9]*|PID <N>|g; s|agent\[[0-9]*\] [0-9.]*|agent[<PID>] <t>|; s|/sys/fs/cgroup[^ ]*/aos-[0-9]*-|<my cgroup>/aos-<K0 PID>-|g; s|aos-kernel\[[0-9]*\]|aos-kernel[<PID>]|g"; }
run() {  # run <command...>: print it, its output, its exit
  local out e
  out=$("$@" 2>&1); e=$?
  echo "\$ $*" | short
  [ -n "$out" ] && printf '%s\n' "$out" | short | sed 's/^/  /'
  echo "  -> $e"
}
upto() { for i in $(seq 100); do eval "$1" && return 0; sleep 0.05; done; echo "(timed out waiting for: $1)"; return 1; }
alive() { local n=0 p; for p in "$@"; do [ -d "/proc/$p" ] && ! grep -q '^State:.*Z' "/proc/$p/status" 2>/dev/null && n=$((n+1)); done; echo "$n of $# still alive"; }
pidof_cell() { readlink "$1/.aos/proc" | sed 's|/proc/||'; }
kpid() { sed -n 's/.*kernel up: PID \([0-9]*\).*/\1/p' "$1" | tail -1; }
ICK() { "$PY/iface-check" "$@"; }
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
for a in "$AR" "$M/agent-release" "$M/proc-release" "$M/kernel-release" "$M/kernel-ns" iface/kernel-13 iface/quad-running; do run ICK "$a" "$P"; done
echo "-- contrast: a plain agent (alice), a plain kernel (K0), the source folder defs/quad"
run ICK iface/quad-running "$K/procs/alice"
run ICK iface/kernel-13 "$K"
run ICK "$M/kernel-release" "$K"
run ICK iface/kernel-13 "$ME/defs/quad"
run ICK "$M/agent-src-demo" "$ME/defs/quad"

echo; echo "# 2. the agent side works as py/agent does (fake model, tool through tool-call)"
run "$P/ask" 'use echo {"text": "hi"}'
run "$P/ctl"

echo; echo "# 3. the kernel side: start things in P, look, kill"
"$P/exec" sleep 60 2>>"$W/bg.log" & BG+=("$!")
"$P/exec" "$PY/alice" 2>"$W/alice1.log" & BG+=("$!")
upto '[ -e "$P/procs/sleep/.aos/proc" ] && [ -e "$P/procs/alice/say" ]'
run ls "$P/procs"
run ICK "$M/proc-demo" "$P/procs/sleep"
run ICK "$AR" "$P/procs/alice"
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

echo; echo "# 8. end K0; nothing left"
CG=$(sed -n 's/^0:://p' /proc/$K0P/cgroup)
kill -TERM "$K0P"; wait "$K0P" 2>/dev/null; echo "K0 exit $?"
echo "(the eight PIDs of sections 4 and 5: $(alive "${NOTE[@]}"))"
run sh -c "ls -d /sys/fs/cgroup$CG/aos-$K0P-* 2>/dev/null | wc -l"
run test -e "$K"
