#!/usr/bin/env bash
# p-eca-stay2.sh: checks what ends an eca's CLI that stays and what is refused meanwhile: a different start, close, open, clear, compact, stop, kill, limit, a slot.
# Boots a root of its own at <work>/r and starts src/eca-claude with the stub of eca-stay.lib.sh (never a real CLI).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-stay2 "$1" "$2"
. "$HERE/eca-stay.lib.sh"

stays() { ask "kw-bg ${1:-s}" >/dev/null; PID=$(clipid); n=$(starts); }
ended() {   # ended NAME WHY-REGEX: the CLI of before is gone, one new start, a log line with the reason
  chk "$1-old-gone" '^yes$' "$(gone_within 3 "$PID")"
  chk "$1-one-new" "^$((n + 1))\$" "$(starts)"
  chk "$1-logged" "ended before this call: $2; it ran: " "$(logged 'CLI that was still there')"
}

# 6. a call that cannot go in ends it first
start log
stays; got=$(ask same); chk same-goes-in "ans pid $PID\$" "$got"
chk same-one-start "^$n\$" "$(starts)"
python3 -c 'import base64, sys; open(sys.argv[1], "wb").write(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="))' "$W/a.png"
A ext add image >/dev/null
stays; got=$(A ask -t 40 --image "$W/a.png" picture)
chk image-answer 'ans' "$got"
ended image 'a round with images'
stays; got=$(ask plain-after); chk no-image-goes-in "ans pid $PID\$" "$got"
stays; got=$(ask /context)
chk slash-answer 'one-shot pid' "$got"
ended slash 'the prompt starts with "/"'
stays; A llm set "$H/lib/agent/eca/eca-llm" claude --model other >/dev/null; ask m >/dev/null
ended model 'it would now be started differently \(llm line\)'
stays; printf 'a new system text\n' | aos req "$P" agent system set >/dev/null 2>&1; ask sys >/dev/null
ended system 'it would now be started differently \(system\)'
mkdir -p "$W/other"
stays; aos req "$P" cwd set "$W/other" </dev/null >/dev/null 2>&1; ask cwd >/dev/null
ended cwd 'it would now be started differently \(working folder\)'
stays; A llm set "$H/lib/agent/eca/eca-llm" claude --fresh >/dev/null; ask f1 >/dev/null
ended fresh 'a new conversation every round'
stays; ask f2 >/dev/null
ended fresh-again 'a new conversation every round'
A llm set "$H/lib/agent/eca/eca-llm" claude >/dev/null

# 7. refused while it stays; close; compact does not end it
A ext add compact >/dev/null
A hook compact_failed add --name rec-cf "$W/rec" >/dev/null
ask one >/dev/null; ask two >/dev/null
stays
got=$(E open | one)
chk open-refused "^error: eca open: a CLI stays since $STAMP, running: 1 \\(local_bash make all\\).*nothing opened.* rc=1 \$" "$got"
chk open-wait-gives-up 'eca open --wait: waited 2 s and a CLI still stays' "$(E open --wait 2 | one)"
chk clear-refused "^error: cannot clear: a CLI stays since $STAMP, .*eca close.* rc=1 \$" "$(AR clear | one)"
chk compact-refused "^error: cannot compact: a CLI stays since $STAMP, .*eca close.* rc=1 \$" "$(AR compact | one)"
chk compact-no-event '^0$' "$(events compact_failed)"
chk compact-kept-it '^yes$' "$(alive "$PID" && echo yes || echo no)"
ctl done "job"
t0=$(ms); got=$(E open --wait 20 | one); d=$(($(ms) - t0))
chk open-wait-opens 'attach: .* rc=0 $' "$got"
chk open-wait-deadline '^yes$' "$([ "$d" -lt 15000 ] && echo yes || echo "$d ms")"
E close >/dev/null
stays
chk close-ends 'closed the CLI that stayed .*local_bash make all.*rc=0' "$(E close | one)"
chk close-gone '^yes$' "$(gone_within 2 "$PID")"
chk close-folder '^none$' "$(folder)"
got=$(ask after-close); chk close-next-resumes 'ans pid' "$got"

# the second compact check: asked while the round runs, the call leaves a CLI
aos req "$P" eca claude ext rm compact </dev/null >/dev/null 2>&1      # the agent compacts: nothing asked of the CLI first
E close >/dev/null
aos req "$P" agent ask -t 40 "kw-bg kw-slow last" </dev/null > "$W/ans" 2>&1 & ASK=$!
sleep 0.7
chk compact-after-wait "^error: cannot compact: a CLI stays since $STAMP, .* rc=1 \$" "$(AR compact -k 1 | one)"
wait $ASK
chk compact-after-wait-round 'ans bg slow pid' "$(cat "$W/ans")"

# eca close between two model calls: refused while the next round is on its way to the call
PID=$(clipid); n=$(starts)
printf '#!/bin/sh\ncat >/dev/null\nsleep 3\n' > "$W/slowhook"; chmod +x "$W/slowhook"
A hook before_llm add -b --name slow "$W/slowhook" >/dev/null
aos req "$P" agent ask -t 40 held </dev/null > "$W/ans" 2>&1 & ASK=$!
sleep 1
chk close-between-refused '^error: eca close: it is answering .* rc=1 $' "$(E close | one)"
wait $ASK
chk close-between-goes-in "ans pid $PID\$" "$(cat "$W/ans")"
A hook before_llm rm slow >/dev/null

