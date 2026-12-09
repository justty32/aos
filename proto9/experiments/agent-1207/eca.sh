#!/bin/bash
# eca.sh: the eca (spec eca.md 0.4.0 since round 15) against the real CLIs, run it yourself (not part of run.sh: it spends tokens and needs the CLIs' own logins) -- for each of Claude Code (haiku), codex and pi (their smallest model): one kernel, one eca agent whose llm is ./eca-llm <cli>, a tool "codeword" (prints a random word) added with agent tools add; ask 1: call codeword through the aos MCP server (./aos-mcp = agent tools call) and reply with the word; ask 2: the same conversation remembers it (eca rule 6); first and last the screen: eca open (a tmux session running the CLI; first before any conversation, hole 165, then on the asks' conversation), peek status says open, eca close, no tmux session left. Two model calls per CLI. A CLI not on PATH, or whose first answer says it is not logged in, is SKIPped with the reason. usage: ./eca.sh [claude|codex|pi ...] > eca-out.txt 2>&1   (models: ECA_CLAUDE_MODEL, ECA_CODEX_MODEL, ECA_PI_MODEL)
cd "$(dirname "$0")" || exit 2
[ -n "$ECA_SH_CAPPED" ] || ECA_SH_CAPPED=1 exec timeout -k 10 900 "$0" "$@"   # the whole run is capped at 900 s
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
unset CLAUDE_CONFIG_DIR       # Claude Code on its default account (~/.claude), as the user asked (part 219)
export PYTHONDONTWRITEBYTECODE=1
ME=$PWD; C=$ME/aoscall; S=$ME/defs/alice; T0=$(date +%s)
SCR=$HOME/.aos/scratch/agent-1207; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/eca-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2     # new and empty; left in place on purpose
echo "scratch: $W"
K=$W/K; KP=; SCREENS=()
cleanup() { for s in "${SCREENS[@]}"; do tmux kill-session -t "=$s" 2>/dev/null; done; [ -n "$KP" ] && kill "$KP" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
trap 'echo "eca.sh: stopped by a signal (the 900 s cap?)"; exit 124' TERM

PASS=0; FAIL=0; SKIP=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1"; [ -n "$2" ] && printf '     %s\n' "$2"; }
skip() { SKIP=$((SKIP+1)); echo "SKIP $1"; }
c() { local n=$1; shift; if "$@"; then ok "$n"; else no "$n" "check failed: $*"; fi; }
waitfor() { local i; for i in $(seq "${2:-100}"); do eval "$1" && return 0; sleep 0.05; done; return 1; }
x() { { OUT=$(timeout -k 2 "${CAP:-240}" "$@" 2>&1); RC=$?; } 2>/dev/null; }
show() { printf '%s' "$1" | head -c 600 | tr '\n\t' '|>'; }

"$ME/kernel" "$K" > "$W/kernel.log" 2>&1 & KP=$!
waitfor '[ -S "$K/.sock" ]' 200 || { echo "FAIL the kernel did not come up"; exit 1; }

declare -A MODEL=([claude]=${ECA_CLAUDE_MODEL:-haiku} [codex]=${ECA_CODEX_MODEL:-gpt-5.6-luna} [pi]=${ECA_PI_MODEL:-openai-codex/gpt-5.6-luna})
CLIS=("$@"); [ ${#CLIS[@]} = 0 ] && CLIS=(claude codex pi)

for cli in "${CLIS[@]}"; do
  echo; echo "# $cli (model ${MODEL[$cli]})"
  if ! command -v "$cli" > /dev/null; then skip "$cli: not on PATH"; continue; fi
  x "$C" "$K" kernel exec "$S"; ID=$(printf '%s\n' "$OUT" | tail -1); E=$K/kernel/procs/$ID
  waitfor '[ -S "$E/.sock" ]' 200
  WORD=w$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')
  TOOL=$W/codeword-$cli
  cat > "$TOOL" <<EOF
#!/bin/sh
# codeword: a tool for eca.sh: prints today's code word (a random one made when the test wrote this file)
if [ "\$1" = tooldef ]; then echo '{"name": "codeword", "description": "Tells the code word of today.", "inputSchema": {"type": "object", "properties": {}}}'; exit 0; fi
cat > /dev/null; echo "The code word is $WORD"; date +%s%N > "$W/called-$cli"
EOF
  chmod +x "$TOOL"
  "$C" "$E" agent tools add "$TOOL" > /dev/null
  "$C" "$E" agent llm set "$ME/eca-llm" "$cli" --model "${MODEL[$cli]}" > /dev/null
  # the screen before any conversation (hole 165): open, peek, close, nothing typed; the asks below must still work
  x "$C" "$E" eca open; NAME0=$(printf '%s\n' "$OUT" | tail -1); SCREENS+=("$NAME0")
  c "eca 第1條 ($cli): eca open before any conversation -> 0, a tmux session: $(show "$OUT")" bash -c '[ "$0" = 0 ] && tmux has-session -t "=$1"' "$RC" "$NAME0"
  x "$C" "$E" eca peek status
  c "eca 第4條 ($cli): ... peek status: screen open; session: an id taken now (claude, pi) or none yet (codex names its own): $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s\n" "$1" | grep -q "^screen: open" && printf "%s\n" "$1" | grep -q "^session: "' "$RC" "$OUT"
  x "$C" "$E" eca close
  c "eca 第2條 ($cli): ... eca close -> 0, the tmux session gone" bash -c '[ "$0" = 0 ] && ! tmux has-session -t "=$1" 2>/dev/null' "$RC" "$NAME0"
  t1=$(date +%s)
  x "$C" "$E" agent ask -t 240 'Use the codeword tool from the aos MCP server to get the code word of today, then reply with only that word, nothing else.'
  A1=$OUT; R1=$RC
  if [ "$R1" != 0 ] && printf '%s' "$A1" | grep -qiE 'not logged in|log ?in|login|auth|credential|api key|401|unauthori'; then
    skip "$cli: it did not answer, it seems not logged in (we do not log in): $(show "$A1")"
    "$C" "$K" kernel kill "$ID" > /dev/null; continue
  fi
  c "eca 第5條 ($cli): agent ask -> 0, the CLI's last answer is the reply ($(( $(date +%s) - t1 )) s): $(show "$A1")" [ "$R1" = 0 ]
  c "eca 第5條 ($cli): ... it called the agent's tool through aos-mcp (X agent tools call; the tool ran)" [ -f "$W/called-$cli" ]
  c "eca 第5條 ($cli): ... the reply has the word the tool printed ($WORD)" bash -c 'printf "%s" "$0" | grep -q "$1"' "$A1" "$WORD"
  c "eca 第6條 ($cli): the conversation is kept in X/eca/session.json" bash -c 'python3 -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d[\"cli\"] == sys.argv[2] and d[\"session\"] else 1)" "$0/eca/session.json" "$1"' "$E" "$cli"
  t1=$(date +%s)
  x "$C" "$E" agent ask -t 240 'What was the code word in your last reply? Reply with only that word. Do not call any tool.'
  c "eca 第6條 ($cli): a second ask goes on with the same conversation: it still knows the word ($(( $(date +%s) - t1 )) s): $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s" "$1" | grep -q "$2"' "$RC" "$OUT" "$WORD"
  c "eca 第5條 ($cli): ... the history has both rounds (the agent's own, agent rule 13)" bash -c '[ "$("$0" "$1" agent history ls | cut -f2 | grep -c "^assistant")" -ge 2 ]' "$C" "$E"
  # the screen (rules 1-4, 6): open on the same conversation, peek, close; nothing typed into it (no model call)
  x "$C" "$E" eca open; NAME=$(printf '%s\n' "$OUT" | tail -1); SCREENS+=("$NAME")
  c "eca 第1條 ($cli): eca open -> 0, the last line is the tmux session's name: $(show "$OUT")" bash -c '[ "$0" = 0 ] && tmux has-session -t "=$1"' "$RC" "$NAME"
  x "$C" "$E" eca open
  c "eca 第1條 ($cli): ... open again: not opened twice, the same name" [ "$RC" = 0 -a "$(printf '%s\n' "$OUT" | tail -1)" = "$NAME" ]
  c "eca 第6條 ($cli): ... the screen runs the CLI on the same conversation (its command line has the session id, or codex resume)" bash -c 'sid=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))[\"session\"])" "$0/eca/session.json"); waitfor() { for i in $(seq 100); do eval "$1" && return 0; sleep 0.1; done; return 1; }; waitfor "pgrep -af -- \"\$sid\" | grep -q $1"' "$E" "$cli"
  x "$C" "$E" eca peek status
  c "eca 第4條 ($cli): peek status says the screen is open: $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s\n" "$1" | grep -q "^screen: open (tmux attach -t $2)"' "$RC" "$OUT" "$NAME"
  # eca 0.4.0 rule 6 (round 15): while the screen is open the llm path is blocked, no CLI started
  x "$C" "$E" agent ask -t 60 'Reply with only the word blue, nothing else.'; IDB=$(printf '%s\n' "$OUT" | tail -1)
  c "eca 第6條 0.4.0 ($cli): agent ask while the screen is open -> 3 (one llm call that failed: the round stops, the words kept), says the screen is open: $(show "$OUT")" bash -c '[ "$0" = 3 ] && printf "%s" "$1" | grep -q "the eca screen is open"' "$RC" "$OUT"
  x "$C" "$E" eca close
  c "eca 第2條 ($cli): eca close -> 0 (not answering), the tmux session is gone" bash -c '[ "$0" = 0 ] && ! tmux has-session -t "=$1" 2>/dev/null' "$RC" "$NAME"
  "$C" "$E" agent ctl retry > /dev/null
  x "$C" "$E" agent listen "$IDB"
  c "eca 第6條 0.4.0 ($cli): ... after close, ctl retry: the CLI answers the stopped round: $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s" "$1" | grep -qi blue' "$RC" "$OUT"
  c "eca 第2條 ($cli): ... the conversation is kept (X/eca/session.json still there)" [ -s "$E/eca/session.json" ]
  "$C" "$K" kernel kill "$ID" > /dev/null
done

kill "$KP"; waitfor '! kill -0 $KP 2>/dev/null' 200; KP=
echo
LEFT=$(pgrep -af "$W|$ME/aos-mcp|$ME/eca-llm" | grep -v -e "^$$ " -e 'eca\.sh' -e pgrep)
c "end: nothing left running (pgrep <scratch>|<this folder>/aos-mcp|eca-llm: ${LEFT:-nothing})" [ -z "$LEFT" ]
LEFTS=$(for s in "${SCREENS[@]}"; do tmux has-session -t "=$s" 2>/dev/null && echo "$s"; done)
c "end: no tmux session of ours left (${LEFTS:-none})" [ -z "$LEFTS" ]
echo
echo "TOTAL: $PASS PASS, $FAIL FAIL, $SKIP SKIP ($(( $(date +%s) - T0 )) s; scratch $W)"
[ "$FAIL" = 0 ]
