# tests/34f-cutoff.sh: run.sh section 34f (user 12-12 paragraph 461; task 001): an agent cut off with kill -9 in the middle of a round (no ctl stop, no finish()) keeps that round: started again, it is a stopped round, reason "the agent was cut off" (a parked one run again is parked again), as if it had stopped normally at its last save -- it goes with the next message, listen <id> gets that answer, the done event carries the old ids and the new; nothing runs again by itself, a tool cut half-way is not run again; an fsm and an eca without its screen (its CLI gets the cut words in the next turn). Unchanged: an agent cut off while idle, a normal ctl stop (reason "the agent stopped", no running round in save.json), a round cut by the llm time limit (its reminder), a save.json of the old form (no running round in it). The stand-in claude of section 21 ($E21/bin/claude) for the eca. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 34f. a round cut off by kill -9 is kept as a stopped round (user 12-12 paragraph 461)"

K34=$W/K34f
PATH="$E21/bin:$PATH" "$ME/kernel" "$K34" > "$W/kernel34f.log" 2>&1 & K34P=$!; BG+=("$K34P")
waitfor '[ -S "$K34/.sock" ]' 200
tree34() { local c; echo "$1"; for c in $(pgrep -P "$1"); do tree34 "$c"; done; }
# cut34 X: kill -9 the agent on root X with all it started and its timer proc (a power cut), wait till all are gone
cut34() { local p ps; ps=$(for p in $(procof "$1"); do tree34 "$p"; done); [ -n "$ps" ] || return 1
  kill -9 $ps 2>/dev/null; for p in $ps; do waitfor "gone $p" 200 || return 1; done; }
# start34 I X: the kernel saw it end (stopped); start it again (I, X in globals: waitfor's eval sees its own $1, $2)
start34() { SI34=$1; SX34=$2; waitfor 'lsl "$K34" "$SI34${TAB}stopped${TAB}$S"' 200; "$C" "$K34" kernel start "$SI34" > /dev/null; waitfor '[ -S "$SX34/.sock" ]' 200; }
# run34 X ID: save.json on X has a group "where": "running" with ID in its ids (the round is on disk while it runs)
run34() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(0 if any(g.get("where") == "running" and sys.argv[2] in g.get("ids", []) for g in d.get("groups") or []) else 1)' "$1/agent/save.json" "$2"; }
norun34() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(1 if any(g.get("where") == "running" for g in d.get("groups") or []) else 0)' "$1/agent/save.json"; }
newx34() { x "$C" "$K34" kernel exec "$S"; I34=$(printf '%s\n' "$OUT" | tail -1); X34=$K34/kernel/procs/$I34; waitfor '[ -S "$X34/.sock" ]' 200; }

newx34; IF=$I34; XF=$X34
"$C" "$XF" agent hook done add "$W/h/log-ev" > /dev/null
xt "34f.1 (an answer before the cut)" 0 '^echo: before the cut$' "$C" "$XF" agent ask -t 10 before the cut
c "34f.1 kill -9 the agent while idle (with its timer proc)" cut34 "$XF"
start34 "$IF" "$XF"
x "$C" "$XF" agent status
c "34f.1 ... started again: idle, no waiting line (as before)" [ "$OUT" = idle ]
xt "34f.1 ... the history kept" 0 'before the cut' "$C" "$XF" agent history ls -a

# cut while the llm call runs
x "$C" "$XF" agent say slowonce "$W/cutf34a" 30 cut in the llm; IA=$(printf '%s\n' "$OUT" | tail -1)
c "34f.2 (the round runs: the llm called)" waitfor '[ -e "$W/cutf34a" ]' 200
c "34f.2 save.json has the running round while it runs (where: running, $IA)" run34 "$XF" "$IA"
c "34f.2 kill -9 the agent in the middle of the round (with the llm it runs)" cut34 "$XF"
start34 "$IF" "$XF"
xt "34f.2 ... started again: $IA waits, reason the agent was cut off" 0 "^waiting: $IA \\(their round stopped: the agent was cut off; " "$C" "$XF" agent status
c "34f.2 ... X/log says so" grep -q "the round $IA was running when the agent was cut off: it waits (for the next message)" "$XF/log"
sleep 1
x "$C" "$XF" agent status
c "34f.2 ... not run again by itself: still idle and waiting" bash -c '[ "$(printf "%s\n" "$0" | head -1)" = idle ] && printf "%s\n" "$0" | grep -q "^waiting: $1 "' "$OUT" "$IA"
x "$C" "$XF" agent say after the cut; IA2=$(printf '%s\n' "$OUT" | tail -1)
xt "34f.2 the next message: one round answers both; listen $IA gets it" 0 "^echo: slowonce .* cut in the llm \\| after the cut\$" "$C" "$XF" agent listen "$IA"
xt "34f.2 ... and listen $IA2 the same" 0 "^echo: slowonce .* cut in the llm \\| after the cut\$" "$C" "$XF" agent listen "$IA2"
c "34f.2 ... the done event: ids [$IA, $IA2]" waitfor "jl 'any(e.get(\"event\") == \"done\" and e.get(\"agent\") == \"$XF\" and e.get(\"ids\") == [\"$IA\", \"$IA2\"] for e in L)'" 100
c "34f.2 ... no running round left in save.json" norun34 "$XF"

