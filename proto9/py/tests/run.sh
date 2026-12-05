#!/bin/bash
# run.sh: start a kernel, a sleep and the alice agent from proto9/py, measure them with aos-fits against the demo, test and release modules, try ctl, kill, clean up. usage: tests/run.sh > tests/out.txt 2>&1
cd "$(dirname "$0")/.." || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
PY=$PWD; F=$(cd ../experiments/iface-modules-1205 && pwd)/fits
mkdir -p "$HOME/.aos/scratch/py-release-1205"
W=$(mktemp -d "$HOME/.aos/scratch/py-release-1205/run-XXXXXX") || exit 2
K=$W/K; PIDS=()
cleanup() {
  for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null; done
  wait 2>/dev/null
  rm -rf "$W"
}
trap cleanup EXIT
ok=0; no=0
show() { sed "s|$W/||g; s|$PY/||g"; }
check() {  # check <what> <wanted exit> <command...>
  local what=$1 want=$2 out e; shift 2
  out=$("$@" 2>&1); e=$?
  echo "\$ $what"
  [ -n "$out" ] && printf '%s\n' "$out" | show | sed 's/^/  /'
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}
fits() { check "fits $(echo "$1" | show) $2" "$3" "$F" "$1" "$2"; }   # fits <object> <module> <wanted exit>

echo "# 0. start: a root kernel K, then K/exec sleep 60, K/exec alice (its source folder)"
./aos-kernel "$K" 2>"$W/kernel.log" & KP=$!; PIDS+=("$KP")
for i in $(seq 50); do [ -e "$K/exec" ] && break; sleep 0.1; done
"$K/exec" sleep 60 & PIDS+=("$!")
"$K/exec" "$PY/alice" 2>"$W/agent.log" & PIDS+=("$!")
for i in $(seq 50); do [ -e "$K/procs/alice/say" ] && [ -e "$K/procs/sleep" ] && break; sleep 0.1; done
APID=$(sed -n 's/^aos_pid: //p' "$K/procs/alice/state"); SPID=$(readlink "$K/procs/sleep/.aos/proc"); SPID=${SPID#/proc/}
echo "\$ ls -A K K/procs K/procs/alice"
ls -A "$K" "$K/procs" "$K/procs/alice" | show | sed 's/^/  /'

echo; echo "# 1. demo: the four modules fit (want 0)"
fits "$K" kernel-demo 0
fits "$K/procs/sleep" proc-demo 0
fits "$K/procs/alice" proc-demo 0
fits "$PY/alice" agent-src-demo 0
fits "$K/procs/alice" agent-demo 0

echo; echo "# 2. demo: things that should not fit (want 1)"
fits "$PY/alice" agent-demo 1               # a source folder is not running
fits "$K/procs/sleep" agent-demo 1          # a plain program is no agent
fits "$K/procs/sleep" kernel-demo 1
mkdir -p "$W/Kbad/procs"; : > "$W/Kbad/exec"; chmod 644 "$W/Kbad/exec"
fits "$W/Kbad" kernel-demo 1                # exec not executable, no procs_ctl

echo; echo "# 3. demo: what the members do"
check "K/exec sh -c 'exit 3'" 3 "$K/exec" sh -c 'exit 3'
check "cat K/procs/alice/state" 0 sed 's/: [0-9][0-9]*$/: N/' "$K/procs/alice/state"
check "K/procs/alice/say hello" 0 sh -c "'$K/procs/alice/say' hello >/dev/null && echo '(an id)'"
check "K/procs/alice/ask 'use upper abc'" 0 "$K/procs/alice/ask" "use upper abc"
check "aos-call K/procs/alice hi   (calling a running agent = ask)" 0 ./aos-call "$K/procs/alice" hi
check "K/procs/alice/ask 'LLMFAIL x'   (the model fails: no answer)" 1 "$K/procs/alice/ask" "LLMFAIL x"
check "K/procs_ctl frob" 2 "$K/procs_ctl" frob

echo; echo "# 4. test and release: alice and K fit (want 0); a plain sleep stays proc-demo only (want 1)"
fits "$K/procs/alice" proc-test 0
fits "$K/procs/alice" agent-test 0
fits "$K/procs/alice" proc-release 0
fits "$K/procs/alice" agent-release 0
fits "$K" kernel-release 0
fits "$K/procs/sleep" proc-test 1
fits "$PY/alice" agent-test 1               # a source folder is not running
echo "## ctl: no word is required; a word it does not know = exit 2 and one line on stderr"
check "K/procs/alice/ctl frob   (a word it does not know)" 2 "$K/procs/alice/ctl" frob
check "K/procs/alice/ctl   (no word)" 2 "$K/procs/alice/ctl"
echo "## ctl stop, on a second alice: it ends after the step in hand, so its K/exec answers 0"
"$K/exec" "$PY/alice" 2>"$W/agent2.log" & A2=$!; PIDS+=("$A2")
for i in $(seq 50); do [ -e "$K/procs/alice-2/say" ] && break; sleep 0.1; done
A2PID=$(sed -n 's/^aos_pid: //p' "$K/procs/alice-2/state")
check "K/procs/alice-2/ctl stop" 0 "$K/procs/alice-2/ctl" stop
wait "$A2"; e=$?
check "wait <the K/exec of alice-2>   (its exit code)" 0 sh -c "exit $e"
check "test ! -e K/procs/alice-2" 0 test ! -e "$K/procs/alice-2"

echo; echo "# 5. kill: the cell is gone when procs_ctl answers 0"
check "K/procs_ctl kill sleep" 0 "$K/procs_ctl" kill sleep
check "test ! -e K/procs/sleep" 0 test ! -e "$K/procs/sleep"
check "K/procs_ctl kill alice" 0 "$K/procs_ctl" kill alice
check "test ! -e K/procs/alice" 0 test ! -e "$K/procs/alice"
check "K/procs_ctl kill alice   (not there = already done)" 0 "$K/procs_ctl" kill alice
check "ls -A K/procs   (empty)" 0 sh -c "[ -z \"\$(ls -A '$K/procs')\" ]"

echo; echo "# 6. clean up: SIGTERM the kernel; no process left"
kill "$KP"; wait 2>/dev/null
check "ps -p <kernel, the exec calls, sleep, both alices>   (none left)" 1 ps -o pid= -p "$(IFS=,; echo "${PIDS[*]},$SPID,$APID,$A2PID")"
PIDS=()
check "test ! -e K   (the kernel took its folder down)" 0 test ! -e "$K"
echo "## agent log (times replaced)"
sed 's/^agent\[[0-9]*\] [0-9.]*/agent[PID] T/' "$W/agent.log" | show | sed 's/^/  /'
echo "## agent log of alice-2"
sed 's/^agent\[[0-9]*\] [0-9.]*/agent[PID] T/' "$W/agent2.log" | show | sed 's/^/  /'

echo; echo "$ok as wanted, $no not"
[ "$no" = 0 ]
