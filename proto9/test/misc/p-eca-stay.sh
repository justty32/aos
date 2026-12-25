#!/usr/bin/env bash
# p-eca-stay.sh: checks an eca's CLI that stays after its answer: the next round goes into it, its own turns, a late or lingering end, and 50 asks in a row.
# Boots a root of its own at <work>/r and starts src/eca-claude with the stub of eca-stay.lib.sh (never a real CLI).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-stay "$1" "$2"
. "$HERE/eca-stay.lib.sh"

# 1. the answer at once, the CLI stays
start log
A hook background_done add --name rec-bd "$W/rec" >/dev/null
t0=$(ms); got=$(ask "kw-bg first"); d=$(($(ms) - t0))
chk answer 'ans bg pid [0-9]+$' "$got"
chk answer-at-once '^yes$' "$([ "$d" -lt 2500 ] && echo yes || echo "$d ms")"
chk idle '^idle$' "$(line1)"
chk bg-line "^background: only background work left since $STAMP: 1 \\(local_bash make all\\)\$" "$(bgl)"
PID=$(clipid); K=$(keeper)
chk stub-alive '^yes$' "$(alive "$PID" && alive "$K" && echo yes || echo no)"

# 2. the next round goes into it: the same process, one start, its own results only
chk second-same-pid "ans pid $PID\$" "$(ask second)"
chk one-start '^1$' "$(starts)"
chk second-stays '^yes$' "$(alive "$PID" && echo yes || echo no)"
chk usage-per-call '^2$' "$(usage_of round)"
chk history-two '^2$' "$(entries 'assistant')"

# a sentence said during a call that went in joins it
aos req "$P" agent ask -t 40 "kw-slow third" </dev/null > "$W/ans" 2>&1 & ASK=$!
upto 5 grep -q "^IN $PID slow" "$S/log.$N" >/dev/null
A say join-me >/dev/null
wait $ASK
chk join-in-kept "^ans slow pid $PID\|\|ans pid $PID\|\$" "$(tr '\n' '|' < "$W/ans")"
chk join-once '^1$' "$(entries 'user.*join-me')"
chk join-no-new-cli '^1$' "$(starts)"

# 3. a turn of its own: history, event, log and usage; not in agent tokens
tok=$(A tokens)
ctl own "a job told"
chk own-entry '^yes$' "$(upto 5 grep -q . "$W/events")"
chk own-history-once '^1$' "$(entries 'a job told')"
chk own-event "\"event\": \"background_done\".*\"at\": \"$STAMP\", \"text\": \"a job told\"" "$(cat "$W/events")"
chk own-log 'eca-llm: a turn of the CLI.s own: a job told' "$(logged 'own:')"
chk own-usage '^1$' "$(usage_of own)"
chk own-not-in-tokens "^same\$" "$([ "$(A tokens)" = "$tok" ] && echo same || A tokens)"
chk own-file-gone '^0$' "$(ls "$P/eca/own" 2>/dev/null | wc -l)"
chk own-idle '^idle$' "$(line1)"

# a failed own turn: log and usage only
ctl fail "it broke"
chk failed-log '^yes$' "$(upto 5 grep -q 'own failed: it broke' "$P/log")"
sleep 1.5
chk failed-no-entry '^0$' "$(entries 'it broke')"
chk failed-no-event '^0$' "$(events 'it broke')"
chk failed-usage '^2$' "$(usage_of own)"

# the set empties, a turn, a result: the CLI ends and the folder goes
ctl done "job done"
chk ends-after-work '^yes$' "$(gone_within 8 "$PID" "$K")"
chk folder-gone '^yes$' "$(upto 5 nofolder)"
chk done-entry '^1$' "$(entries 'job done')"
chk done-once '^1$' "$(events '"text": "job done"')"
chk after-end-line '^none$' "$(bgl)"
chk after-end-file '^0$' "$(grep -c '^background:' "$P/agent/status")"

# 4. a round that goes in during a turn of its own: that turn's result is not in the reply
ask "kw-bg again" >/dev/null; PID=$(clipid); n=$(starts)
ctl start
chk turn-line "^background: a turn of the CLI's own since $STAMP" "$(upto 4 sh -c "aos req '$P' agent status | grep -q 'own since'" >/dev/null; bgl)"
chk turn-status-idle '^idle$' "$(line1)"
aos req "$P" agent ask -t 40 during </dev/null > "$W/ans" 2>&1 & ASK=$!
sleep 1.5
ctl end "own words"
wait $ASK
chk during-answer "^ans pid $PID\$" "$(cat "$W/ans")"
chk during-same-cli "^$n\$" "$(starts)"
chk during-own-entry '^1$' "$(entries 'own words')"
chk during-answer-once '^1$' "$(entries "ans pid $PID")"

# 5. cancel of a round that went in: the CLI ends, the round is dropped
ask "kw-bg third" >/dev/null; PID=$(clipid); n=$(starts)
aos req "$P" agent ask -t 40 "kw-hang cancelled-one" </dev/null > "$W/ans" 2>&1 & ASK=$!
chk hang-in '^yes$' "$(upto 5 grep -q "^IN $PID hang" "$S/log.$N")"
A ctl cancel >/dev/null
chk cancel-gone '^yes$' "$(gone_within 5 "$PID")"
wait $ASK
chk cancel-dropped '^0$' "$(entries 'cancelled-one')"
chk cancel-same-cli "^$n\$" "$(starts)"

