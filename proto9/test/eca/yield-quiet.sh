#!/usr/bin/env bash
# yield-quiet.sh: harness eca-yield-quiet: X/eca/conf.json "quiet_s" on the installed home as it is: a number, null, a change during a hold, wrong files.
# Shared part: yield-lib.sh; fake CLI: yield-stub.py (never a real one, no model). Boots <work>/r, one agent a case.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-yield-quiet "$1" "$2"
. "$HERE/yield-lib.sh"
boot "$W/r"
in_screen() { has "^PROMPT screen .*$1"; }
conf() { mkdir -p "$P/eca"; printf '%s\n' "$1" > "$P/eca/conf.json.new"; mv "$P/eca/conf.json.new" "$P/eca/conf.json"; }
yl() { A status | grep '^yielded:'; }
says() { yl | grep -qF -- "$1"; }
note() { S show-options -g status-left 2>&1; }
warned() { grep -c 'eca: warning: .*conf\.json' "$P/log"; }

mk q1      # a number: the words say it, and the hold ends after that much quiet
conf '{"quiet_s": 4}'
held
printf '%s' "$OUT" | head -1 | grep -qF 'after /exit or 4 s quiet'; ok reply-says $? "$OUT"
says 'after the screen is left or 4 s quiet'; ok status-says $? "$(A status)"
waitfor 20 in_screen say-first; ok releases $? "$(cat "$LG"; A status)"
grep -q 'the screen was quiet for 4 s' "$P/log"; ok log-says $? "$(tail -5 "$P/log")"
answered first; ok answered $? "rc=$(rc_of first) $(o first)"
done_case

mk q2      # null: never, and no words about it; a change counts in the hold that runs
conf '{"quiet_s": null}'
held
printf '%s' "$OUT" | head -1 | grep -qE 'after /exit$'; ok reply-no-quiet $? "$OUT"
says 'after the screen is left' && ! says quiet; ok status-no-quiet $? "$(A status)"
sleep 3; note | grep -q 'after /exit' && ! note | grep -q quiet; ok screen-line-no-quiet $? "$(note)"
! in_screen say-first; ok still-held $? "$(prompts)"
conf '{"quiet_s": 1800}'
waitfor 5 says 'or 30 min quiet'; ok status-follows $? "$(A status)"
waitfor 5 eval 'note | grep -qF "or 30 min quiet"'; ok screen-line-follows $? "$(note)"
conf '{"quiet_s": 90}'
waitfor 5 says 'or 90 s quiet'; ok seconds-words $? "$(A status)"
conf '{"quiet_s": 2}'
waitfor 15 in_screen say-first; ok change-releases $? "$(cat "$LG"; A status)"
answered first; ok answered $? "rc=$(rc_of first) $(o first)"
done_case

mk q3      # wrong files: the default, one line in the log for each new wrong content
conf '{"quiet_s": true}'
held
says 'or 10 min quiet'; ok bool-is-default $? "$(A status)"
sleep 3; [ "$(warned)" = 1 ]; ok one-line $? "$(grep conf.json "$P/log")"
conf '{"quiet_s": -1}'
waitfor 5 eval '[ "$(warned)" = 2 ]'; ok new-content-new-line $? "$(grep conf.json "$P/log")"
conf '[1]'
waitfor 5 eval '[ "$(warned)" = 3 ]'; ok not-an-object $? "$(grep conf.json "$P/log")"
rm "$P/eca/conf.json"; mkfifo "$P/eca/conf.json"
waitfor 5 eval '[ "$(warned)" = 4 ]' && says 'or 10 min quiet'; ok fifo-holds-nobody $? "$(grep conf.json "$P/log"; A status)"
rm "$P/eca/conf.json"; conf '{"other": 1}'
sleep 3; says 'or 10 min quiet' && [ "$(warned)" = 4 ] && ! in_screen say-first; ok no-key-is-default $? "$(A status; grep conf.json "$P/log")"
screen_exit
answered first; ok answered $? "rc=$(rc_of first) $(o first)"
done_case
finish
