#!/bin/bash
# run.sh: start a scratch kernel with alice (py/agent), bob (fsm-agent) and a sleep, then read the finished interface agent-running/ with iface-ls, measure real and broken objects with iface-check, and run the fixture with iface-test. usage: ./run.sh > out.txt 2>&1
cd "$(dirname "$0")" || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
[ -z "$(env | grep '^AOS_')" ] || { echo "run.sh: AOS_ variables left" >&2; exit 2; }
export PYTHONDONTWRITEBYTECODE=1
umask 022
ME=$PWD; PY=$(cd ../../py && pwd); TRY=$(cd ../try-1205 && pwd)
SCR=$HOME/.aos/scratch/base-way2b-1206; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/run-XXXXXX") || exit 2       # left in place on purpose (this script deletes no files)
K=$W/K; PIDS=()
. "$PY/tests/aos-home.sh" "$W/home" || exit 2   # a scratch AOS_HOME (tool -> py, iface -> proto9/iface): tools/.aos/.iface finds iface-check and the tool interface there
stop() { for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null; done; wait 2>/dev/null; }
trap stop EXIT
short() { sed "s|$W/||g; s|$ME/||g; s|$PY/|py/|g; s|$TRY/|try-1205/|g; s|^aos_pid: [0-9]*$|aos_pid: <PID>|"; }
run() {  # run <command...>: print it, its output, its exit
  local out e
  out=$("$@" 2>&1); e=$?
  echo "\$ $*" | short
  [ -n "$out" ] && printf '%s\n' "$out" | short | sed 's/^/  /'
  echo "  -> $e"
}

echo "# 0. start: kernel K, K/exec sleep 60, K/exec alice (py/agent), K/exec bob (try-1205/fsm-agent)"
"$PY/aos-kernel" "$K" 2>"$W/kernel.log" & PIDS+=("$!")
for i in $(seq 50); do [ -e "$K/exec" ] && break; sleep 0.1; done
"$K/exec" sleep 60 & PIDS+=("$!")
"$K/exec" "$PY/alice" 2>"$W/alice.log" & PIDS+=("$!")
"$K/exec" "$TRY/bob" 2>"$W/bob.log" & PIDS+=("$!")
for i in $(seq 50); do [ -e "$K/procs/alice/say" ] && [ -e "$K/procs/bob/say" ] && [ -e "$K/procs/sleep" ] && break; sleep 0.1; done
A=$K/procs/alice; B=$K/procs/bob
for P in "$A" "$B"; do
  echo "\$ find $P" | short
  (cd "$P" && find . -mindepth 1 -printf '%M %P -> %l\n') | sed 's/ -> $//; s|/proc/[0-9]*$|/proc/<PID>|' | sort -k2 | short | sed 's/^/  /'
  run cat "$P/state"
done

echo; echo "# 1. iface-ls: how the interface is read (runs nothing)"
run "$PY/iface-ls" agent-running

echo; echo "# 2. iface-check: the two real running agents fit; other things do not"
run "$PY/iface-check" agent-running "$A"
run "$PY/iface-check" agent-running "$B"
run "$PY/iface-check" --run=no agent-running "$A"
run "$PY/iface-check" agent-running "$K/procs/sleep"
run "$PY/iface-check" agent-running "$PY/alice"
mkdir -p "$W/broken" && cp -a "$A/." "$W/broken/" 2>/dev/null       # a copy of alice's folder: its .agent.sock is dead
printf 'aos_name: alice\nhello\n' > "$W/broken/state"                 # and its state is broken
run "$PY/iface-check" agent-running "$W/broken"

echo; echo "# 3. the state checker alone: a state without aos_pid, a folder, alice's real state"
grep -v '^aos_pid' "$A/state" > "$W/state-no-pid"
run agent-running/state "$W/state-no-pid"
mkdir -p "$W/state-dir"
run agent-running/state "$W/state-dir"
run agent-running/state "$A/state"

echo; echo "# 4. iface-test: the fixture (fixtures makes ok/ bad/ why/)"
run "$PY/iface-test" agent-running fixtures

echo; echo "# 5. trap: a checker that lost its x bit quietly becomes a description"
mkdir -p "$W/fx" "$W/copy" && ./fixtures "$W/fx" && cp -a agent-running "$W/copy/" && chmod -x "$W/copy/agent-running/state"
run "$PY/iface-check" agent-running "$W/fx/bad/state-no-pid"
run "$PY/iface-check" "$W/copy/agent-running" "$W/fx/bad/state-no-pid"
run sh -c "'$PY/iface-ls' '$W/copy/agent-running' | grep '^state'"

echo; echo "# 6. stop alice and bob (ctl stop), then look at the slot"
run "$A/ctl" stop
run "$B/ctl" stop
if [ -e "$A" ]; then run "$PY/iface-check" agent-running "$A"; else echo "(K/procs/alice is gone: the kernel took the slot away)"; fi
