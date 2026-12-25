#!/usr/bin/env bash
# p-eca-round.sh: a round and the eca screen (fake CLI, never a real one): messages put in once however often they are tried, cancelled ones told, a start question answered, the old CLI waited for.
# Boots <work>/r. The fake CLI is eca/yield-stub.py with eca/yieldscreen.py: a menu (/model) or the trust question keeps it from reading its inbox.
HERE=$(dirname "$(realpath "$0")")/../eca
. "$HERE/../decl/lib.sh"
init eca-round "$1" "$2"
. "$HERE/yield-lib.sh"
mkdir -p "$W/trust" "$W/linger"
boot "$W/r"

line() { A llm set "$H/bin/aos-eca-llm" claude --a2a-wait "$1" --dangerously-skip-permissions >/dev/null; }
menu() { screen_type /model; waitfor 10 has '^MENU-OPEN' || ok menu 1 "$(cat "$LG")"; }
key() { S send-keys -t "$SN" -l -- "$1"; }
times() { count "^PROMPT .*$1"; }
once_each() {      # once_each TAG WORD...: each word reached a CLI exactly once
  local t=$1 w bad=; shift
  for w in "$@"; do [ "$(times "$w")" = 1 ] || bad="$bad $w:$(times "$w")"; done
  [ -z "$bad" ]; ok "$t" $? "$bad $(prompts)"
}
agent_pid() { python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]]["pid"])' "$R/kernel/registry.json" "$CUR"; }
stalled() { [[ $(A status) == *waiting:* ]]; }
hist() { A history ls; }
hist_has() { hist | grep -q -- "$1"; }

# --- the words of a round that stopped waiting are not put in a second time
mk again; line 2
E open >/dev/null; menu
A ask -t 20 say-one > "$W/o/ask" 2>&1; waitfor 10 stalled; ok times-out $? "$(cat "$W/o/ask")"
A say say-two >/dev/null; sleep 1; waitfor 15 stalled
A ctl retry >/dev/null; sleep 1; waitfor 15 stalled; ok still-waits $? "$(A status)"
key 1; waitfor 10 has '^STOP'; sleep 1
A ctl retry >/dev/null
waitfor 15 idle; ok ends-idle $? "$(A status)"
once_each once say-one say-two
hist_has 'stub answer .*say-one' && hist_has 'stub answer .*say-two'; ok answers-kept $? "$(hist)"
A ask -t 20 say-three | grep -q 'stub answer (screen) to: say-three$'; ok next-is-its-own $? "$(hist)"
done_case

# --- the same with the agent killed (kill -9) while the words wait; the screen stays
mk killed; line 2
E open >/dev/null; menu
A say say-one >/dev/null; waitfor 15 stalled
AG=$(agent_pid); tr '\0' ' ' < "/proc/$AG/cmdline" 2>/dev/null | grep -qF -- "$H/" && kill -9 "$AG"; ok agent-killed $? "$AG"
waitfor 10 gone "$AG"; sleep 1
start_again() { aos req "$R" kernel start "$CUR" </dev/null >/dev/null 2>&1 && A status >/dev/null; }
waitfor 20 start_again
screen_up; ok screen-stayed $? "$(A status)"
A say say-two >/dev/null; sleep 1; waitfor 15 stalled
key 1; waitfor 10 has '^STOP'; sleep 1
stalled && A ctl retry >/dev/null
waitfor 15 idle; ok ends-idle $? "$(A status)"
once_each once say-one say-two
hist_has 'stub answer .*say-one'; ok answer-kept $? "$(hist)"
done_case

# --- ctl cancel after the wait was given up: the agent's log says the CLI may still answer
mk cancel; line 2
E open >/dev/null; menu
A say say-gone >/dev/null; waitfor 15 stalled
A ctl cancel >/dev/null; ok cancel-is-0 $?
waitfor 5 grep -q 'cancelled while its words were put into the screen, but the CLI had not taken them in yet' "$P/log"; ok log-line $? "$(tail -5 "$P/log")"
key 1; waitfor 10 has '^STOP'
A ask -t 20 say-new | grep -q 'stub answer (screen) to: say-new$'; ok next-is-its-own $? "$(hist)"
once_each once say-gone say-new
done_case