# cut while a tool runs
cat > "$W/t/cutf34tool" <<EOF
#!/bin/sh
# slow34: tool (one file): writes start, waits 30 s, writes end ($W/cutf34.log)
if [ "\$1" = tooldef ]; then echo '{"name": "slow34", "description": "Wait 30 s.", "inputSchema": {"type": "object", "properties": {}}}'; exit 0; fi
cat > /dev/null; echo start >> "$W/cutf34.log"; sleep 30; echo end >> "$W/cutf34.log"; echo slept
EOF
chmod +x "$W/t/cutf34tool"; : > "$W/cutf34.log"
"$C" "$XF" agent tools add "$W/t/cutf34tool" > /dev/null
x "$C" "$XF" agent say use slow34 {} cut in a tool; IC=$(printf '%s\n' "$OUT" | tail -1)
c "34f.3 (the tool runs)" waitfor 'grep -qx start "$W/cutf34.log"' 200
c "34f.3 save.json has the running round with the call in its history" eval 'run34 "$XF" "$IC" && grep -q "\"name\": \"slow34\"" "$XF/agent/save.json"'
c "34f.3 kill -9 the agent while the tool runs (with the tool)" cut34 "$XF"
start34 "$IF" "$XF"
xt "34f.3 ... started again: $IC waits, reason the agent was cut off" 0 "^waiting: $IC \\(their round stopped: the agent was cut off; " "$C" "$XF" agent status
c "34f.3 ... the history as a normal stop leaves it: the call, no tool result" python3 -c 'import json, sys; h = json.load(open(sys.argv[1]))["history"]; k = max(i for i, e in enumerate(h) if e.get("role") == "assistant"); sys.exit(0 if (h[k].get("calls") or [{}])[0].get("name") == "slow34" and not any(e.get("role") == "tool" for e in h[k + 1:]) else 1)' "$XF/agent/save.json"
x "$C" "$XF" agent say after the tool; IC2=$(printf '%s\n' "$OUT" | tail -1)
xt "34f.3 the next message answers both: listen $IC" 0 '^echo: after the tool$' "$C" "$XF" agent listen "$IC"
sleep 0.5
c "34f.3 ... the tool was not run again (one start, no end)" [ "$(cat "$W/cutf34.log")" = start ]
c "34f.3 ... the done event: ids [$IC, $IC2]" waitfor "jl 'any(e.get(\"event\") == \"done\" and e.get(\"agent\") == \"$XF\" and e.get(\"ids\") == [\"$IC\", \"$IC2\"] for e in L)'" 100

# a parked round run again by ctl retry, cut: parked again
x "$C" "$XF" agent ask parkuntil "$W/cutf34.ok" slowonce "$W/cutf34p" 30 parked then cut; IP=$(printf '%s\n' "$OUT" | tail -1)
t "34f.4 (parked: the llm exited 3)" T 'parkuntil'
: > "$W/cutf34.ok"
"$C" "$XF" agent ctl retry "$IP" > /dev/null
c "34f.4 (ctl retry: the round runs)" waitfor '[ -e "$W/cutf34p" ]' 200
c "34f.4 kill -9 the agent while the parked round runs again" cut34 "$XF"
start34 "$IF" "$XF"
xt "34f.4 ... started again: $IP parked again, reason the agent was cut off" 0 "^parked: $IP \\(the model took the round, no answer yet: the agent was cut off; agent ctl retry reruns it\\)\$" "$C" "$XF" agent status
xt "34f.4 ... ctl retry $IP -> 0" 0 '' "$C" "$XF" agent ctl retry "$IP"
xt "34f.4 ... listen $IP: answered" 0 '^echo: .*parked then cut' "$C" "$XF" agent listen "$IP"

