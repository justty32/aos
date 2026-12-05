#!/bin/bash
# run.sh: bring the try-1205 set up (fake model), measure it with aos-fits, talk to bob, watch its states, kill bob, kill the plain kernel, bring it down; --real adds one question to the real model. usage: tests/run.sh [--real] > tests/out.txt 2>&1
cd "$(dirname "$0")/.." || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
T=$PWD; F=$(cd ../iface-modules-1205 && pwd)/fits
mkdir -p "$HOME/.aos/scratch/try-1205"
W=$(mktemp -d "$HOME/.aos/scratch/try-1205/test-XXXXXX") || exit 2
R=$W/root; K=$R/procs/kernel; A=$K/procs/bob; L=$R/procs/llm-kernel
CG0=/sys/fs/cgroup$(sed -n 's/^0:://p' /proc/self/cgroup)
cleanup() {
  [ -f "$W/root.pid" ] && ./try --base "$W" down >/dev/null 2>&1
  for p in "${BGS[@]}"; do kill "$p" 2>/dev/null; done
  rm -rf "$W"
}
trap cleanup EXIT
BGS=(); ok=0; no=0
show() { tr -d '\r' | sed "s|$W/||g; s|$T/||g; s|$CG0|CG|g; s/PID [0-9]*/PID N/g"; }
check() {  # check <what> <wanted exit> <command...>
  local what=$1 want=$2 out e; shift 2
  out=$("$@" 2>&1); e=$?
  echo "\$ $what"
  [ -n "$out" ] && printf '%s\n' "$out" | show | sed 's/^/  /'
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}
fits() { check "fits $(echo "$1" | show) $(echo "$2" | show)" "$3" "$F" "$1" "$2"; }   # fits <object> <module> <wanted exit>
gone() { for i in $(seq 50); do kill -0 "$1" 2>/dev/null || return 0; sleep 0.1; done; return 1; }
pid_of() { readlink "$1/.aos/proc" | sed 's|/proc/||'; }

echo "# 0. up --fake: root kernel; llm kernel and plain kernel under it; bob (fsm agent) under the plain kernel"
check "try up --fake" 0 ./try --base "$W" up --fake
check "try ls" 0 ./try --base "$W" ls
check "ls R/procs" 0 ls "$R/procs"
check "ls R/procs/kernel/procs" 0 ls "$K/procs"
RP=$(cat "$W/root.pid"); KP=$(pid_of "$K"); LP=$(pid_of "$L"); BP=$(pid_of "$A")

echo; echo "# 1. aos-fits: kernels against kernel-release and DLC kernel-ns, the llm kernel against proc-demo and the draft llm-kernel, bob against agent-release and the draft fsm-agent"
fits "$R" kernel-release 0
fits "$K" kernel-release 0
fits "$L" proc-demo 0
fits "$L" "$T/iface/llm-kernel.schema.json" 0
fits "$A" agent-release 0
fits "$A" "$T/iface/fsm-agent.schema.json" 0
fits "$T/bob" agent-src-demo 0
echo "## DLC: kernel-ns (K/ns), proc-state (state with aos_name, aos_pid), agent-decl (.aos/decl a readable file, one JSON object)"
fits "$R" kernel-ns 0
fits "$K" kernel-ns 0
fits "$L" proc-state 0
fits "$A" proc-state 0
fits "$A" agent-decl 0
check "R/ns is empty (procs here see the kernel's own world)" 0 sh -c "[ ! -s '$R/ns' ] && [ -r '$R/ns' ]"
check "llm kernel state" 0 sh -c "sed 's/^aos_pid: .*/aos_pid: N/' '$L/state'"
check "llm kernel ctl frob (it knows no word)" 2 "$L/ctl" frob
check "bob's .aos/decl is one JSON object" 0 python3 -c "import json,sys; assert isinstance(json.load(open(sys.argv[1])), dict)" "$A/.aos/decl"
fits "$K" "$T/iface/llm-kernel.schema.json" 1
fits "$L" kernel-release 1
fits "$A" kernel-release 1

echo; echo "# 2. talk: ask goes bob -> llm-ask -> llm kernel (fake script) -> tool upper -> llm kernel -> answer"
check "bob/ask 'Use the upper tool on hello aos'" 0 "$A/ask" "Use the upper tool on hello aos"
check "the answer came back through the tool" 0 sh -c "'$A/prompts' | grep -q '^3 tool: HELLO AOS$'"
check "state: stage and trail" 0 grep -E '^(stage|trail):' "$A/state"
check "trail went idle think tool think answer idle" 0 grep -q '^trail: idle think tool think answer idle$' "$A/state"
check "llm kernel ledger: 2 requests from bob's llm-ask" 0 sh -c "[ \$(wc -l < '$L/ledger.jsonl') = 2 ]"
check "bob/say 'What time is it? Use the now tool.' (returns at once; prints a receipt id)" 0 sh -c "'$A/say' 'What time is it? Use the now tool.' >/dev/null"
check "0.3 s later bob is thinking (the fake brain waits 0.5 s)" 0 sh -c "sleep 0.3; grep '^stage: think' '$A/state'"
check "a bit later the now tool's output is in prompts" 0 sh -c "for i in \$(seq 50); do '$A/prompts' | grep -q '^7 tool: 20' && exit 0; sleep 0.1; done; exit 1"
check "bob/ask 'third question' (no script for it: FAKE OK)" 0 "$A/ask" "third question"
check "bob/ask with no words on a terminal: usage, exit 2 (does not wait)" 2 timeout 5 script -qec "'$A/ask'" /dev/null
check "echo hi | bob/say (no words: read from the pipe)" 0 sh -c "echo hi | '$A/say' >/dev/null"
check "bob/ctl (no word: says which words it knows)" 2 "$A/ctl"
check "bob/ctl frob (unknown word)" 2 "$A/ctl" frob
check "R/procs_ctl kill nobody (a name not on the roster: already done)" 0 "$R/procs_ctl" kill nobody
check "bob/fsm.json is the table it runs" 0 python3 -c "import json,sys; t=json.load(open(sys.argv[1])); print(t['start'], ' '.join(t['states']))" "$A/fsm.json"

