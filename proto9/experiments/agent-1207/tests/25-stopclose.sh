# tests/25-stopclose.sh: run.sh section 25 (12-09, user paragraph 294): an eca's screen closes when the eca stops -- ctl stop, kernel kill, its kernel stopping -- its tmux server ended whole and the CLI in it gone, the conversation kept; started again, no screen comes back, a round its screen stopped runs again by itself; stopped while it answers: not refused. The stand-in claude of section 21 ($E21/bin/claude) in a kernel K25 of our own. Sourced by run.sh in order. Not a script of its own.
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

xt "25.7 (eca open)" 0 "^$SN25\$" "$C" "$X25" eca open
CP25=$(cli25)
"$C" "$K25" ctl stop > /dev/null
c "25.7 its kernel stopping (the eca put to sleep): the screen closed with it" waitfor "gone25 $CP25" 200
waitfor '! kill -0 $K25P 2>/dev/null' 200
