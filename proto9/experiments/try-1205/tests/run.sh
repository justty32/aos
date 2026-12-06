#!/bin/bash
# run.sh: bring the try-1205 set up (fake model), measure it by running interface files, talk to bob, watch its states, grow copies of it, kill bob (many times), kill the plain kernel, bring it down; --real adds one question to the real model. usage: tests/run.sh [--real] > tests/out.txt 2>&1
cd "$(dirname "$0")/.." || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
T=$PWD; I=$(cd ../iface-modules-1205 && pwd)/iface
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
. ../../py/tests/aos-home.sh "$W/home" || exit 2; IH=$AOS_HOME; unset AOS_HOME   # a scratch AOS_HOME, given only to interface files
show() { tr -d '\r' | sed "s|$W/||g; s|$T/||g; s|$CG0|CG|g; s/PID [0-9]*/PID N/g"; }
check() {  # check <what> <wanted exit> <command...>
  local what=$1 want=$2 out e; shift 2
  out=$("$@" 2>&1); e=$?
  echo "\$ $what"
  [ -n "$out" ] && printf '%s\n' "$out" | show | sed 's/^/  /'
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}
fits() {  # fits <object> <module name in iface-modules-1205, or a path> <wanted exit>: run the interface file on the object
  local i=$2; case $i in */*) ;; *) i=$I/$i ;; esac
  check "$(echo "$i" | show | sed "s|$I/|M/|") $(echo "$1" | show)" "$3" env AOS_HOME="$IH" "$i" "$1"
}
gone() { for i in $(seq 50); do kill -0 "$1" 2>/dev/null || return 0; sleep 0.1; done; return 1; }
pid_of() { readlink "$1/.aos/proc" | sed 's|/proc/||'; }

echo "# 0. up --fake: root kernel; llm kernel and plain kernel under it; bob (fsm agent) under the plain kernel"
check "try up --fake" 0 ./try --base "$W" up --fake
check "try ls" 0 ./try --base "$W" ls
check "ls R/procs" 0 ls "$R/procs"
check "ls R/procs/kernel/procs" 0 ls "$K/procs"
RP=$(cat "$W/root.pid"); KP=$(pid_of "$K"); LP=$(pid_of "$L"); BP=$(pid_of "$A")

echo; echo "# 1. interface files (M = iface-modules-1205/iface): kernels against kernel-release and DLC kernel-ns, the llm kernel against proc-demo and the draft llm-kernel, bob against agent-release and the draft fsm-agent"
fits "$R" kernel-release 0
fits "$K" kernel-release 0
fits "$L" proc-demo 0
fits "$L" "$T/iface/llm-kernel" 0
fits "$A" agent-release 0
fits "$A" "$T/iface/fsm-agent" 0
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
fits "$K" "$T/iface/llm-kernel" 1
fits "$L" kernel-release 1
fits "$A" kernel-release 1

echo; echo "# 2. walk: ask goes idle -> think (cells/think -> llm-ask -> llm kernel) -> tool (cells/tool -> tools/upper) -> think -> idle"
check "bob/state is written once: aos_name, aos_pid only" 0 sh -c "sed 's/^aos_pid: .*/aos_pid: N/' '$A/state'"
touch "$W/before-ask"; sleep 0.05
check "bob/ask 'Use the upper tool on hello aos'" 0 "$A/ask" "Use the upper tool on hello aos"
check "the answer came back through the tool" 0 sh -c "'$A/prompts' | grep -q '^3 tool: HELLO AOS$'"
check "bob's log: idle -> think -> tool -> think -> idle" 0 sh -c "grep -o '[a-z]* -([0-9]*)-> [a-z]*' '$W/log/bob.log' | head -4 | tr '\n' ' ' | grep -x 'idle -(0)-> think think -(11)-> tool tool -(0)-> think think -(0)-> idle '"
check "no file in bob's slot changed during the round (state neither)" 0 sh -c "[ -z \"\$(find '$A' -newer '$W/before-ask' ! -type s)\" ]"
check "bob/ctl state (idle)" 0 "$A/ctl" state
check "llm kernel ledger: 2 requests from bob's llm-ask" 0 sh -c "[ \$(wc -l < '$L/ledger.jsonl') = 2 ]"
check "llm-ask offered bob's 2 tools (what tool-ls listed) with each request" 0 sh -c "[ \$(grep -c '\"tools\": 2' '$L/ledger.jsonl') = 2 ]"
check "bob/say 'What time is it? Use the now tool.' (returns at once; prints a receipt id)" 0 sh -c "'$A/say' 'What time is it? Use the now tool.' >/dev/null"
check "0.3 s later bob/ctl state says think (the fake brain waits 0.5 s)" 0 sh -c "sleep 0.3; '$A/ctl' state | grep '^stage: think'"
check "a bit later the now tool's output and the answer are in prompts" 0 sh -c "for i in \$(seq 50); do '$A/prompts' | grep -q '^8 assistant: ' && '$A/prompts' | grep -q '^7 tool: 20' && exit 0; sleep 0.1; done; exit 1"
sleep 0.3
ctx() { cat /proc/$1/task/*/status | awk '/ctxt_switches/ {s += $2} END {print s}'; }
c0=$(ctx "$BP"); sleep 2; c1=$(ctx "$BP")
check "idle 2 s: no wake-ups (context switches of all its threads unchanged)" 0 test "$c0" = "$c1"
check "bob/ask 'third question' (no script for it: FAKE OK)" 0 "$A/ask" "third question"
check "bob/ask with no words on a terminal: usage, exit 2 (does not wait)" 2 timeout 5 script -qec "'$A/ask'" /dev/null
check "echo hi | bob/say (no words: read from the pipe)" 0 sh -c "echo hi | '$A/say' >/dev/null"
check "bob/ctl (no word: says which words it knows)" 2 "$A/ctl"
check "bob/ctl frob (unknown word)" 2 "$A/ctl" frob
check "R/procs_ctl kill nobody (a name not on the roster: already done)" 0 "$R/procs_ctl" kill nobody
check "bob/fsm.json is the table it walks" 0 python3 -c "import json,sys; t=json.load(open(sys.argv[1])); print(t['start'], ' '.join(t['states']))" "$A/fsm.json"

echo; echo "# 3. grow, only in a copy of the source folder: carl (brain = py/fake-llm: 'use NAME ARGS' calls a tool)"
mkcopy() {  # mkcopy <name> <llm>: a copy of bob/ with its links made absolute
  mkdir -p "$W/$1"; cp -a "$T/bob/." "$W/$1/"; rm -f "$W/$1/llm" "$W/$1/.aos/.exec"
  ln -s "$T/fsm-agent" "$W/$1/.aos/.exec"; ln -s "$2" "$W/$1/llm"; cp "$T/../../py/alice/tools/slow" "$T/../../py/alice/tools/slow.json" "$W/$1/tools/"
}
table() {  # table <name> <python that changes t>
  python3 -c "import json,sys; t=json.load(open(sys.argv[1])); $2; json.dump(t, open(sys.argv[1], 'w'))" "$W/$1/fsm.json"
}
startk() {  # startk <kernel dir> <name>: K/exec the copy, wait for say
  "$1/exec" "$W/$2" 2>>"$W/$2.log" & BGS+=($!)
  for i in $(seq 50); do [ -e "$1/procs/$2/say" ] && break; sleep 0.1; done
}
mkcopy carl "$T/../../py/fake-llm"
table carl 't["states"]["think"]["next"]["0"] = "mark"; t["states"]["mark"] = {"exec": "cells/mark", "next": "idle"}'
ln -s "$A" "$W/carl/tools/bob"
printf '{"name": "bob", "description": "Ask bob, the running fsm agent, one question.", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}\n' > "$W/carl/tools/bob.json"
startk "$R" carl; C=$R/procs/carl; CP=$(pid_of "$C")
check "(a) carl/ask 'plain' with cells/mark after think" 0 "$C/ask" plain
check "(a) mark wrote its line to the log and the walk went through it" 0 sh -c "grep -q 'mark: answered: answer to: plain' '$W/carl.log' && grep -q 'think -(0)-> mark' '$W/carl.log' && grep -q 'mark -(0)-> idle' '$W/carl.log'"
check "(c) carl/ask 'use bob {\"text\": \"hello from carl\"}' (tools/bob is a link to the running bob plus bob.json: call it = ask it)" 0 "$C/ask" 'use bob {"text": "hello from carl"}'
check "(c) bob's answer came back as carl's tool output" 0 sh -c "'$C/prompts' | grep -q 'tool: FAKE OK'"
printf '#!/bin/sh\necho ran > "%s/nodesc-ran"\n' "$W" > "$W/carl/tools/nodesc"; chmod +x "$W/carl/tools/nodesc"
check "carl/ask 'use nodesc {}' (a tool without nodesc.json does not fit the tool interface: no such tool, not run)" 0 sh -c "'$C/ask' 'use nodesc {}' | grep -q 'exited 127: tool-call: error: ToolMissing nodesc: no such tool' && [ ! -e '$W/nodesc-ran' ]"
check "carl/ask 'use slow {\"seconds\": \"x\"}' (args do not fit slow.json's inputSchema: exit 2, not run)" 0 sh -c "'$C/ask' 'use slow {\"seconds\": \"x\"}' | grep -q \"exited 2: tool-call: error: ArgumentsBad slow: args/seconds: 'x' is not of type 'number'\""
"$C/say" 'use slow {"seconds": 1}' >/dev/null; sleep 0.6; "$C/say" interjected >/dev/null
check "interjection: said while the tool ran, it is in the conversation before the next answer" 0 sh -c "for i in \$(seq 50); do '$C/prompts' | grep -q 'user: interjected' && '$C/prompts' | tail -1 | grep -q 'assistant: answer to:.*interjected' && exit 0; sleep 0.1; done; exit 1"
check "model fails (LLMFAIL): carl/ask exits 1" 1 "$C/ask" "LLMFAIL x"
"$C/say" 'use slow {"seconds": 5}' >/dev/null; sleep 0.6; KIDS=$(pgrep -P "$CP" | tr '\n' ' ')
check "procs_ctl kill carl while a tool runs" 0 "$R/procs_ctl" kill carl
check "carl's slot is gone" 1 test -e "$C"
check "carl and the cell and tool it was running are gone" 0 sh -c "for p in $CP $KIDS; do kill -0 \$p 2>/dev/null && exit 1; done; exit 0"
mkcopy dave "$T/../../py/fake-llm"
printf '#!/bin/sh\n# stamp: a cell that changes the conversation -- adds " [stamped]" to the last answer.\npython3 -c %s\n' \
  "'import json,sys; m=json.load(sys.stdin); m[-1][\"text\"] += \" [stamped]\"; print(json.dumps(m))'" > "$W/dave/cells/stamp"; chmod +x "$W/dave/cells/stamp"
printf '#!/bin/sh\n# junk: a broken cell -- prints something that is not a conversation.\ncat >/dev/null; echo oops\n' > "$W/dave/cells/junk"; chmod +x "$W/dave/cells/junk"
printf '#!/bin/sh\n# patch: a cell on the failure path that exits 0.\ncat >/dev/null\n' > "$W/dave/cells/patch"; chmod +x "$W/dave/cells/patch"
table dave 't["states"]["think"]["next"].update({"0": "stamp", "*": "patch"}); t["states"]["stamp"] = {"exec": "cells/stamp", "next": {"0": "idle", "*": "junk"}}; t["states"]["junk"] = {"exec": "cells/junk", "next": "idle"}; t["states"]["patch"] = {"exec": "cells/patch", "next": "idle"}'
startk "$R" dave; D=$R/procs/dave
check "(b) dave/ask 'plain': the stamp cell changed the answer" 0 sh -c "'$D/ask' plain | grep -x 'answer to: plain \[stamped\]'"
check "known hole: the model failed but a cell on that path exited 0, so ask exits 0 (the step before wait decides)" 0 "$D/ask" "LLMFAIL y"
check "dave/ctl stop" 0 "$D/ctl" stop
check "dave's slot is gone" 1 test -e "$D"
mkcopy erin "$T/../../py/fake-llm"
printf '#!/bin/sh\n# junk: a broken cell -- prints something that is not a conversation.\ncat >/dev/null; echo oops\n' > "$W/erin/cells/junk"; chmod +x "$W/erin/cells/junk"
table erin 't["states"]["think"]["next"]["0"] = "junk"; t["states"]["junk"] = {"exec": "cells/junk", "next": "idle"}'
startk "$R" erin; E=$R/procs/erin
check "a cell printing junk counts as 125; 'idle' takes only 0, so back to start; ask gets the failure (exit 1)" 1 "$E/ask" plain
check "the conversation was kept (the answer is still the last message)" 0 sh -c "'$E/prompts' | tail -1 | grep -q '^[0-9]* assistant: answer to: plain'"
check "the log says so" 0 sh -c "grep -q 'cells/junk: bad stdout' '$W/erin.log' && grep -q 'junk -(125)-> idle   (exit 125 is not in its next: back to start)' '$W/erin.log'"
check "SIGTERM erin while a tool runs: exits, slot gone" 0 sh -c "'$E/say' 'use slow {\"seconds\": 5}' >/dev/null; sleep 0.6; EP=\$(readlink '$E/.aos/proc' | sed 's|/proc/||'); kill -TERM \$EP; for i in \$(seq 50); do [ -e '$E' ] || exit 0; sleep 0.1; done; exit 1"
mkdir -p "$W/bad"; cp -a "$W/erin/." "$W/bad/"
echo '{"start": "idle", "states": {"idle": {"exec": "wait", "next": {"0": "nowhere"}}}}' > "$W/bad/fsm.json"
check "R/exec bad (next goes to a state that is not there)" 1 "$R/exec" "$W/bad"

echo; echo "# 4. kill bob three times, kill the plain kernel twice: everything under it goes each time"
for n in 1 2 3; do
  check "kill bob ($n)" 0 "$K/procs_ctl" kill bob
  check "bob's slot and process are gone ($n)" 0 sh -c "[ ! -e '$A' ] && for i in \$(seq 50); do kill -0 $BP 2>/dev/null || exit 0; sleep 0.1; done; exit 1"
  "$K/exec" "$T/bob" 2>>"$W/log/bob.log" & BGS+=($!); for i in $(seq 50); do [ -e "$A/say" ] && break; sleep 0.1; done
  BP=$(pid_of "$A")
done
for n in 1 2; do
  check "R/procs_ctl kill kernel ($n)" 0 "$R/procs_ctl" kill kernel
  check "ls R/procs ($n)" 0 ls "$R/procs"
  check "the plain kernel and bob are gone ($n)" 0 sh -c "for p in $KP $BP; do for i in \$(seq 50); do kill -0 \$p 2>/dev/null || break; sleep 0.1; done; kill -0 \$p 2>/dev/null && exit 1; done; exit 0"
  if [ $n = 1 ]; then
    "$R/exec" "$T/kernel" 2>>"$W/log/kernel.log" & BGS+=($!); for i in $(seq 50); do [ -e "$K/exec" ] && break; sleep 0.1; done
    "$K/exec" "$T/bob" 2>>"$W/log/bob.log" & BGS+=($!); for i in $(seq 50); do [ -e "$A/say" ] && break; sleep 0.1; done
    KP=$(pid_of "$K"); BP=$(pid_of "$A")
  fi
done
check "no aos-* cgroup left under the root kernel's but llm-kernel's" 0 sh -c "[ \$(ls -d '$CG0'/aos-$RP-* | wc -l) = 1 ]"
echo "## no writable cgroup (AOS_KERNEL_NO_CGROUP=1): a kernel that cannot fence"
AOS_KERNEL_NO_CGROUP=1 AOS_LLM_KERNEL=$L "$T/kernel" "$W/K2" 2>"$W/K2.log" & K2P=$!; BGS+=($K2P)
for i in $(seq 50); do [ -e "$W/K2/exec" ] && break; sleep 0.1; done
"$W/K2/exec" "$T/bob" 2>>"$W/K2-bob.log" & BGS+=($!); for i in $(seq 50); do [ -e "$W/K2/procs/bob/say" ] && break; sleep 0.1; done
B2P=$(pid_of "$W/K2/procs/bob")
check "K2 bob/ask works" 0 "$W/K2/procs/bob/ask" "Use the upper tool on hello aos"
check "K2/procs_ctl kill bob: refused, no writable cgroup" 1 "$W/K2/procs_ctl" kill bob
check "SIGTERM K2: it still takes bob down" 0 sh -c "kill -TERM $K2P; for i in \$(seq 50); do kill -0 $B2P 2>/dev/null || exit 0; sleep 0.1; done; exit 1"
check "K2 exits and its folder is gone" 0 sh -c "for i in \$(seq 50); do kill -0 $K2P 2>/dev/null || break; sleep 0.1; done; [ ! -e '$W/K2' ]"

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
  check "bob/ctl state" 0 "$A/ctl" state
  check "bob/ask '你是誰？' (real; the route adds Codex instructions, the role in the first user message should win)" 0 sh -c "'$A/ask' '你是誰？' | tee /dev/stderr | grep -qi bob"
  check "llm kernel status" 0 cat "$L/status"
  check "try down" 0 ./try --base "$W" down
fi

echo; echo "== $ok as wanted, $no not"
[ "$no" = 0 ]