# the CLI's stderr over two calls does not hold them
t0=$(ms); a=$(ask "kw-loud l1"); b=$(ask "kw-loud l2"); d=$(($(ms) - t0))
chk loud-answers "^ans loud pid $PID ans loud pid $PID \$" "$(printf '%s\n%s\n' "$a" "$b" | one)"
chk loud-not-held '^yes$' "$([ "$d" -lt 6000 ] && echo yes || echo "$d ms")"

# ctl cancel with no round running leaves it alone; the agent stopping ends it
chk cancel-nothing 'nothing to cancel' "$(A ctl cancel)"
chk cancel-left-it '^yes$' "$(alive "$PID" && echo yes || echo no)"
K=$(keeper)
stop
chk stop-ends '^yes$' "$(gone_within 5 "$PID" "$K")"

# the agent killed -9
start log
stays; K=$(keeper)
AGENT=$(sed -n 's/^{"agent": \[\([0-9]*\),.*/\1/p' "$P/eca/agent-proc.json")
kill -9 "${AGENT:-999999999}"
chk killed-agent-ends '^yes$' "$(gone_within 3 "$PID" "$K")"

# the CLI dies between two rounds: the folder goes, a line in X/log, the next round starts one
start log
stays; K=$(keeper)
ctl exit
chk died-keeper-gone '^yes$' "$(gone_within 5 "$PID" "$K")"
chk died-folder '^yes$' "$(upto 3 nofolder)"
chk died-logged 'the CLI that stayed ended by itself \(exit 3\)' "$(logged 'ended by itself')"
chk died-next 'ans pid' "$(ask next)"
chk died-one-new "^$((n + 1))\$" "$(starts)"
# the keeper killed -9 between two rounds: the next one ends what is left and starts anew
stays; K=$(keeper)
kill -9 "${K:-999999999}"
chk dead-keeper-next 'ans pid' "$(ask next)"
chk dead-keeper-old-gone '^yes$' "$(gone_within 3 "$PID")"
chk dead-keeper-one-new "^$((n + 1))\$" "$(starts)"

# the llm time limit on a round that went in ends the CLI with it
start log
stays; K=$(keeper)
A llm timeout 3 >/dev/null
aos req "$P" agent ask -t 40 kw-hang </dev/null > "$W/ans" 2>&1 & ASK=$!
chk round-limit-went-in '^yes$' "$(upto 3 grep -q "^IN $PID hang" "$S/log.$N")"
chk round-limit-ends '^yes$' "$(gone_within 8 "$PID" "$K")"
wait $ASK
chk round-limit-failed 'timed out|llm failed' "$(cat "$W/ans")"

# the limit, from the last reply; a turn of its own does not extend it
start log
A llm timeout 4 >/dev/null
stays; K=$(keeper)
t0=$(ms); sleep 2; ctl own "still here"
chk limit-ends '^yes$' "$(gone_within 8 "$PID" "$K")"
d=$(($(ms) - t0))
chk limit-from-reply '^yes$' "$([ "$d" -ge 3000 ] && [ "$d" -lt 5800 ] && echo yes || echo "$d ms")"
chk limit-logged 'the CLI that stayed was ended: 4 s \(the llm time limit\) after its last reply; it ran: 1 \(local_bash make all\)' "$(logged 'stayed was ended')"
chk limit-own-kept '^1$' "$(entries 'still here')"

# an eca kernel with limit 1: one slot held over call 1, the stay and call 2, free after eca close
k=$(aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" 2>&1) || die exec-kernel "$k"
K=$R/kernel/procs/eca-kernel
for i in $(seq 100); do aos req "$K" eca-kernel queue >/dev/null 2>&1 && break; sleep 0.1; done
echo '[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 1, "then": "wait"}]' > "$K/eca-kernel/limits.json"
q() { aos req "$K" eca-kernel queue 2>&1 | head -1; }
start log
A llm set "$H/lib/agent/eca/eca-llm" claude --eca-kernel "$K" >/dev/null
stays
chk slot-held 'running 1 waiting 0' "$(q)"
t0=$(ms); got=$(ask two); d=$(($(ms) - t0))
chk slot-call-2 "ans pid $PID\$" "$got"
chk slot-call-2-no-wait '^yes$' "$([ "$d" -lt 3000 ] && echo yes || echo "$d ms")"
chk slot-still-one 'running 1 waiting 0' "$(q)"
E close >/dev/null
chk slot-free '^yes$' "$(upto 8 sh -c "aos req '$K' eca-kernel queue | head -1 | grep -q 'running 0 waiting 0'")"

# eca open --wait: one deadline for the staying CLI and the slot
stays
aos-eca-run --eca-kernel "$K" claude -- sleep 20 </dev/null >/dev/null 2>&1 & HOLDER=$!
chk holder-waits '^yes$' "$(upto 5 sh -c "aos req '$K' eca-kernel queue | head -1 | grep -q 'waiting 1'")"
( sleep 3; ctl done "job" ) &
t0=$(ms); got=$(E open --wait 8 | one); d=$(($(ms) - t0))
chk open-slot-refused '^error: .*slot.* rc=1 $' "$got"
chk open-one-deadline '^yes$' "$([ "$d" -ge 6000 ] && [ "$d" -lt 10500 ] && echo yes || echo "$d ms")"
kill "$HOLDER" 2>/dev/null; wait $HOLDER 2>/dev/null
chk never-two '^0$' "$(cat "$S"/log.* | grep -c '^BOTH')"
finish
