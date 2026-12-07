#!/bin/bash
# real.sh: one run with a real model -- kernel + one agent whose llm is llm/litellm (the local LiteLLM proxy, a gpt / chatgpt model), asked a sum it must use the add tool for; checks the answer, the tool entry in the history and the done event ("tools", AOS_HOOK_EVENT). SKIP (exit 0) when the proxy is not up. usage: ./real.sh [MODEL] > real-out.txt 2>&1
cd "$(dirname "$0")" || exit 2
[ -n "$REAL_SH_CAPPED" ] || REAL_SH_CAPPED=1 exec timeout -k 10 180 "$0" "$@"   # the whole run is capped at 180 s
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
ME=$PWD; C=$ME/aoscall; T0=$(date +%s)
MODEL=${1:-chatgpt-gpt-6-sol}
BASE=${REAL_BASE:-http://localhost:4000}     # the LiteLLM proxy (REAL_BASE only to try the SKIP path)
if ! curl -sf -m 5 "$BASE/v1/models" > /dev/null 2>&1; then
  echo "SKIP: no LiteLLM proxy at $BASE (curl $BASE/v1/models failed)"
  exit 0
fi
SCR=$HOME/.aos/scratch/agent-1207; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/real-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2     # new and empty; left in place on purpose
echo "scratch: $W"; echo "model: $MODEL"
K=$W/K; KP=
cleanup() { [ -n "$KP" ] && kill "$KP" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
trap 'echo "real.sh: stopped by a signal (the 180 s cap?)"; exit 124' TERM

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
c "1 kernel exec the source folder (absolute path; over .sock no exit code: line 1 is not 'error: ')" [ "$RC" = 0 -a "${OUT#error: }" = "$OUT" -a -S "$P/.sock" ]
OUT=$("$C" "$P" agent llm 2>&1)
c "1 ... its llm is llm/litellm --model $MODEL" [ "$OUT" = "$ME/llm/litellm --model $MODEL --url $BASE/v1/chat/completions" ]

A=987654321987654321; B=123456789123456789
SUM=$(python3 -c "print($A + $B)")
s0=$(date +%s)
ANS=$("$C" "$P" agent ask -t 120 "What is $A + $B? Use the add tool." 2>&1); RC=$?
echo "     asked in $(( $(date +%s) - s0 )) s; answer: $(printf '%s' "$ANS" | head -c 300 | tr '\n' ' ')"
c "2 ask answered (aoscall 0; over .sock a failure would be line 1 'error: ')" [ "$RC" = 0 -a "${ANS#error: }" = "$ANS" ]
c "2 the answer has $SUM (commas and spaces ignored)" bash -c 'printf "%s" "$0" | tr -d ", " | grep -q "$1"' "$ANS" "$SUM"
HJ=$("$C" "$P" agent history ls -a -j 2>&1)
c "3 the history has the assistant's add call" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert any(c.get("name")=="add" for e in L if e["role"]=="assistant" for c in e.get("calls") or [])' "$HJ"
c "3 ... and the tool entry: add, ok, the sum" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert any(e["role"]=="tool" and e.get("name")=="add" and e.get("ok") and e["text"].strip()==sys.argv[2] for e in L)' "$HJ" "$SUM"
echo "     history:"; "$C" "$P" agent history ls -a 2>&1 | sed 's/^/       /'
c "3 the done event (a notify hook) says \"tools\": 1 and the hook got AOS_HOOK_EVENT=done" waitfor 'python3 -c "import json,sys; e=json.load(open(sys.argv[1])); assert e[\"tools\"] >= 1 and e[\"event\"] == \"done\"" "$W/done.json" 2>/dev/null && [ "$(cat "$W/done.event" 2>/dev/null)" = done ]' 100
ST=$("$C" "$P" agent status 2>&1)
c "4 status: idle, no warnings" [ "$ST" = idle ]

KP0=$KP; kill "$KP"; waitfor '! kill -0 $KP0 2>/dev/null' 200; KP=
c "5 the kernel ended on SIGTERM" bash -c "! kill -0 $KP0 2>/dev/null"
c "5 ... and its agent with it" waitfor '[ -z "$(pgrep -f "$S/.exec")" ]' 100
sleep 0.5
LEFT=$(pgrep -af "$W|$ME/" | grep -v -e "^$$ " -e 'real\.sh' -e pgrep)
c "5 no process left behind" [ -z "$LEFT" ]
[ -n "$LEFT" ] && printf '     left: %s\n' "$LEFT"

echo
echo "TOTAL: $PASS PASS, $FAIL FAIL ($(( $(date +%s) - T0 )) s; model $MODEL; scratch $W)"
[ "$FAIL" = 0 ]
