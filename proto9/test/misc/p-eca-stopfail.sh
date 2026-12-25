#!/usr/bin/env bash
# p-eca-stopfail.sh: the CLI in the eca screen (a fake one) ends its turn by an error (StopFailure): the round fails at once with that reason and is not put in again by itself.
# Boots <work>/r. The fake CLI is eca/yield-stub.py with eca/yieldscreen.py: <work>/fail/<name> says which turns fail and how. The last case: what ask says after the llm time limit.
HERE=$(dirname "$(realpath "$0")")/../eca
. "$HERE/../decl/lib.sh"
init eca-stopfail "$1" "$2"
. "$HERE/yield-lib.sh"
boot "$W/r"

line() { A llm set "$H/bin/aos-eca-llm" claude --a2a-wait "$1" --dangerously-skip-permissions >/dev/null; }
key() { S send-keys -t "$SN" -l -- "$1"; }
menu() { screen_type /model; waitfor 10 has '^MENU-OPEN' || ok menu 1 "$(cat "$LG")"; }
fails() { printf '%s\n' "$@" > "$W/fail/$CUR"; }      # fails JSON...: one line a turn, null: that one is answered
stalled() { [[ $(A status) == *waiting:* ]]; }
settled() { idle && ! stalled; }
hist_has() { A history ls | grep -q -- "$1"; }
shows() { A status | grep '^waiting:' | grep -qF -- "$1"; }
times() { count "^PROMPT .*$1"; }
once_only() { [ "$(times "$2")" = 1 ]; ok "$1" $? "$(prompts)"; }
LIMIT='{"error":"rate_limit","error_details":"429","last_assistant_message":"You'"'"'ve hit your session limit · resets 3:45pm"}'
BUSY='{"error":"server_error","last_assistant_message":"API Error: Repeated 529\nOverloaded errors"}'
opened() { mk "$1"; line 2; shift; fails "$@"; E open >/dev/null; waitfor 15 screen_ready; }

# --- a usage limit: ask and status say it, with the time; closing the screen does not send it again, the next message does
opened limit "$LIMIT"
ask_bg a say-one; waitfor 8 ended a; ok ends-at-once $? "$(A status; cat "$LG")"
[ "$(rc_of a)" = 3 ] && o a | grep -qF "ended the turn at a usage limit: You've hit your session limit · resets 3:45pm"; ok ask-says $? "$(rc_of a) $(o a)"
shows "at a usage limit: You've hit your session limit · resets 3:45pm"; ok status-says $? "$(A status)"
o a | grep -q 'goes to the model again with the next message'; ok ask-says-what-next $? "$(o a)"
sleep 3; E close >/dev/null; sleep 3
once_only not-sent-again say-one
got=$(A ask -t 30 say-two); grep -q 'stub answer (off) to: .*' <<<"$got" && [ "$(times say-one)" = 2 ]; ok next-message $? "$got $(prompts)"
waitfor 10 settled; ok ends-idle $? "$(A status)"
done_case

# --- another error, on one line; ctl retry puts it into the same screen
opened error "$BUSY"
A say say-one >/dev/null; waitfor 8 stalled
shows 'ended the turn with an error (server_error): API Error: Repeated 529 Overloaded errors'; ok status-says $? "$(A status)"
sleep 3; once_only not-sent-again say-one
A ctl retry >/dev/null; waitfor 15 hist_has 'stub answer (screen) to: say-one'; ok retry $? "$(A status; prompts)"
done_case

# --- the words taken in late, the turn failing at once: the stopped round shows the new reason
mk late; line 2; fails "$LIMIT"; E open >/dev/null; menu
A say say-one >/dev/null; waitfor 15 stalled; key 1
waitfor 10 shows 'at a usage limit'; ok status-says $? "$(A status; cat "$LG")"
sleep 3; E close >/dev/null; sleep 3
once_only not-sent-again say-one
done_case

# --- a person's turn fails while ours waits behind it: ours is answered
opened person "$BUSY"
screen_type "SLEEP 3 own my-own"; waitfor 10 has '^PROMPT screen .*my-own'
got=$(A ask -t 30 say-one); grep -q 'stub answer (screen) to: say-one' <<<"$got"; ok answered $? "$got $(cat "$LG")"
has '^STOPFAILURE'; ok person-failed $? "$(cat "$LG")"
done_case

# --- the llm time limit while the words are in the inbox: ask says that the round goes on by itself, and it does
mk limit-hit; line 60; A llm timeout 3 >/dev/null; E open >/dev/null; menu
ask_bg a say-one; waitfor 20 ended a
o a | grep -q 'The round goes on by itself once the CLI in the screen has taken the words in' && ! o a | grep -q 'goes to the model again'; ok ask-says $? "$(o a)"
shows 'the round goes on by itself once'; ok status-says $? "$(A status)"
key 1; waitfor 15 hist_has 'stub answer (screen) to: say-one'; ok goes-on $? "$(A status; prompts)"
once_only once say-one
done_case
finish