echo; echo "# 3. kill bob, start it again, kill the plain kernel: everything under it goes"
check "R/procs/kernel/procs_ctl kill bob" 0 "$K/procs_ctl" kill bob
check "bob's slot is gone" 1 test -e "$A"
check "bob's process is gone" 0 gone "$BP"
"$K/exec" "$T/bob" 2>>"$W/bob2.log" & BGS+=($!)
for i in $(seq 50); do [ -e "$A/say" ] && break; sleep 0.1; done
BP=$(pid_of "$A")
check "bob is back (K/exec bob)" 0 test -e "$A/say"
check "R/procs_ctl kill kernel" 0 "$R/procs_ctl" kill kernel
check "ls R/procs (only llm-kernel left)" 0 ls "$R/procs"
check "the plain kernel's process is gone" 0 gone "$KP"
check "bob's process is gone with it" 0 gone "$BP"
check "no aos-* cgroup left under the root kernel's but llm-kernel's" 0 sh -c "[ \$(ls -d '$CG0'/aos-$RP-* | wc -l) = 1 ]"

echo; echo "# 4. the table is data: a bad fsm.json is refused; a path cell runs as a program"
mkdir -p "$W/bad" "$W/carl/cells"
cp -a "$T/bob/." "$W/bad/"; rm -f "$W/bad/llm" "$W/bad/.aos/.meta/call"
ln -s "$T/fsm-agent" "$W/bad/.aos/.meta/call"; ln -s "$T/llm-ask" "$W/bad/llm"
echo '{"start": "idle", "states": {"idle": {"exec": "wait", "next": {"0": "nowhere"}}}}' > "$W/bad/fsm.json"
check "R/exec bad (next goes to a state that is not there)" 1 "$R/exec" "$W/bad"
cp -a "$W/bad/." "$W/carl/"
printf '#!/bin/sh\n# mark: a path cell -- leaves a file in P and exits 0.\ndate +%%s > answered\n' > "$W/carl/cells/mark"; chmod +x "$W/carl/cells/mark"
python3 - "$T/bob/fsm.json" "$W/carl/fsm.json" <<'EOF'
import json, sys
t = json.load(open(sys.argv[1]))
t["states"]["answer"]["next"] = "mark"
t["states"]["mark"] = {"exec": "cells/mark", "next": "idle"}
json.dump(t, open(sys.argv[2], "w"))
EOF
"$R/exec" "$W/carl" 2>>"$W/carl.log" & BGS+=($!)
C=$R/procs/carl
for i in $(seq 50); do [ -e "$C/say" ] && break; sleep 0.1; done
check "carl/ask 'Use the upper tool on x' (answer -> mark -> idle)" 0 "$C/ask" "Use the upper tool on x"
check "carl's path cell ran in its slot (after answer)" 0 sh -c "for i in \$(seq 50); do [ -s '$C/answered' ] && exit 0; sleep 0.1; done; exit 1"
check "carl trail" 0 grep '^trail:' "$C/state"
check "carl/ctl stop" 0 "$C/ctl" stop
check "carl's slot is gone" 1 test -e "$C"

echo; echo "# 5. down: the root kernel takes the llm kernel with it"
check "try down" 0 ./try --base "$W" down
check "root folder is gone" 1 test -e "$R"
check "root kernel and llm kernel processes are gone" 0 sh -c "! kill -0 $RP 2>/dev/null && ! kill -0 $LP 2>/dev/null"
check "no aos-$RP-* cgroup left" 0 sh -c "! ls -d '$CG0'/aos-$RP-* 2>/dev/null"
check "try ls (not up)" 1 ./try --base "$W" ls

if [ "$1" = "--real" ]; then
  echo; echo "# 6. real model (chatgpt-gpt-6-luna-nothink through the local LiteLLM, at most 5 requests)"
  check "try up --limit 5" 0 ./try --base "$W" up --limit 5
  check "bob/ask (real)" 0 "$A/ask" "Use the upper tool on 'hello aos', then tell me what it returned."
  check "trail" 0 grep '^trail:' "$A/state"
  check "bob/ask '你是誰？' (real; the route adds Codex instructions, the role in the first user message should win)" 0 sh -c "'$A/ask' '你是誰？' | tee /dev/stderr | grep -qi bob"
  check "llm kernel status" 0 cat "$L/status"
  check "try down" 0 ./try --base "$W" down
fi

echo; echo "== $ok as wanted, $no not"
[ "$no" = 0 ]
