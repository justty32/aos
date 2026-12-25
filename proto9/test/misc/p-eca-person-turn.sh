#!/usr/bin/env bash
# p-eca-person-turn.sh: words of a round that joined a turn a person started in the eca screen: a cancel or the time limit does not stop the person's turn.
# Boots <work>/r. The fake CLI is eca/yield-stub.py with eca/yieldscreen.py; <work>/join/<name> lets words join a running turn.
HERE=$(dirname "$(realpath "$0")")/../eca
. "$HERE/../decl/lib.sh"
init eca-person-turn "$1" "$2"
. "$HERE/yield-lib.sh"
boot "$W/r"

stalled() { [[ $(A status) == *waiting:* ]]; }
settled() { idle && ! stalled; }
hist_has() { A history ls | grep -q -- "$1"; }
stops() { count '^STOP '; }
stopped_n() { [ "$(stops)" -ge "$1" ]; }
no_esc() { ! has '^ESC'; ok no-escape $? "$(cat "$LG"; grep 'eca: round' "$P/log")"; }
opened() { mk "$1"; : > "$W/join/$1"; A llm set "$H/bin/aos-eca-llm" claude --a2a-wait 5 --dangerously-skip-permissions >/dev/null; E open >/dev/null; waitfor 15 screen_ready; }
joined() { screen_type "$1"; waitfor 10 has '^PROMPT screen .*my-own'; A say say-one >/dev/null; waitfor 10 has '^PROMPT screen .*say-one'; ok joined $? "$(cat "$LG")"; sleep 0.5; }
own_next() { local got; got=$(A ask -t 20 say-two); grep -q 'stub answer (screen) to: say-two$' <<<"$got"; ok next-is-its-own $? "$got"; }

# --- cancelled: the person's turn goes on to its end, its answer is not the round's; also a turn started by a / command of the person's
for way in cancel command; do
  opened $way
  [ $way = command ] && joined "/do SLEEP 6 own my-own" || joined "SLEEP 6 own my-own"
  A ctl cancel >/dev/null; sleep 1; no_esc
  grep -q "round m1 cancelled while its words were already taken into a turn a person started" "$P/log"; ok log-line $? "$(tail -3 "$P/log")"
  waitfor 10 stopped_n 1; ok turn-ends $? "$(cat "$LG")"; sleep 2
  settled && ! hist_has say-one; ok not-booked $? "$(A status; A history ls)"
  ! grep -q my-own "$P"/eca/a2a/*; ok words-not-kept $? "$(cat "$P/eca/a2a/events.jsonl")"
  own_next
  done_case
done

# --- the llm time limit: the same, and the round gets the answer when that turn has ended
opened limit; A llm timeout 2 >/dev/null
joined "SLEEP 7 own my-own"; waitfor 10 stalled; sleep 1.5; no_esc
stalled && A status | grep -q 'goes on by itself once that turn has ended'; ok status-says $? "$(A status)"
waitfor 12 hist_has 'stub answer (screen) to: say-one'; ok answered $? "$(A status; A history ls; tail -4 "$P/log")"
[ "$(count '^PROMPT .*say-one')" = 1 ]; ok once $? "$(prompts)"
done_case

# --- a turn our words started, the person's joining it: stopped as before
opened ours; A say "say-one SLEEP 20 o1" >/dev/null; waitfor 10 has '^PROMPT screen .*say-one'
screen_type my-own; waitfor 10 has '^PROMPT screen .*my-own'; sleep 0.5
A ctl cancel >/dev/null; waitfor 5 has '^ESC'; ok escape $? "$(cat "$LG"; tail -3 "$P/log")"
done_case
finish
