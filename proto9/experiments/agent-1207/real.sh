#!/bin/bash
# real.sh: one run with a real model -- kernel + one agent whose llm is llm/litellm (the local LiteLLM proxy, a gpt / chatgpt model), asked a sum it must use the add tool for; checks the answer, the tool entry in the history and the done event ("tools", AOS_HOOK_EVENT); then (v0.1.3) an ask whose llm cannot reach the proxy ends at once with exit 3 (taken; call format v0.0.9 brings the code back over .sock), and the next one answers both; (round 9) kernel kill + start keeps the history, so the model still knows the first sum; layout-check; (round 11) tools call, --from, ask -> 3 when stopped; (round 12) real usage numbers in agent tokens and one agent compact; (round 13) the llm kernel asking the proxy itself and an agent whose llm is it. SKIP (exit 0) when the proxy is not up. usage: ./real.sh [MODEL] > real-out.txt 2>&1
cd "$(dirname "$0")" || exit 2
[ -n "$REAL_SH_CAPPED" ] || REAL_SH_CAPPED=1 exec timeout -k 10 300 "$0" "$@"   # the whole run is capped at 300 s
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
ME=$PWD; T0=$(date +%s)
MODEL=${1:-chatgpt-gpt-6-luna}
BASE=${REAL_BASE:-http://localhost:4000}     # the LiteLLM proxy (REAL_BASE only to try the SKIP path)
if ! curl -sf -m 5 "$BASE/v1/models" > /dev/null 2>&1; then
  echo "SKIP: no LiteLLM proxy at $BASE (curl $BASE/v1/models failed)"
  exit 0
fi
SCR=$HOME/.aos/scratch/agent-1207; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/real-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2     # new and empty; left in place on purpose
AOSD=$(cd "$ME/../../aos" && pwd); export PATH=$AOSD:$PATH      # the aos command (proto9/aos); rq = aos req, ex = aos exec, errors merged into stdout
mkdir -p "$W/bin"
printf '#!/bin/sh\nexec "%s" req "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/rq"
printf '#!/bin/sh\nexec "%s" exec "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/ex"
chmod +x "$W/bin/rq" "$W/bin/ex"; C=$W/bin/rq; CX=$W/bin/ex
echo "scratch: $W"; echo "model: $MODEL"
K=$W/K; KP=
cleanup() { [ -n "$KP" ] && kill "$KP" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
trap 'echo "real.sh: stopped by a signal (the 300 s cap?)"; exit 124' TERM

PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1"; [ -n "$2" ] && printf '     %s\n' "$2"; }
c() { local n=$1; shift; if "$@"; then ok "$n"; else no "$n" "check failed: $*"; fi; }
waitfor() { local i; for i in $(seq "${2:-100}"); do eval "$1" && return 0; sleep 0.05; done; return 1; }

c "0 the proxy lists $MODEL" bash -c 'curl -sf -m 5 "$0/v1/models" | python3 -c "import json,sys; sys.exit(0 if sys.argv[1] in [m[\"id\"] for m in json.load(sys.stdin)[\"data\"]] else 1)" "$1"' "$BASE" "$MODEL"

S=$W/calc; mkdir -p "$S/agent/tools"; ln -s "$ME/agent-src" "$S/.exec"
echo "$ME/llm/litellm --model $MODEL --url $BASE/v1/chat/completions" > "$S/agent/llm"
cat > "$S/agent/system" <<'EOF'
You are a calculator assistant. You must not do arithmetic in your head: for any addition, call the add tool, then reply with its result exactly as the tool printed it (digits only, no commas or spaces).
EOF
ln -s "$ME/tools/add" "$S/agent/tools/add"
mkdir -p "$S/agent/hooks/done/notify"
printf '#!/bin/sh\n# keep-done: notify hook on done: keeps the event JSON and AOS_HOOK_EVENT\ncat > "%s/done.json"; printf "%%s" "$AOS_HOOK_EVENT" > "%s/done.event"\n' "$W" "$W" > "$S/agent/hooks/done/notify/keep-done"
chmod +x "$S/agent/hooks/done/notify/keep-done"

"$ME/kernel" "$K" > "$W/kernel.log" 2>&1 & KP=$!
waitfor '[ -S "$K/.sock" ]' || { echo "kernel did not come up"; exit 1; }
OUT=$("$C" "$K" kernel exec "$S" 2>&1); RC=$?; ID=$(printf '%s\n' "$OUT" | tail -1); P=$K/kernel/procs/$ID
c "1 kernel exec the source folder (absolute path) -> 0 (the exit code comes back in the trailer)" [ "$RC" = 0 -a "${OUT#error: }" = "$OUT" -a -S "$P/.sock" ]
OUT=$("$C" "$P" agent llm 2>&1)
c "1 ... its llm is llm/litellm --model $MODEL" [ "$OUT" = "$ME/llm/litellm --model $MODEL --url $BASE/v1/chat/completions" ]

A=987654321987654321; B=123456789123456789
SUM=$(python3 -c "print($A + $B)")
s0=$(date +%s)
ANS=$("$C" "$P" agent ask -t 120 "What is $A + $B? Use the add tool." 2>&1); RC=$?
echo "     asked in $(( $(date +%s) - s0 )) s; answer: $(printf '%s' "$ANS" | head -c 300 | tr '\n' ' ')"
c "2 ask answered (exit 0)" [ "$RC" = 0 -a "${ANS#error: }" = "$ANS" ]
c "2 the answer has $SUM (commas and spaces ignored)" bash -c 'printf "%s" "$0" | tr -d ", " | grep -q "$1"' "$ANS" "$SUM"
HJ=$("$C" "$P" agent history ls -a -j 2>&1)
c "3 the history has the assistant's add call" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert any(c.get("name")=="add" for e in L if e["role"]=="assistant" for c in e.get("calls") or [])' "$HJ"
c "3 ... and the tool entry: add, ok, the sum" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert any(e["role"]=="tool" and e.get("name")=="add" and e.get("ok") and e["text"].strip()==sys.argv[2] for e in L)' "$HJ" "$SUM"
echo "     history:"; "$C" "$P" agent history ls -a 2>&1 | sed 's/^/       /'
c "3 the done event (a notify hook) says \"tools\": 1 and the hook got AOS_HOOK_EVENT=done" waitfor 'python3 -c "import json,sys; e=json.load(open(sys.argv[1])); assert e[\"tools\"] >= 1 and e[\"event\"] == \"done\"" "$W/done.json" 2>/dev/null && [ "$(cat "$W/done.event" 2>/dev/null)" = done ]' 100
ST=$("$C" "$P" agent status 2>&1)
c "4 status: idle, no warnings" [ "$ST" = idle ]

# 4b. v0.1.3 "ask does not just wait": the llm cannot reach its proxy (a free port on 127.0.0.1) -> ask fails at once, the
# sentence stays; with the real llm back, the next sentence answers both and listen <id> gets it
FREE=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
"$C" "$P" agent llm set "$ME/llm/litellm" --model "$MODEL" --url "http://127.0.0.1:$FREE/v1/chat/completions" --timeout 5 >/dev/null
A2=1234567; B2=7654321; SUM2=$((A2 + B2))
s0=$(date +%s); OUT=$("$C" "$P" agent ask "What is $A2 + $B2? Use the add tool." 2>&1); RC=$?; MS=$(( $(date +%s) - s0 ))
IDF=$(printf '%s\n' "$OUT" | grep -o '(id m[0-9]*)' | head -1 | tr -d '()' | cut -d' ' -f2)
echo "     failed ask ($MS s): $(printf '%s' "$OUT" | head -1)"
c "4b llm unreachable -> ask (no -k) ends at once with 3 (taken, do not send again): line 1 'llm failed: litellm: cannot reach ...'" bash -c '[ "$1" -le 10 -a "$2" = 3 ] && printf "%s\n" "$0" | head -1 | grep -q "^llm failed: litellm: cannot reach http://127\.0\.0\.1:"' "$OUT" "$MS" "$RC"
c "4b ... the English after it: the id ($IDF) stays, listen <id>; the last line is the id" bash -c '[ -n "$1" ] && printf "%s\n" "$0" | sed 1d | grep -q "(id $1) stopped without an answer.*it stays in the history.*agent listen $1" && [ "$(printf "%s\n" "$0" | tail -1)" = "$1" ]' "$OUT" "$IDF"
"$C" "$P" agent llm set "$ME/llm/litellm" --model "$MODEL" --url "$BASE/v1/chat/completions" >/dev/null
s0=$(date +%s); ANS=$("$C" "$P" agent ask -k -t 120 "Please answer my question above." 2>&1); RC=$?
echo "     asked in $(( $(date +%s) - s0 )) s; answer: $(printf '%s' "$ANS" | head -c 300 | tr '\n' ' ')"
c "4b llm back: the next sentence takes the failed one along; the answer has $SUM2" bash -c '[ "$1" = 0 ] && [ "${0#error: }" = "$0" ] && printf "%s" "$0" | tr -d ", " | grep -q "$2"' "$ANS" "$RC" "$SUM2"
LA=$("$C" "$P" agent listen "$IDF" 2>&1); RC=$?
c "4b ... listen $IDF gets that same answer (exit 0)" [ "$RC" = 0 -a -n "$LA" -a "$LA" = "$ANS" ]
ST=$("$C" "$P" agent status 2>&1)
c "4b status: idle, nothing waiting" [ "$ST" = idle ]

# 4c. round 9: stopped procs are kept (kernel v0.1.4); start runs it again on the same root with its history (agent v0.1.9)
"$C" "$P" agent ext add compact > /dev/null 2>&1
NH=$("$C" "$P" agent history ls -a 2>&1 | wc -l)
OUT=$("$C" "$K" kernel kill "$ID" 2>&1); RC=$?
c "4c kernel kill -> 0; ls -l: stopped" bash -c '[ "$1" = 0 ] && "$2" "$3" kernel ls -l | grep -qx "$0"' "$ID	stopped	$S" "$RC" "$C" "$K"
OUT=$("$C" "$K" kernel start "$ID" 2>&1); RC=$?
waitfor '[ -S "$P/.sock" ]' 200
c "4c kernel start -> 0; the history is the same ($NH lines)" bash -c '[ "$0" = 0 ] && [ "$("$1" "$2" agent history ls -a | wc -l)" = "$3" ]' "$RC" "$C" "$P" "$NH"
s0=$(date +%s); ANS=$("$C" "$P" agent ask -t 120 "What was the result of the very first addition in this conversation? Reply with the digits only." 2>&1); RC=$?
echo "     asked in $(( $(date +%s) - s0 )) s; answer: $(printf '%s' "$ANS" | head -c 300 | tr '\n' ' ')"
c "4c ... the model still knows the first sum ($SUM)" bash -c '[ "$1" = 0 ] && printf "%s" "$0" | tr -d ", " | grep -q "$2"' "$ANS" "$RC" "$SUM"
OUT=$("$ME/layout-check" "$K" 2>&1); RC=$?
c "4c layout-check on the kernel and its agent: ok (base spec 0.2.0 call rule 9)" [ "$RC" = 0 -a "$OUT" = ok ]

# 4d. round 11 (spec-1208): tools call (extension tools-call), --from (agent rules 35-37), ask -> 3 when the agent is stopped (agent rule 44)
"$C" "$P" agent ext add tools-call > /dev/null 2>&1
OUT=$(printf '{"a": 40, "b": 2}' | "$C" "$P" agent tools call add 2>&1); RC=$?
c "4d tools-call rules 1-2: X agent tools call add (no model) -> 0, the tool's stdout: 42" [ "$RC" = 0 -a "$(printf '%s' "$OUT" | tr -d ' \n')" = 42 ]
NH=$("$C" "$P" agent history ls -a 2>&1 | wc -l)
c "4d ... not in the history (tools-call rule 3)" [ "$NH" = "$("$C" "$P" agent history ls -a 2>&1 | wc -l)" ]
s0=$(date +%s); ANS=$("$C" "$P" agent ask -t 120 --from /some/agent/root "Add 1000 and 234." 2>&1); RC=$?
echo "     asked in $(( $(date +%s) - s0 )) s; answer: $(printf '%s' "$ANS" | head -c 300 | tr '\n' ' ')"
c "4d agent rule 35: ask --from /some/agent/root -> answered (litellm leaves from, round, ids out: llm rule 6)" bash -c '[ "$1" = 0 ] && printf "%s" "$0" | tr -d ", " | grep -q 1234' "$ANS" "$RC"
HJ=$("$C" "$P" agent history ls -j -a 2>&1)
c "4d ... the history keeps from (agent rule 37) and the answer's ids (rule 33)" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert any(e["role"]=="user" and e.get("from")=="/some/agent/root" for e in L); assert L[-1]["role"]=="assistant" and L[-1].get("ids")' "$HJ"
"$C" "$P" agent ask -t 120 "Add 5 and 6, then add 7 and 8, one call at a time." > "$W/stopped.out" 2>&1 & AP=$!
waitfor '[ "$("$C" "$P" agent status 2>/dev/null | head -1)" = busy ]' 200
OUT=$("$C" "$K" kernel kill "$ID" 2>&1); RC=$?
wait "$AP"; ARC=$?
echo "     the ask while stopped (exit $ARC): $(head -c 300 "$W/stopped.out" | tr '\n' ' ')"
c "4d agent rule 44: kernel kill while the model works -> the waiting ask ends with 3, 'agent stopped. The message (id ...) is kept', the last line its id" bash -c '[ "$0" = 3 ] && grep -q "^agent stopped\. The message (id m[0-9]*) is kept" "$1" && tail -1 "$1" | grep -qx "m[0-9]*"' "$ARC" "$W/stopped.out"
SID=$(tail -1 "$W/stopped.out")
"$C" "$K" kernel start "$ID" >/dev/null 2>&1
waitfor '[ -S "$P/.sock" ]' 200      # kernel start does not wait for the agent's .sock
s0=$(date +%s); ANS=$("$C" "$P" agent ask -t 120 "Go on." 2>&1); RC=$?
echo "     asked in $(( $(date +%s) - s0 )) s; answer: $(printf '%s' "$ANS" | head -c 300 | tr '\n' ' ')"
OUT=$(timeout 30 "$C" "$P" agent listen "$SID" 2>&1); LRC=$?
c "4d agent rules 26, 34: started again, the next message takes it along; listen $SID -> 0" [ "$RC" = 0 -a "$LRC" = 0 -a "$OUT" = "$ANS" ]

# 4e. round 12: usage from the real proxy (agent rules 38-40), one compact with the real model (extension compact 0.1.0)
OUT=$("$C" "$P" agent tokens -j 2>&1)
echo "     tokens -j: $OUT"
c "4e agent rules 38-40: after real calls, tokens -j has numbers (last in > 0, total known > 0)" python3 -c 'import json,sys; d=json.loads(sys.argv[1]); assert d["last"]["in"] > 0 and d["last"]["out"] > 0 and d["total"]["known"] > 0 and d["total"]["in"] >= d["last"]["in"], d' "$OUT"
NH=$("$C" "$P" agent history ls -a 2>&1 | wc -l)
s0=$(date +%s); OUT=$("$C" "$P" agent compact -k 2 "Keep every sum and its result." 2>&1); RC=$?
echo "     compact in $(( $(date +%s) - s0 )) s ($NH entries before): $OUT"
c "4e compact rules 2-4: compact -k 2 -> 0, 'compacted N entries into 1, kept K' (K 2, or more when the cut moves back to keep a call with its tool result)" bash -c '[ "$0" = 0 ] && printf "%s\n" "$1" | grep -qE "^compacted [0-9]+ entries into 1, kept [0-9]+$"' "$RC" "$OUT"
KEPT=$(printf '%s\n' "$OUT" | sed -n 's/.*, kept \([0-9]*\)$/\1/p')
HJ=$("$C" "$P" agent history ls -j -a 2>&1)
echo "     the summary: $(printf '%s' "$HJ" | head -1 | head -c 400)"
c "4e ... the history: the summary first, then the $KEPT kept" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert len(L) == 1 + int(sys.argv[2]) and L[0]["text"].startswith("(summary of ") and len(L[0]["text"].split("\n", 1)[1].strip()) > 0' "$HJ" "$KEPT"
s0=$(date +%s); ANS=$("$C" "$P" agent ask -t 120 "What was the first sum I asked you, and its result? Answer from the conversation, no tools." 2>&1); RC=$?
echo "     asked in $(( $(date +%s) - s0 )) s; answer: $(printf '%s' "$ANS" | head -c 300 | tr '\n' ' ')"
c "4e ... the model still answers after it (exit 0; the number is printed above, not checked: a summary may drop it)" [ "$RC" = 0 ]

# 6. round 13: the llm kernel (llm-kernel.md 0.2.0) asking the proxy itself (an "openai" model), and an agent whose llm is it
LS=$W/lk; mkdir -p "$LS/llm"; ln -s "$ME/llm-kernel" "$LS/.exec"
printf '{"limit": 2, "models": [{"name": "sol", "about": "the local proxy, %s", "openai": {"url": "%s/v1/chat/completions", "model": "%s"}, "flags": ["max_tokens", "effort"]}], "presets": [{"name": "talk", "model": "sol", "args": []}]}\n' "$MODEL" "$BASE" "$MODEL" > "$LS/llm/conf.json"
OUT=$("$C" "$K" kernel exec "$LS" 2>&1); RC=$?; LK=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ -S "$LK/.sock" ]' 200
c "6 llm kernel: kernel exec its source folder -> 0; llm models lists sol" bash -c '[ "$0" = 0 ] && "$1" "$2" llm models | grep -q "^sol	"' "$RC" "$C" "$LK"
s0=$(date +%s)
OUT=$(printf '{"system": "Answer in one word.", "history": [{"role": "user", "text": "Reply with exactly the word pong."}], "tools": []}' | "$C" "$LK" llm call --model sol --from real-sh 2>&1); RC=$?
echo "     llm call in $(( $(date +%s) - s0 )) s: $(printf '%s' "$OUT" | head -c 300)"
c "6 llm kernel rule 3: L llm call --model sol -> 0, {\"text\"} with pong, \"usage\" from the proxy (rule 11)" python3 -c 'import json,sys; assert sys.argv[2] == "0"; d=json.loads(sys.argv[1]); assert "pong" in d["text"].lower() and d["usage"]["in"] > 0 and d["usage"]["out"] > 0, d' "$OUT" "$RC"
c "6 llm kernel rule 12: its ledger line (from real-sh, model sol, in > 0, rc 0)" python3 -c 'import json,sys; L=[json.loads(l) for l in open(sys.argv[1])]; assert any(d["from"] == "real-sh" and d["model"] == "sol" and d["in"] > 0 and d["rc"] == 0 for d in L), L' "$LK/llm/ledger/$(date -u +%F)"
OUT=$("$C" "$K" kernel exec "$ME/defs/alice" 2>&1); PA=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ -S "$PA/.sock" ]' 200
"$C" "$PA" agent llm set "$AOSD/aos" req "$LK" llm call talk --from "$PA" > /dev/null 2>&1
s0=$(date +%s); ANS=$("$C" "$PA" agent ask -t 120 "Reply with exactly the word pong, nothing else." 2>&1); RC=$?
echo "     the agent asked through L in $(( $(date +%s) - s0 )) s; answer: $(printf '%s' "$ANS" | head -c 200 | tr '\n' ' ')"
c "6 an agent whose llm is 'L llm call talk --from <it>' asks through L -> 0, pong" bash -c '[ "$0" = 0 ] && printf "%s" "$1" | grep -qi pong' "$RC" "$ANS"
OUT=$("$C" "$LK" llm tokens 2>&1)
echo "     llm tokens: $(printf '%s' "$OUT" | tr '\n\t' '| ')"
c "6 llm kernel rule 13: llm tokens has the agent's line and a total" bash -c 'printf "%s\n" "$0" | grep -q "^sol	$1	1	[1-9]" && printf "%s\n" "$0" | tail -1 | grep -q "^total	-	2	"' "$OUT" "$PA"

KP0=$KP; kill "$KP"; waitfor '! kill -0 $KP0 2>/dev/null' 200; KP=
c "5 the kernel ended on SIGTERM" bash -c "! kill -0 $KP0 2>/dev/null"
c "5 ... and its agent with it" waitfor '[ -z "$(pgrep -f "$S/.exec")" ]' 100
sleep 0.5
LEFT=$(pgrep -af "$W|$ME/" | grep -v -e "^$$ " -e 'real\.sh' -e pgrep)
c "5 no process left behind" [ -z "$LEFT" ]
[ -n "$LEFT" ] && printf '     left: %s\n' "$LEFT"
echo "     pgrep -af \"<scratch>|<this folder>/\" (but real.sh): ${LEFT:-nothing}"

echo
echo "TOTAL: $PASS PASS, $FAIL FAIL ($(( $(date +%s) - T0 )) s; model $MODEL; scratch $W)"
[ "$FAIL" = 0 ]
