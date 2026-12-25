#!/usr/bin/env bash
# p-eca-close-said.sh: eca close with a stopped round waiting on the screen: X/log says it was eca close, and the round runs again only once the CLI has ended (fake CLI).
# Boots <work>/r. The fake CLI is eca/yield-stub.py with eca/yieldscreen.py; it takes 3 s to end when its screen goes, as the real one takes seconds.
HERE=$(dirname "$(realpath "$0")")/../eca
. "$HERE/../decl/lib.sh"
init eca-close-said "$1" "$2"
. "$HERE/yield-lib.sh"
boot "$W/r"
mkdir -p "$W/linger"

stalled() { [[ $(A status) == *waiting:* ]]; }
held_up() {      # held_up NAME: screen open, its menu up, say-one's round given up on
  mk "$1"; echo 3 > "$W/linger/$1"
  A llm set "$H/bin/aos-eca-llm" claude --a2a-wait 2 --dangerously-skip-permissions >/dev/null
  E open >/dev/null; screen_type /model; waitfor 10 has '^MENU-OPEN' || ok menu 1 "$(cat "$LG")"
  A say say-one >/dev/null; waitfor 15 stalled; ok stalls $? "$(A status)"
}
logged() { grep -qF -- "$1" "$P/log"; }
answers() { waitfor 20 has '^PROMPT off .*say-one' && [ "$(count '^PROMPT off .*say-one')" = 1 ]; ok runs-again-once $? "$(prompts)"; }

held_up close
E close >/dev/null; ok closes $?
answers
logged 'eca: screen closed by eca close: the round it stopped runs again'; ok says-eca-close $? "$(tail -5 "$P/log")"
! logged 'not by eca close'; ok not-the-other $? "$(tail -5 "$P/log")"
! logged 'the CLI of the screen that is gone'; ok round-after-the-cli $? "$(tail -5 "$P/log")"
done_case

# --- gone some other way: said as that, as before
held_up killed
S kill-server
answers
logged 'eca: screen gone (not by eca close): the round it stopped runs again'; ok says-gone $? "$(tail -5 "$P/log")"
done_case
finish
