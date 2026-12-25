#!/usr/bin/env bash
# p-eca-stopblock.sh: a turn in the eca screen that goes on because another Stop hook blocked its Stop: the round, status, close and the busy mark wait for its true end.
# Boots <work>/r. The fake CLI is eca/yield-stub.py with eca/yieldscreen.py; <work>/block/<name>, <work>/queue/<name>, <work>/nostatus/<name>: see there.
HERE=$(dirname "$(realpath "$0")")/../eca
. "$HERE/../decl/lib.sh"
init eca-stopblock "$1" "$2"
. "$HERE/yield-lib.sh"
boot "$W/r"

opened() { mk "$1"; A llm set "$H/bin/aos-eca-llm" claude --a2a-wait 5 --dangerously-skip-permissions >/dev/null; E open >/dev/null; waitfor 15 screen_ready; }
blocks() { printf '%s\n' "$@" > "$W/block/$CUR"; }      # one line a blocked Stop
marked() { [ -e "$P/eca/busy" ]; }
free() { ! marked && [ ! -e "$P/eca/a2a/stopping" ]; }
asked() { A ask -t 40 "$@" > "$W/o/$CUR" & ASK=$!; }
hist() { A history ls; }
now_ms() { date +%s%3N; }
stops_told() { grep -c '"ev": "stop"' "$P/eca/a2a/events.jsonl"; }

# --- blocked once, twice, and after slow Stop hooks: the last answer, whole; busy and close refused meanwhile
for way in once twice slow; do
  opened $way
  case $way in
    once) blocks '{"say": "last-word", "secs": 4}';;
    twice) blocks '{"say": "middle", "secs": 2}' '{"say": "last-word", "secs": 2}';;
    slow) blocks '{"say": "last-word", "secs": 2, "slow": 3}';;
  esac
  asked say-one; waitfor 10 has '^BLOCKED'; ok blocked $? "$(cat "$LG")"; [ $way = slow ] || sleep 1.5
  [ "$(A status | head -1)" = busy ] && marked; ok busy-goes-on $? "$(A status)"
  got=$(E close); rc=$?; [ $rc != 0 ] && grep -q answering <<<"$got"; ok close-refused $? "$rc $got"
  wait $ASK; grep -qx last-word "$W/o/$way"; ok last-answer $? "$(cat "$W/o/$way")"
  [ "$(hist | tail -n +2)" = "$(printf '2\tassistant\tlast-word')" ]; ok history $? "$(hist)"
  waitfor 3 free; ok free $? "$(ls "$P/eca" "$P/eca/a2a")"
  [ "$(count '^PROMPT ')" = 1 ] && [ "$(stops_told)" = 1 ]; ok once $? "$(cat "$LG" "$P/eca/a2a/events.jsonl")"
  t=$(now_ms); got=$(A ask -t 20 say-two); t=$(($(now_ms) - t))
  grep -q 'to: say-two$' <<<"$got" && [ $t -lt 6000 ]; ok next-is-its-own $? "$t ms: $got"
  done_case
done

# --- cancelled in the part after the block: one Escape, nothing booked, the next round its own
opened cancel; blocks '{"say": "last-word", "secs": 20}'
A say say-one >/dev/null; waitfor 10 has '^BLOCKED'; sleep 1
A ctl cancel >/dev/null; waitfor 5 has '^ESC'; ok escape $? "$(cat "$LG"; tail -3 "$P/log")"
waitfor 5 free; ok free $? "$(ls "$P/eca" "$P/eca/a2a")"
sleep 1.5; ! grep -q '"ev": "stop"' "$P/eca/a2a/events.jsonl"; ok no-stop-line $? "$(cat "$P/eca/a2a/events.jsonl")"
got=$(A ask -t 20 say-two); grep -q 'to: say-two$' <<<"$got"; ok next-is-its-own $? "$got"
done_case

# --- a person's Escape in that part drops the round; an error there ends it with the CLI's reason
opened escape; blocks '{"say": "last-word", "secs": 20}'
A say say-one >/dev/null; waitfor 10 has '^BLOCKED'; sleep 1; S send-keys -t "$SN" Escape
waitfor 10 idle && waitfor 3 free; ok idle $? "$(A status)"
sleep 1; ! hist | grep -q assistant; ok not-booked $? "$(hist)"
done_case
opened fails; blocks '{"say": "last-word", "secs": 2}'; printf 'null\n{"error": "server_error", "last_assistant_message": "API Error: 500"}\n' > "$W/fail/fails"
A say say-one >/dev/null; waitfor 15 grep -q 'API Error: 500' "$P/agent/status"; ok status-says $? "$(A status; cat "$P/eca/a2a/events.jsonl")"
waitfor 3 free; ok free $? "$(ls "$P/eca" "$P/eca/a2a")"
done_case

# --- a person's own turn, blocked: the CLI counts as busy to its end
opened person; blocks '{"say": "last-word", "secs": 3}'
screen_type my-own; waitfor 10 has '^BLOCKED'; sleep 1; marked; ok marked $? "$(ls "$P/eca")"
waitfor 6 free; ok free $? "$(ls "$P/eca" "$P/eca/a2a")"; has '^STOP'; ok at-its-end $? "$(cat "$LG")"
done_case

# --- words that wait behind the running turn: their turn starts right at its end, with no prompt hook: both answers come
opened behind; : > "$W/queue/behind"; echo 3 > "$W/slow/behind"
asked say-one; waitfor 10 has '^PROMPT .*say-one'; screen_type "SLEEP 4 q1 say-own"; waitfor 5 has '^PROMPT .*say-own'; waitfor 10 has '^STOP'; sleep 1
marked && [ "$(A status | head -1)" = busy ]; ok busy-goes-on $? "$(A status)"
wait $ASK; grep -q 'to: say-one$' "$W/o/behind" && grep -q 'to: say-own$' "$W/o/behind"; ok both-answers $? "$(cat "$W/o/behind" "$LG")"
waitfor 3 free; ok free $? "$(ls "$P/eca" "$P/eca/a2a")"
done_case

# --- a CLI that says no status: the turn ends at its Stop hook, nothing stays busy
: > "$W/nostatus/silent"; opened silent
got=$(A ask -t 20 say-one); grep -q 'to: say-one$' <<<"$got" && free; ok answered $? "$got"
done_case

# --- the CLI killed in the part after the block: no stop line, the process that watched it is gone
opened killed; blocks '{"say": "last-word", "secs": 20}'
screen_type my-own; waitfor 10 has '^BLOCKED'; sleep 0.5; c=$(pid_of screen)
tr '\0' ' ' < "/proc/$c/cmdline" | grep -qF -- "$W/stub/" && kill -9 "$c"
waitfor 5 free; ok free $? "$(ls "$P/eca" "$P/eca/a2a")"; sleep 0.5
! pgrep -u "$USER" -f "eca-a2a-hook $P\$" >/dev/null; ok no-process-left $? "$(pgrep -u "$USER" -af "eca-a2a-hook $P")"
done_case
finish
