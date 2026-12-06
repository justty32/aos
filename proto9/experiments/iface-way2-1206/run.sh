#!/bin/bash
# run.sh: start a scratch kernel with alice and a sleep, then read the draft interface agent-running/ with iface-ls and measure real objects with iface-check; also shows two known traps. usage: ./run.sh > out.txt 2>&1
cd "$(dirname "$0")" || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
[ -z "$(env | grep '^AOS_')" ] || { echo "run.sh: AOS_ variables left" >&2; exit 2; }
export PYTHONDONTWRITEBYTECODE=1
umask 022
ME=$PWD; PY=$(cd ../../py && pwd)
SCR=$HOME/.aos/scratch/base-way2-1206; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/run-XXXXXX") || exit 2       # left in place on purpose (this line does not delete files)
K=$W/K; PIDS=()
stop() { for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null; done; wait 2>/dev/null; }
trap stop EXIT
short() { sed "s|$W/||g; s|$ME/||g; s|$PY/|py/|g; s|^aos_pid: [0-9]*$|aos_pid: <PID>|"; }
run() {  # run <command...>: print it, its output, its exit
  local out e
  out=$("$@" 2>&1); e=$?
  echo "\$ $*" | short
  [ -n "$out" ] && printf '%s\n' "$out" | short | sed 's/^/  /'
  echo "  -> $e"
}

echo "# 0. start: kernel K, K/exec sleep 60, K/exec alice (proto9/py/alice)"
"$PY/aos-kernel" "$K" 2>"$W/kernel.log" & PIDS+=("$!")
for i in $(seq 50); do [ -e "$K/exec" ] && break; sleep 0.1; done
"$K/exec" sleep 60 & PIDS+=("$!")
"$K/exec" "$PY/alice" 2>"$W/agent.log" & PIDS+=("$!")
for i in $(seq 50); do [ -e "$K/procs/alice/say" ] && [ -e "$K/procs/sleep" ] && break; sleep 0.1; done
P=$K/procs/alice
echo "\$ find P   (P = K/procs/alice, the running agent's folder)"
(cd "$P" && find . -mindepth 1 -printf '%M %P -> %l\n') | sed 's/ -> $//; s|/proc/[0-9]*$|/proc/<PID>|' | sort -k2 | short | sed 's/^/  /'
run cat "$P/state"

echo; echo "# 1. iface-ls: how the draft is read (runs nothing)"
run "$PY/iface-ls" agent-running

echo; echo "# 2. iface-check: the real running agent fits; other things do not"
run "$PY/iface-check" agent-running "$P"
run "$PY/iface-check" --run=no agent-running "$P"
run "$PY/iface-check" agent-running "$K/procs/sleep"
run "$PY/iface-check" agent-running "$PY/alice"

echo; echo "# 3. the state checker alone (rule 1): a state without aos_pid, a folder"
grep -v '^aos_pid' "$P/state" > "$W/state-no-pid"
run agent-running/state "$W/state-no-pid"
mkdir -p "$W/state-dir"
run agent-running/state "$W/state-dir"

echo; echo "# 4. trap: a checker that lost its x bit quietly becomes a description"
mkdir -p "$W/copy" && cp -a agent-running "$W/copy/" && chmod -x "$W/copy/agent-running/state"
mkdir -p "$W/fake" && cp -a "$P/." "$W/fake/" 2>/dev/null; printf 'hello\n' > "$W/fake/state"   # a copy of P whose state is wrong
run "$PY/iface-check" agent-running "$W/fake"
run "$PY/iface-check" "$W/copy/agent-running" "$W/fake"
run sh -c "'$PY/iface-ls' '$W/copy/agent-running' | grep '^state'"

echo; echo "# 5. stop"
run "$P/ctl" stop