# unchanged: a normal stop in the middle of a round
x "$C" "$XF" agent say slowonce "$W/cutf34n" 30 stopped normally; IN=$(printf '%s\n' "$OUT" | tail -1)
c "34f.5 (the round runs)" waitfor '[ -e "$W/cutf34n" ]' 200
xt "34f.5 ctl stop in the middle of a round -> 0" 0 '' "$C" "$XF" ctl stop
waitfor 'lsl "$K34" "$IF${TAB}stopped${TAB}$S"' 200
c "34f.5 ... save.json: the round kept as stopped (the agent stopped), no running round" eval 'norun34 "$XF" && grep -q "\"reason\": \"the agent stopped\"" "$XF/agent/save.json"'
start34 "$IF" "$XF"
xt "34f.5 ... started again: $IN waits, reason the agent stopped (as before)" 0 "^waiting: $IN \\(their round stopped: the agent stopped; " "$C" "$XF" agent status
x "$C" "$XF" agent say after the stop
xt "34f.5 ... the next message answers it" 0 '^echo: slowonce .* stopped normally \| after the stop$' "$C" "$XF" agent listen "$IN"

# unchanged: a round cut by the llm time limit, then the agent cut off while idle
xt "34f.6 (agent llm timeout 1)" 0 '' "$C" "$XF" agent llm timeout 1
x "$C" "$XF" agent ask slowonce "$W/cutf34t" 3 cut by the limit; IT=$(printf '%s\n' "$OUT" | tail -1)
t "34f.6 (the llm cut at 1 s: the round stops -> 3)" T '^llm failed: timed out after 1 s'
c "34f.6 kill -9 the agent (idle, a round cut by the limit waiting)" cut34 "$XF"
start34 "$IF" "$XF"
xt "34f.6 ... started again: $IT waits with its own reason (llm failed: timed out), not the cut-off one" 0 "^waiting: $IT \\(their round stopped: llm failed: timed out after 1 s" "$C" "$XF" agent status
xt "34f.6 (agent llm timeout default)" 0 '' "$C" "$XF" agent llm timeout default
xt "34f.6 ... the next message: the reminder in front of the cut words, as before" 0 '^echo: \(the last try at this was cut off after 1 s; check what is already done before doing it again\)$' "$C" "$XF" agent ask -t 10 after the limit

# a save.json of the old form: no running round in it (what the old agent left after kill -9)
x "$C" "$XF" agent say slowonce "$W/cutf34o" 30 old form; IO=$(printf '%s\n' "$OUT" | tail -1)
c "34f.7 (the round runs)" waitfor '[ -e "$W/cutf34o" ]' 200
cut34 "$XF"
python3 -c 'import json, sys; p = sys.argv[1]; d = json.load(open(p)); d["groups"] = [g for g in d.get("groups") or [] if g.get("where") != "running"]; json.dump(d, open(p, "w"))' "$XF/agent/save.json"
c "34f.7 (save.json made old: the running round taken out)" norun34 "$XF"
start34 "$IF" "$XF"
x "$C" "$XF" agent status
c "34f.7 ... a save.json of the old form is read: started, idle, no waiting line (as before)" [ "$OUT" = idle ]
xt "34f.7 ... its history kept" 0 'old form' "$C" "$XF" agent history ls -a
xt "34f.7 ... it answers" 0 '^echo: ' "$C" "$XF" agent ask -t 10 after the old form

# an eca, no screen (the llm path: claude -p): the CLI gets the cut words in the next turn
newx34; IE=$I34; XE=$X34
"$C" "$XE" agent llm set "$ME/eca-llm" claude --no-a2a > /dev/null
echo 30 > "$E21/pslow"; : > "$E21/ran.log"
x "$C" "$XE" agent say eca cut off; IE1=$(printf '%s\n' "$OUT" | tail -1)
c "34f.8 (an eca, no screen: claude -p runs the round)" waitfor 'grep -q "eca cut off" "$E21/ran.log"' 200
c "34f.8 save.json has the running round" run34 "$XE" "$IE1"
c "34f.8 kill -9 the eca in the middle of the round (with claude -p)" cut34 "$XE"
rm -f "$E21/pslow"
start34 "$IE" "$XE"
xt "34f.8 ... started again: $IE1 waits, reason the agent was cut off" 0 "^waiting: $IE1 \\(their round stopped: the agent was cut off; " "$C" "$XE" agent status
x "$C" "$XE" agent say eca after the cut
xt "34f.8 ... the next message: claude -p answers both; listen $IE1" 0 '^cli -p: eca cut off$' "$C" "$XE" agent listen "$IE1"
c "34f.8 ... claude -p got the cut words and the new ones in that turn" bash -c 'grep -qx "eca cut off" "$0" && grep -qx "eca after the cut" "$0"' "$E21/last-stdin"

"$C" "$K34" ctl stop > /dev/null 2>&1; waitfor "gone $K34P" 200
