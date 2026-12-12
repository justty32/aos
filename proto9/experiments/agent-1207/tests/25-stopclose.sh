# tests/25-stopclose.sh: run.sh section 25 (12-09, user paragraph 294): an eca's screen closes when the eca stops -- ctl stop, kernel kill, its kernel stopping -- its tmux server ended whole and the CLI in it gone, the conversation kept; started again, no screen comes back, a round its screen stopped runs again by itself; stopped while it answers: not refused. 25.8-25.12 (user 12-12 paragraphs 461, 462): eca open refused (or --wait) while a round runs without the screen; an eca's llm limit (10800 s by default) and a turn cut off by it. The stand-in claude of section 21 ($E21/bin/claude) in a kernel K25 of our own. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 25. an eca's screen closes with it (user 12-09 paragraph 294)"

K25=$W/K25
PATH="$E21/bin:$PATH" "$ME/kernel" "$K25" > "$W/kernel25.log" 2>&1 & K25P=$!; BG+=("$K25P")
waitfor '[ -S "$K25/.sock" ]' 200
x "$C" "$K25" kernel exec "$S"; I25=$(printf '%s\n' "$OUT" | tail -1); X25=$K25/kernel/procs/$I25
waitfor '[ -S "$X25/.sock" ]' 200
SN25=aos-eca-$(printf '%s' "$X25" | sha1sum | cut -c1-10)
"$C" "$X25" agent llm set "$ME/eca-llm" claude --no-a2a > /dev/null
cli25() { tmux -L "$SN25" list-panes -a -F '#{pane_pid}' 2>/dev/null | head -1; }
gone25() { ! tmux -L "$SN25" has-session 2>/dev/null && { [ -z "$1" ] || ! kill -0 "$1" 2>/dev/null; }; }
sid25() { grep -oE -- '--(session-id|resume) [^ ]+' "$E21/screen-argv.log" | sed -n "${1}p" | cut -d' ' -f2; }
start25() { waitfor 'lsl "$K25" "$I25${TAB}stopped${TAB}$S"' 200; "$C" "$K25" kernel start "$I25" > /dev/null; waitfor '[ -S "$X25/.sock" ]' 200; }
: > "$E21/screen-argv.log"

xt "25.1 (eca open)" 0 "^$SN25\$" "$C" "$X25" eca open
CP25=$(cli25)
c "25.1 ... the screen's claude got AOS_AGENT_SELF and AOS_KERNEL (12-11: the same as the tools; itself here, it carries kernel)" waitfor 'grep -qx "self=$X25 kernel=$X25" "$E21/screen-env.log"' 200
x "$C" "$X25" agent ask blocked by the screen; IB25=$(printf '%s\n' "$OUT" | tail -1)
t "25.1 ask while the screen is open: blocked, 3 (the round waits)" T 'the eca screen is open'
xt "25.2 X ctl stop -> 0" 0 '' "$C" "$X25" ctl stop
c "25.2 ... the screen closed with it: its tmux server gone, the CLI in it ended" waitfor "gone25 $CP25" 200
c "25.2 ... the eca's log says so" waitfor 'grep -q "screen closed with the agent stopping: $SN25" "$X25/log"' 100
c "25.3 (kernel ls -l: stopped)" waitfor 'lsl "$K25" "$I25${TAB}stopped${TAB}$S"' 200
xt "25.3 kernel start -> 0" 0 '' "$C" "$K25" kernel start "$I25"
waitfor '[ -S "$X25/.sock" ]' 200
xt "25.3 ... the round the screen stopped runs again by itself (eca rule 2; no ctl retry): listen <id> -> the CLI's answer" 0 '^cli -p: blocked by the screen$' "$C" "$X25" agent listen "$IB25"
sleep 0.5
c "25.3 ... no screen came back (no tmux server $SN25)" bash -c '! tmux -L "$0" has-session 2>/dev/null' "$SN25"
xt "25.3 ... peek status: screen: closed" 0 '^screen: closed$' "$C" "$X25" eca peek status
xt "25.4 eca open again -> 0" 0 "^$SN25\$" "$C" "$X25" eca open
waitfor '[ -n "$(sid25 2)" ]' 200
c "25.4 ... the same conversation: the screen's claude goes on with the first one's session" bash -c '[ -n "$0" ] && [ "$0" = "$1" ]' "$(sid25 1)" "$(sid25 2)"
CP25=$(cli25)
xt "25.5 kernel kill -> 0" 0 '' "$C" "$K25" kernel kill "$I25"
c "25.5 ... the screen closed with it" waitfor "gone25 $CP25" 200
start25

# stopped while it answers (eca-a2a on, the stand-in takes the message late): the stop is not refused, the screen goes,
# the round is kept as one the stop cut (agent rule 26: it goes with the next message)
"$C" "$X25" agent llm set "$ME/eca-llm" claude --a2a --a2a-wait 20 > /dev/null
xt "25.6 (eca-a2a on, eca open)" 0 "^$SN25\$" "$C" "$X25" eca open
CP25=$(cli25)
waitfor 'grep -q "\"ev\": \"start\".*inbox-" "$X25/eca/a2a/events.jsonl"' 200
mode21 lateack 10
CAP=2 x "$C" "$X25" agent say cut by the stop
c "25.6 ... it answers (agent status: busy)" waitfor '[ "$(ast "$X25")" = busy ]' 100
xt "25.6 X ctl stop while it answers -> 0 (not refused for the screen)" 0 '' "$C" "$X25" ctl stop
c "25.6 ... the screen closed with it" waitfor "gone25 $CP25" 200
mode21 normal
start25
xt "25.6 ... started again: the cut round waits for the next message (agent rule 26)" 0 '^waiting: m[0-9]+ .*the agent stopped' "$C" "$X25" agent status
c "25.6 ... no screen came back" bash -c '! tmux -L "$0" has-session 2>/dev/null' "$SN25"

