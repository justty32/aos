#!/bin/bash
# eca.sh: the eca (spec eca.md 0.4.0 since round 15) against the real CLIs, run it yourself (not part of run.sh: it spends tokens and needs the CLIs' own logins) -- for each of Claude Code (haiku), codex and pi (their smallest model): one kernel, one eca agent whose llm is ./eca-llm <cli>, a tool "codeword" (prints a random word) added with agent tools add; ask 1: call codeword through the aos MCP server (./aos-mcp = agent tools call) and reply with the word; ask 2: the same conversation remembers it (eca rule 6); first and last the screen: eca open (a tmux session running the CLI; first before any conversation, hole 165, then on the asks' conversation), peek status says open, eca close, no tmux session left. Two model calls per CLI (three since round 15: the blocked round answered after close, by itself since round 16, hole 180; codex and pi: with --a2a blocked too, they have no inbox). Round 16, Claude Code only: the extension eca-a2a (a2a_real below; on by default since round 17, the main part sets --no-a2a): a screen opened in a folder the CLI already trusts (a new one under ECA_A2A_PARENT, default /tmp), asks from outside go into it (idle, with --from, while busy in a tool typed in the screen, /compact blocked, --a2a-wait 0 blocked and answered late, the screen killed mid-turn and the round run again on the llm path); about ten model calls. Since round 16 a tmux server of its own. A CLI not on PATH, or whose first answer says it is not logged in, is SKIPped with the reason. usage: ./eca.sh [claude|codex|pi ...] > eca-out.txt 2>&1   (models: ECA_CLAUDE_MODEL, ECA_CODEX_MODEL, ECA_PI_MODEL)
cd "$(dirname "$0")" || exit 2
[ -n "$ECA_SH_CAPPED" ] || ECA_SH_CAPPED=1 exec timeout -k 10 1800 "$0" "$@"   # the whole run is capped at 1800 s (900 before round 16)
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
unset CLAUDE_CONFIG_DIR       # Claude Code on its default account (~/.claude), as the user asked (part 219)
export PYTHONDONTWRITEBYTECODE=1
ME=$PWD; S=$ME/defs/alice; T0=$(date +%s)
SCR=$HOME/.aos/scratch/agent-1207; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/eca-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2     # new and empty; left in place on purpose
AOSD=$(cd "$ME/../../aos" && pwd); export PATH=$AOSD:$PATH      # the aos command (proto9/aos); rq = aos req, ex = aos exec, errors merged into stdout
mkdir -p "$W/bin"
printf '#!/bin/sh\nexec "%s" req "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/rq"
printf '#!/bin/sh\nexec "%s" exec "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/ex"
chmod +x "$W/bin/rq" "$W/bin/ex"; C=$W/bin/rq; CX=$W/bin/ex
echo "scratch: $W"
unset TMUX; export TMUX_TMPDIR=$W/tmux; mkdir -p "$TMUX_TMPDIR"     # a tmux server of our own (round 16), not the user's
K=$W/K; KP=; SCREENS=(); A2ACWD=
cleanup() { for s in "${SCREENS[@]}"; do tmux -L "$s" kill-session -t "=$s" 2>/dev/null; done; [ -n "$KP" ] && kill "$KP" 2>/dev/null; for s in "$TMUX_TMPDIR"/tmux-*/*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done; [ -n "$A2ACWD" ] && rmdir "$A2ACWD" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
trap 'echo "eca.sh: stopped by a signal (the 1800 s cap?)"; exit 124' TERM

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
  # round 17: eca-a2a is on by default (claude); this part is about the screen without it, so --no-a2a (run.sh 21, 22
  # and the a2a part below test it on)
  "$C" "$E" agent llm set "$ME/eca-llm" "$cli" --no-a2a --model "${MODEL[$cli]}" > /dev/null
  # the screen before any conversation (hole 165): open, peek, close, nothing typed; the asks below must still work
  x "$C" "$E" eca open; NAME0=$(printf '%s\n' "$OUT" | tail -1); SCREENS+=("$NAME0")
  c "eca 第1條 ($cli): eca open before any conversation -> 0, a tmux session: $(show "$OUT")" bash -c '[ "$0" = 0 ] && tmux -L "$1" has-session -t "=$1"' "$RC" "$NAME0"
  x "$C" "$E" eca peek status
  c "eca 第4條 ($cli): ... peek status: screen open; session: an id taken now (claude, pi) or none yet (codex names its own): $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s\n" "$1" | grep -q "^screen: open" && printf "%s\n" "$1" | grep -q "^session: "' "$RC" "$OUT"
  x "$C" "$E" eca close
  c "eca 第2條 ($cli): ... eca close -> 0, the tmux session gone" bash -c '[ "$0" = 0 ] && ! tmux -L "$1" has-session -t "=$1" 2>/dev/null' "$RC" "$NAME0"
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
  c "eca 第1條 ($cli): eca open -> 0, the last line is the tmux session's name: $(show "$OUT")" bash -c '[ "$0" = 0 ] && tmux -L "$1" has-session -t "=$1"' "$RC" "$NAME"
  x "$C" "$E" eca open
  c "eca 第1條 ($cli): ... open again: not opened twice, the same name" [ "$RC" = 0 -a "$(printf '%s\n' "$OUT" | tail -1)" = "$NAME" ]
  c "eca 第6條 ($cli): ... the screen runs the CLI on the same conversation (its command line has the session id, or codex resume)" bash -c 'sid=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))[\"session\"])" "$0/eca/session.json"); waitfor() { for i in $(seq 100); do eval "$1" && return 0; sleep 0.1; done; return 1; }; waitfor "pgrep -af -- \"\$sid\" | grep -q $1"' "$E" "$cli"
  x "$C" "$E" eca peek status
  c "eca 第4條 ($cli): peek status says the screen is open: $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s\n" "$1" | grep -q "^screen: open (tmux -L $2 attach -t $2)"' "$RC" "$OUT" "$NAME"
  # eca 0.4.0 rule 6 (round 15): while the screen is open the llm path is blocked, no CLI started
  x "$C" "$E" agent ask -t 60 'Reply with only the word blue, nothing else.'; IDB=$(printf '%s\n' "$OUT" | tail -1)
  c "eca 第6條 0.4.0 ($cli): agent ask while the screen is open -> 3 (one llm call that failed: the round stops, the words kept), says the screen is open: $(show "$OUT")" bash -c '[ "$0" = 3 ] && printf "%s" "$1" | grep -q "the eca screen is open"' "$RC" "$OUT"
  if [ "$cli" != claude ]; then
    # eca-a2a (round 16; on by default since round 17): codex and pi have no inbox here, so it is off for them: blocked
    # as eca rule 6 says, --a2a written or not; no model call
    "$C" "$E" agent llm set "$ME/eca-llm" "$cli" --a2a --model "${MODEL[$cli]}" > /dev/null
    x "$C" "$E" agent ask -t 60 'Reply with only the word blue, nothing else.'
    c "eca-a2a ($cli): with --a2a, agent ask while the screen is open -> 3, $cli has no inbox (eca-a2a off): blocked: $(show "$OUT")" bash -c '[ "$0" = 3 ] && printf "%s" "$1" | grep -q "has no inbox"' "$RC" "$OUT"
    "$C" "$E" agent llm set "$ME/eca-llm" "$cli" --no-a2a --model "${MODEL[$cli]}" > /dev/null
  fi
  x "$C" "$E" eca close
  c "eca 第2條 ($cli): eca close -> 0 (not answering), the tmux session is gone" bash -c '[ "$0" = 0 ] && ! tmux -L "$1" has-session -t "=$1" 2>/dev/null' "$RC" "$NAME"
  x "$C" "$E" agent listen "$IDB"
  c "eca 第6條 0.4.0 ($cli): ... after close the stopped round runs by itself (hole 180, no ctl retry): the CLI answers it: $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s" "$1" | grep -qi blue' "$RC" "$OUT"
  c "eca 第2條 ($cli): ... the conversation is kept (X/eca/session.json still there)" [ -s "$E/eca/session.json" ]
  "$C" "$K" kernel kill "$ID" > /dev/null
done

# eca-a2a 0.2.0 with the real Claude Code (round 16; on by default since round 17): asks from outside go into the screen
# (round 17: with --dangerously-skip-permissions as the installed src/eca-claude has it, the user's parts 266-267)
a2a_real() {
  local cli=claude ID2 E2 NAMEA EV W1 W2 W3 W5 SW t1 n
  echo; echo "# claude: eca-a2a (model ${MODEL[claude]})"
  if ! command -v claude > /dev/null; then skip "claude eca-a2a: not on PATH"; return; fi
  # the screen's interactive Claude Code asks first whether to trust its folder (its answer is written into the user's
  # own ~/.claude.json, which we do not touch): use a new folder under a folder the default account trusts already
  # (ECA_A2A_PARENT, default /tmp, trusted on this machine), else SKIP
  A2ACWD=$(mktemp -d "${ECA_A2A_PARENT:-/tmp}/aos-eca-a2a-XXXX") || { skip "claude eca-a2a: no cwd"; return; }
  # round 17 (hole 198, the user's part 269): from defs/eca, whose system text has the installed eca's sentence "words put
  # into your screen by aos are your normal work" (proto9/install/eca-claude-system.md says the same)
  x "$C" "$K" kernel exec --cwd "$A2ACWD" "$ME/defs/eca"; ID2=$(printf '%s\n' "$OUT" | tail -1); E2=$K/kernel/procs/$ID2
  waitfor '[ -S "$E2/.sock" ]' 200
  EV=$E2/eca/a2a/events.jsonl
  SW=s$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')
  cat > "$W/slowword" <<EOF
#!/bin/sh
# slowword: a tool for eca.sh: waits 12 s, then prints a word (so the CLI is busy inside a tool for a while)
if [ "\$1" = tooldef ]; then echo '{"name": "slowword", "description": "Waits 12 seconds, then tells a word.", "inputSchema": {"type": "object", "properties": {}}}'; exit 0; fi
cat > /dev/null; sleep 12; echo "The slow word is $SW"
EOF
  chmod +x "$W/slowword"; "$C" "$E2" agent tools add "$W/slowword" > /dev/null
  "$C" "$E2" agent llm set "$ME/eca-llm" claude --dangerously-skip-permissions --model "${MODEL[claude]}" > /dev/null     # round 17: on by default, no --a2a
  x "$C" "$E2" eca open; NAMEA=$(printf '%s\n' "$OUT" | tail -1); SCREENS+=("$NAMEA")
  c "eca-a2a (claude): eca open (eca-a2a on by default, round 17) -> 0, a tmux session: $(show "$OUT")" bash -c '[ "$0" = 0 ] && tmux -L "$1" has-session -t "=$1"' "$RC" "$NAMEA"
  if ! waitfor 'grep -q "\"ev\": \"start\"" "$EV" 2>/dev/null' 600; then
    if tmux -L "$NAMEA" capture-pane -p -t "=$NAMEA:" 2>/dev/null | grep -qi 'trust'; then
      skip "claude eca-a2a: the screen asks whether to trust $A2ACWD (we do not answer it: it would write ~/.claude.json); set ECA_A2A_PARENT to a folder Claude Code trusts"
    else
      no "eca-a2a (claude): no SessionStart from the screen's hook in 30 s: $(tmux -L "$NAMEA" capture-pane -p -t "=$NAMEA:" 2>/dev/null | grep -v '^\s*$' | tail -5 | tr '\n' '|')"
    fi
    "$C" "$E2" eca close > /dev/null; "$C" "$K" kernel kill "$ID2" > /dev/null; return
  fi
  c "eca-a2a (claude): ... the screen's CLI got the system text with the sentence of hole 198 (--append-system-prompt)" bash -c 'p=$(tmux -L "$0" display -p -t "=$0:" "#{pane_pid}"); for q in $p $(pgrep -P "$p"); do tr "\0" " " < "/proc/$q/cmdline" 2>/dev/null | grep -q "your normal work as this agent" && exit 0; done; exit 1' "$NAMEA"
  c "eca-a2a (claude): the screen's SessionStart hook told its inbox socket ($(grep '"start"' "$EV" | tail -1 | python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["socket"])'))" grep -q '"socket": "/' "$EV"
  # rules 1, 2, 5: idle, no from
  W1=a$(od -An -N4 -tx4 /dev/urandom | tr -d ' '); t1=$(date +%s)
  x "$C" "$E2" agent ask -t 120 "Reply with only the word $W1, nothing else."
  c "eca-a2a 第1、5條 (claude): agent ask from outside while the screen is open -> 0, the screen's CLI answered ($(( $(date +%s) - t1 )) s): $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s" "$1" | grep -q "$2"' "$RC" "$OUT" "$W1"
  c "eca-a2a 第3條 (claude): ... its UserPromptSubmit hook saw our message (the receipt)" grep -q '"ev": "prompt", "ack": "[0-9a-f]\{12\}"' "$EV"
  c "eca-a2a 第2條 (claude): ... the screen shows it as a message from @aos-notify: $(tmux -L "$NAMEA" capture-pane -p -t "=$NAMEA:" | grep -m1 'Message from' | head -c 200)" bash -c 'tmux capture-pane -p -S -200 -t "=$0:" | grep -q "Message from @aos-notify"' "$NAMEA"
  # rule 2 with a from
  W2=b$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')
  x "$C" "$E2" agent ask -t 120 --from /eca/sh/tester "Reply with only the word $W2, nothing else."
  c "eca-a2a 第2條 (claude): ask --from /eca/sh/tester -> 0, answered: $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s" "$1" | grep -q "$2"' "$RC" "$OUT" "$W2"
  c "eca-a2a 第2條 (claude): ... the screen shows the sender's name (as the CLI writes it): $(tmux -L "$NAMEA" capture-pane -p -S -200 -t "=$NAMEA:" | grep 'Message from' | tail -1 | head -c 200)" bash -c 'tmux capture-pane -p -S -200 -t "=$0:" | grep "Message from @" | grep -q tester' "$NAMEA"
  # rule 4: busy with a turn typed in the screen (a 12 s tool through aos-mcp)
  n=$(grep -c . "$EV")
  tmux -L "$NAMEA" send-keys -t "=$NAMEA:" 'Call the slowword tool from the aos MCP server and reply with the word it prints.'; sleep 0.5; tmux -L "$NAMEA" send-keys -t "=$NAMEA:" Enter
  if waitfor "tail -n +$((n + 1)) \"$EV\" | grep -q '\"ev\": \"prompt\", \"ack\": null'" 400; then
    waitfor '[ -n "$(pgrep -f "$W/slowword")" ]' 400
    W3=c$(od -An -N4 -tx4 /dev/urandom | tr -d ' '); t1=$(date +%s)
    x "$C" "$E2" agent ask -t 240 "Also reply with the word $W3."
    c "eca-a2a 第4條 (claude): ask while the CLI is busy in a tool (a turn typed in the screen) -> 0, answered ($(( $(date +%s) - t1 )) s): $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s" "$1" | grep -q "$2"' "$RC" "$OUT" "$W3"
    echo "INFO busy: the events after the typed turn began: $(tail -n +$((n + 1)) "$EV" | python3 -c 'import json,sys
for l in sys.stdin:
    d = json.loads(l); print(d["ev"] + ("(ours)" if d.get("ack") else "(typed)" if d["ev"] == "prompt" else "") + (": " + d["text"][:60].replace("\n", " ") if d["ev"] == "stop" else ""), end=" | ")')"
    printf '%s' "$OUT" | grep -q "$SW" && echo "INFO busy: merged: the reply has the slow word $SW too" || echo "INFO busy: not merged: the reply has only ours"
  else
    no "eca-a2a 第4條 (claude): the typed turn did not start (no UserPromptSubmit in 20 s)"
  fi
  waitfor '[ -z "$(pgrep -f "$W/slowword")" ] && [ "$("$C" "$E2" agent status | head -1)" = idle ]' 600
  # rule 8
  x "$C" "$E2" agent ask -t 60 '/compact'
  c "eca-a2a 第8條 (claude): ask /compact -> 3, not put in, blocked: $(show "$OUT")" bash -c '[ "$0" = 3 ] && printf "%s" "$1" | grep -q "starts with \"/\""' "$RC" "$OUT"
  "$C" "$E2" agent ctl cancel > /dev/null
  # rules 3, 7 with T = 0: no receipt in time -> blocked; the CLI takes it in anyway and answers late; run again -> answered twice
  "$C" "$E2" agent llm set "$ME/eca-llm" claude --a2a-wait 0 --dangerously-skip-permissions --model "${MODEL[claude]}" > /dev/null
  W5=d$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')
  x "$C" "$E2" agent ask -t 60 "Reply with only the word $W5, nothing else."; I5=$(printf '%s\n' "$OUT" | tail -1)
  c "eca-a2a 第3、7條 (claude): --a2a-wait 0: no receipt within 0 s -> 3, blocked: $(show "$OUT")" bash -c '[ "$0" = 3 ] && printf "%s" "$1" | grep -q "within 0 s"' "$RC" "$OUT"
  c "eca-a2a 第3條 (claude): ... but the CLI took it in and answered it later (no one waiting for that answer)" waitfor "grep '\"ev\": \"stop\"' \"$EV\" | grep -q $W5" 1200
  "$C" "$E2" agent llm set "$ME/eca-llm" claude --a2a --dangerously-skip-permissions --model "${MODEL[claude]}" > /dev/null     # --a2a is still taken (changes nothing)
  "$C" "$E2" agent ctl retry > /dev/null
  x "$C" "$E2" agent listen "$I5"
  c "eca-a2a (claude): ... ctl retry: put in again and answered: $(show "$OUT")" bash -c '[ "$0" = 0 ] && printf "%s" "$1" | grep -q "$2"' "$RC" "$OUT" "$W5"
  echo "INFO late receipt: the CLI answered $W5 $(grep '"ev": "stop"' "$EV" | grep -c "$W5") times (the first one nobody waited for)"
  # rule 6 and hole 180: taken in, the screen killed before the answer -> the round stops, then runs again on the llm path
  n=$(grep -c . "$EV")
  "$C" "$E2" agent ask -k -t 240 'Call the slowword tool from the aos MCP server and reply with the word it prints.' > "$W/ask6.txt" 2>&1 & AP6=$!
  if waitfor "tail -n +$((n + 1)) \"$EV\" | grep -q '\"ack\": \"[0-9a-f]'" 600 && waitfor '[ -n "$(pgrep -f "$W/slowword")" ]' 600; then
    tmux -L "$NAMEA" kill-session -t "=$NAMEA"
    t1=$(date +%s); waitfor '! kill -0 $AP6 2>/dev/null' 4800; wait "$AP6"; R6=$?
    c "eca-a2a 第6條＋洞180 (claude): taken in, the screen killed in the tool: the round stopped, then ran again on the llm path by itself; ask -k -> 0 with the word ($(( $(date +%s) - t1 )) s): $(show "$(cat "$W/ask6.txt")")" bash -c '[ "$0" = 0 ] && grep -q "$1" "$2"' "$R6" "$SW" "$W/ask6.txt"
    c "eca-a2a 第6條 (claude): ... the agent's log has the llm failure of rule 6 and the run again" bash -c 'grep -q "screen gone (not by eca close)" "$0/log"' "$E2"
  else
    no "eca-a2a 第6條 (claude): the message was not taken in or the tool did not start"; kill "$AP6" 2>/dev/null
  fi
  "$C" "$E2" eca close > /dev/null
  "$C" "$K" kernel kill "$ID2" > /dev/null
}
case " ${CLIS[*]} " in *" claude "*) a2a_real;; esac

kill "$KP"; waitfor '! kill -0 $KP 2>/dev/null' 200; KP=
echo
LEFT=$(pgrep -af "$W|$ME/aos-mcp|$ME/eca-llm" | grep -v -e "^$$ " -e 'eca\.sh' -e pgrep)
c "end: nothing left running (pgrep <scratch>|<this folder>/aos-mcp|eca-llm: ${LEFT:-nothing})" [ -z "$LEFT" ]
LEFTS=$(for s in "${SCREENS[@]}"; do tmux -L "$s" has-session -t "=$s" 2>/dev/null && echo "$s"; done)
c "end: no tmux session of ours left (${LEFTS:-none})" [ -z "$LEFTS" ]
echo
echo "TOTAL: $PASS PASS, $FAIL FAIL, $SKIP SKIP ($(( $(date +%s) - T0 )) s; scratch $W)"
[ "$FAIL" = 0 ]