# the late set: the answer is not held by it
start log
t0=$(ms); got=$(ask "kw-late one"); d=$(($(ms) - t0)); PID=$(clipid)
chk late-answer "ans late pid $PID" "$got"
chk late-not-held '^yes$' "$([ "$d" -lt 3500 ] && echo yes || echo "$d ms")"
chk late-line 'only background work left' "$(upto 4 sh -c "aos req '$P' agent status | grep -q '^background:'" >/dev/null; bgl)"
# its stdin is closed already: the next round waits for its end, then ends it and starts anew
t0=$(ms); got=$(ask two); d=$(($(ms) - t0))
chk shut-new-cli '^2$' "$(starts)"
chk shut-answer "ans pid $(clipid)\$" "$got"
chk shut-waited '^yes$' "$([ "$d" -ge 9000 ] && [ "$d" -lt 20000 ] && echo yes || echo "$d ms")"
chk shut-old-gone '^yes$' "$(gone_within 1 "$PID")"
chk shut-logged 'had not ended 10 s later; it ran: ' "$(logged 'CLI that was still there')"

# nothing left running: the reply comes after the CLI's end; one that does not end is not waited for past 5 s
t0=$(ms); ask "kw-slowend x" >/dev/null; d=$(($(ms) - t0))
chk reply-after-end '^yes$' "$(grep -q "^END $(clipid)" "$S/log.$N" && [ "$d" -ge 1000 ] && echo yes || echo "$d ms")"
chk reply-no-record '^none$' "$(folder)"
t0=$(ms); got=$(ask "kw-linger y"); d=$(($(ms) - t0)); PID=$(clipid)
chk linger-answer "ans linger pid $PID" "$got"
chk linger-five '^yes$' "$([ "$d" -ge 4800 ] && [ "$d" -lt 9000 ] && echo yes || echo "$d ms")"
chk linger-stays 'a CLI stays since' "$(upto 3 sh -c "aos req '$P' agent status | grep -q '^background:'" >/dev/null; bgl)"
chk linger-close 'closed the CLI that stayed' "$(E close | one)"
chk linger-gone '^yes$' "$(gone_within 2 "$PID")"

# 8. 50 asks in a row, the task ending just after each result, some asks at the moment the keeper closes
start log
bad=0
for i in $(seq 50); do
  got=$(ask "kw-race r$i")
  printf '%s' "$got" | grep -Eq '^ans race pid [0-9]+$' || { bad=$((bad+1)); echo "  ask $i: $got"; }
  case $i in 5|15|25|35|45) sleep 1.9;; 10|20|30|40) sleep 2.05;; esac
done
chk race-all-answered '^0$' "$bad"
chk race-once '^50$' "$(entries 'assistant.*ans race')"
chk race-never-two '^0$' "$(grep -c '^BOTH' "$S/log.$N")"
chk race-some-closed '^yes$' "$([ "$(starts)" -ge 2 ] && echo yes || starts)"
chk race-stayed '^yes$' "$([ "$(starts)" -lt 40 ] && echo yes || starts)"
E close >/dev/null

# the off switch: nothing stays, a round ends when its CLI does
start log --env 'AOS_ECA_STAY=0'
aos req "$P" agent ask -t 40 "kw-bg off" </dev/null > "$W/ans" 2>&1 & ASK=$!
upto 5 grep -q '^EOF' "$S/log.$N" >/dev/null
sleep 1
chk off-held '^busy$' "$(line1)"
chk off-line 'only background work left' "$(bgl)"
ctl done "off job"
wait $ASK
chk off-answer '^ans bg pid [0-9]+\|\|off job\|$' "$(tr '\n' '|' < "$W/ans")"
chk off-no-record '^none$' "$(folder)"
chk off-no-own '^0$' "$(usage_of own)"

# taken in once, also when the agent stopped before taking it in
start log
ask plain >/dev/null
stop
mkdir -p "$P/eca/own"
printf '{"at": "2026-01-01T00:00:00Z", "text": "said while stopped"}' > "$P/eca/own/00000000000000000001.json"
aos req "$R" kernel start "$N" >/dev/null 2>&1
chk stopped-taken '^yes$' "$(upto 8 sh -c "aos req '$P' agent history ls -a | grep -q 'said while stopped'")"
stop
aos req "$R" kernel start "$N" >/dev/null 2>&1
upto 8 sh -c "aos req '$P' agent status" >/dev/null
sleep 1
chk stopped-once '^1$' "$(entries 'said while stopped')"
chk stopped-file-gone '^0$' "$(ls "$P/eca/own" | wc -l)"
# agent clear drops what was not taken in
printf '{"at": "2026-01-01T00:00:00Z", "text": "dropped by clear"}' > "$P/eca/own/00000000000000000002.json"
chk clear-rc 'rc=0' "$(AR clear)"
ask after >/dev/null
chk clear-drops '^0 0$' "$(entries 'dropped by clear') $(ls "$P/eca/own" | wc -l)"
finish