# --- ... and when its turn runs by then, one Escape stops it
mk running; line 2; echo 30 > "$W/slow/running"
E open >/dev/null; menu
A say say-long >/dev/null; waitfor 15 stalled
key 1; waitfor 10 has '^PROMPT .*say-long'; sleep 0.5
A ctl cancel >/dev/null; waitfor 5 has '^ESC'; ok escape $? "$(cat "$LG") $(tail -3 "$P/log")"
[ "$(count '^ESC')" = 1 ]; ok one-escape $?
done_case
# --- the screen's tmux server killed from outside, its CLI slow to end: the next CLI starts after it, of a round and of eca open
mk tmuxdead; echo 3 > "$W/linger/tmuxdead"; echo 30 > "$W/slow/tmuxdead"
E open >/dev/null; waitfor 15 screen_ready; OLD=$(pid_of screen)
A say say-one >/dev/null; waitfor 10 has '^PROMPT screen'
S kill-server; sleep 0.3
kill -0 "$OLD"; ok old-cli-still-ends $?
waitfor 25 idle; ok runs-again $? "$(A status)"
grep -q 'the CLI of the screen that is gone ended by itself after' "$P/log"; ok log-line $? "$(tail -5 "$P/log")"
! has '^CONFLICT'; ok round-waits $? "$(cat "$LG")"
E open >/dev/null; waitfor 15 screen_ready; OLD=$(pid_of screen)
S kill-server; E open >/dev/null; ok opens-again $?
waitfor 15 screen_ready; ! kill -0 "$OLD" 2>/dev/null; ok open-waits $? "$(cat "$LG")"
done_case

# --- one that does not end: ended after the limit
mk tmuxstuck; echo 60 > "$W/linger/tmuxstuck"
E open >/dev/null; waitfor 15 screen_ready; OLD=$(pid_of screen)
S kill-server; A ask -t 25 say-one | grep -q 'stub answer (off)'; ok answered $? "$(A status)"
gone "$OLD"; ok old-cli-ended $?
grep -q 'the CLI of the screen that is gone was ended after 5' "$P/log"; ok log-line $? "$(tail -5 "$P/log")"
done_case

# --- the trust question answered: a round that waited only for the CLI's start runs again by itself, once
trust_shown() { S capture-pane -p -t "$SN" | grep -q 'Trust this folder'; }
mk trust; touch "$W/trust/trust"
E open >/dev/null; waitfor 15 trust_shown
A say say-one >/dev/null; waitfor 25 stalled
[[ $(A status) == *'the round runs again by itself once that CLI has started'* ]]; ok status-says $? "$(A status)"
[ "$(times say-one)" = 0 ]; ok nothing-put-in $?
key 1; waitfor 15 hist_has 'stub answer (screen) to: say-one'; ok runs-by-itself $? "$(A status; tail -5 "$P/log")"
waitfor 5 idle; ok ends-idle $? "$(A status)"
once_each once say-one
[ "$(grep -c 'its CLI has started' "$P/log")" = 1 ]; ok one-rerun $? "$(tail -5 "$P/log")"
done_case

# --- a round that stopped for another reason (its words are in the inbox) does not
mk other; line 2
E open >/dev/null; menu
A say say-one >/dev/null; waitfor 15 stalled; sleep 3
! grep -q 'its CLI has started' "$P/log"; ok no-rerun $? "$(tail -5 "$P/log")"
stalled; ok still-waits $?
done_case

# --- what ask says when the screen stopped its round is what happens
mk words; line 2
E open >/dev/null; menu
OUT=$(A ask -t 20 say-one)
[[ $OUT == *'runs again by itself once the screen is gone'* && $OUT != *'goes to the model again with'* ]]; ok screen-open $? "$OUT"
key 1; waitfor 10 has '^STOP'; A ctl retry >/dev/null; waitfor 15 idle
echo 20 > "$W/slow/words"
ask_bg gone say-two; waitfor 10 has '^PROMPT screen .*say-two'; S kill-server; waitfor 20 ended gone
[[ $(rc_of gone) = 3 && $(o gone) == *'The round runs again by itself now'* && $(o gone) != *'next message'* ]]; ok screen-gone $? "$(o gone)"
waitfor 25 hist_has 'stub answer (off) to: say-two'; ok it-did $? "$(A status)"
done_case
finish