# 25.8-25.12 (user 12-12 paragraphs 461, 462): no screen is opened while a round runs without it (eca rule 1: refused,
# or eca open --wait), and an eca's llm has its own time limit (eca rule 12: 10800 s; agent rule 67). The stand-in claude
# -p takes as long as ../pslow says.
xt "25.8 an eca's llm limit by default: 10800 s (eca rule 12)" 0 '^10800 s \(the default of an eca\)$' "$C" "$X25" agent llm timeout
"$C" "$X25" agent llm set "$ME/eca-llm" claude --no-a2a > /dev/null
echo 4 > "$E21/pslow"; : > "$E21/ran.log"; NSA25=$(grep -c . "$E21/screen-argv.log")
x "$C" "$X25" agent say slow without the screen; IS25=$(printf '%s\n' "$OUT" | tail -1)
c "25.8 (the round runs: claude -p started)" waitfor 'grep -q "slow without the screen" "$E21/ran.log"' 200
xt "25.8 eca open while a round runs without the screen -> 1, one line: why, since when, what to do" E1 '^error: eca open: a round is running without the screen \(since [0-9]{2}:[0-9]{2}:[0-9]{2}\); open it when the round is done, or: eca open --wait \[S\]' "$C" "$X25" eca open
c "25.8 ... (one line)" [ "$(lines)" = 1 ]
c "25.8 ... nothing opened: no tmux server, no screen claude started" bash -c '! tmux -L "$0" has-session 2>/dev/null && [ "$(grep -c . "$1")" = "$2" ]' "$SN25" "$E21/screen-argv.log" "$NSA25"
xt "25.8 ... still busy (nothing else changed)" 0 '^busy$' "$C" "$X25" agent status
xt "25.9 eca open --wait 1 while it runs -> 1: waited 1 s, still running, nothing opened" E1 '^error: eca open --wait: waited 1 s and the round is still running without the screen \(since [0-9:]{8}; its model call may take up to 10800 s\); nothing opened' "$C" "$X25" eca open --wait 1
c "25.9 ... no tmux server" bash -c '! tmux -L "$0" has-session 2>/dev/null' "$SN25"
xt "25.9 eca open --wait abc -> 2, usage" E2 'usage: eca open \[-a\] \[--wait \[S\]\]' "$C" "$X25" eca open --wait abc
xt "25.9 eca open -a --wait 5 as a request -> 2 (attaching is the caller's), nothing opened" E2 'attaches only from a terminal' "$C" "$X25" eca open -a --wait 5
xt "25.10 eca open --wait 15: waits for the round, then opens -> 0, the name" 0 "^$SN25\$" "$C" "$X25" eca open --wait 15
xt "25.10 ... the round it waited for was answered by the llm path (claude -p), before the screen came" 0 '^cli -p: (cut by the stop|slow without the screen)' "$C" "$X25" agent listen "$IS25"
c "25.10 ... one claude -p ran for it" [ "$(grep -c "slow without the screen" "$E21/ran.log")" = 1 ]
c "25.10 ... and the screen's claude started after it (its line in screen-argv.log)" waitfor '[ "$(grep -c . "$E21/screen-argv.log")" -gt "$NSA25" ]' 200
xt "25.11 (eca close)" 0 '' "$C" "$X25" eca close
xt "25.11 no round running: eca open -> 0 at once, as before" 0 "^$SN25\$" "$C" "$X25" eca open
xt "25.11 ... and with --wait too" 0 "^$SN25\$" "$C" "$X25" eca open --wait 5
xt "25.11 (eca close)" 0 '' "$C" "$X25" eca close
xt "25.12 agent llm timeout 2 (the eca's, for this test) -> 0" 0 '' "$C" "$X25" agent llm timeout 2
: > "$E21/ran.log"
x "$C" "$X25" agent ask cut by the limit; IL25=$(printf '%s\n' "$OUT" | tail -1)
t "25.12 a turn over the limit (claude -p 4 s): killed at 2 s, the round stops -> 3" T '^llm failed: timed out after 2 s \(killed, with all it started\)$'
c "25.12 ... X/log: llm timed out after 2 s (round $IL25): killed" waitfor "grep -qE 'agent: llm timed out after 2 s \\(round $IL25\\): killed\$' '$X25/log'" 100
rm -f "$E21/pslow"
xt "25.12 the next message: claude -p gets the cut words again with the reminder in front" 0 '^cli -p: \(the last try at this was cut off after 2 s; check what is already done before doing it again\)$' "$C" "$X25" agent ask -t 10 after the limit
c "25.12 ... once (in what claude -p got on stdin), then the cut words and the new one" bash -c '[ "$(grep -cF "cut off after" "$0")" = 1 ] && grep -qx "cut by the limit" "$0" && grep -qx "after the limit" "$0"' "$E21/last-stdin"
xt "25.12 ... the turn after that has no reminder" 0 '^cli -p: plain again$' "$C" "$X25" agent ask -t 10 plain again
xt "25.12 (agent llm timeout default -> 10800 s again)" 0 '' "$C" "$X25" agent llm timeout default
xt "25.12 ... (printed)" 0 '^10800 s \(the default of an eca\)$' "$C" "$X25" agent llm timeout

xt "25.7 (eca open)" 0 "^$SN25\$" "$C" "$X25" eca open
CP25=$(cli25)
"$C" "$K25" ctl stop > /dev/null
c "25.7 its kernel stopping (the eca put to sleep): the screen closed with it" waitfor "gone25 $CP25" 200
waitfor '! kill -0 $K25P 2>/dev/null' 200
