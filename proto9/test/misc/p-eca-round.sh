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
finish
