#!/usr/bin/env bash
# yield-faults.sh: harness eca-yield-faults: a stop during the open, a screen gone and reopened at once, a hold with nothing left, one with no quiet release, ctl retry without eca-a2a.
# yield-lib.sh is shared. Roots <work>/r and <work>/r3 (quiet time 3 s).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-yield-faults "$1" "$2"
. "$HERE/yield-lib.sh"
mkdir -p "$W/linger"
ppid_of() { awk '{sub(/^.*\) /, ""); print $2}' "/proc/$1/stat" 2>/dev/null; }
agent_pid() {      # up from the CLI (eca-run, keeper, eca-llm) to the agent
  local p; p=$(pid_of off)
  while [ -n "$p" ] && [ "$p" -gt 1 ]; do tr '\0' ' ' 2>/dev/null < "/proc/$p/cmdline" | grep -q '/agent-src ' && { echo "$p"; return; }; p=$(ppid_of "$p"); done
}
open_bg() { ( timeout 40 aos req "$P" eca open --yield </dev/null > "$W/o/$CUR-open" 2>&1; echo $? > "$W/o/$CUR-open.rc" ) & HELPERS+=($!); }
no_screen_after() { sleep "$1"; ! screen_up; }
start_again() { aos req "$R" kernel start "$CUR" </dev/null >/dev/null 2>&1 && A status >/dev/null; }
boot "$W/r"

mk f1      # the agent stopped while the screen is being opened: none stays behind it, the round is kept
running
touch "$W/slow-screen"
open_bg
waitfor 10 has '^TERM '; sleep 0.3
aos req "$R" kernel kill f1 </dev/null >/dev/null 2>&1
no_screen_after 6; ok no-screen-left $? "$(o open) $(cat "$LG")"
rm -f "$W/slow-screen"
waitfor 10 start_again; ok restarted $? "$(aos req "$R" kernel ls 2>&1)"
waitfor 20 has 'PROMPT off .*a person opened your screen'; ok kept-and-runs $? "$(A status; cat "$LG"; tail -8 "$P/log")"
done_case

mk f2      # the agent stopped while what was below the CLI is waited for
running CHILD
open_bg
waitfor 10 has '^TERM '; sleep 1.5
CH=$(awk '$1=="BGPID"{print $2}' "$LG")
aos req "$R" kernel kill f2 </dev/null >/dev/null 2>&1
no_screen_after 7; ok no-screen-left $? "$(o open) $(cat "$LG")"
waitfor 3 gone "$CH"; ok child-ended $? "child $CH"
done_case

mk f3      # the tmux server dies, its CLI lives on a while, the person opens again at once
echo 3 > "$W/linger/f3"
held
waitfor 10 has '^START screen'; OLD=$(pid_of screen); sleep 0.5
S kill-server; sleep 1.2
kill -0 "$OLD" 2>/dev/null; ok old-cli-still-there $? "$(cat "$LG")"
rm -f "$W/linger/f3"
open_y
[ $RC = 0 ]; ok reopened $? "rc=$RC $OUT"
gone "$OLD"; ok old-gone-before-new $? "$OLD $(cat "$LG")"
sleep 1; screen_exit
done_case

mk f4      # ctl cancel drops all the hold had: it ends, and a status event says idle
printf '#!/bin/sh\ncat >> "%s/status.f4"\necho >> "%s/status.f4"\n' "$W" "$W" > "$W/hook.sh"; chmod +x "$W/hook.sh"
A hook status add --name h1 "$W/hook.sh" >/dev/null
held
sleep 2; : > "$W/status.f4"
got=$(A ctl cancel); ok cancel-rc0 $? "$got"
waitfor 5 no_yline; ok hold-ends $? "$(A status)"
screen_up; ok screen-stays $? ""
waitfor 5 grep -q '"to": "idle"' "$W/status.f4"; ok status-event $? "$(cat "$W/status.f4")"
screen_exit
done_case

mk f5      # without eca-a2a nothing goes into an open screen: ctl retry says so
E ext rm eca-a2a >/dev/null
held
say --queue "say-q1"
got=$(A ctl retry); rc=$?
[ $rc = 1 ] && printf '%s' "$got" | grep -q 'nothing to retry now: a person has the screen'; ok retry-refused $? "rc=$rc $got"
one() { A status | grep -q '^yielded: .*), 1 message waits; they run after the screen is left$'; }      # within the watcher's second
waitfor 3 one; ok one-message-waits $? "$(A status)"
screen_exit
waitfor 20 has 'PROMPT off .*say-q1'; ok runs-after-exit $? "$(prompts; A status)"
done_case
mk f7      # the hook of a copy moved to the background (below "claude daemon run") changes nothing; a person's own switch does
held
waitfor 10 has '^START screen'; sleep 0.5
mkdir -p "$W/fake"
printf '"$HOOK" "$X" < "$JSON"\ntr "\\0" " " < /proc/$$/cmdline > "$SEEN"\n' > "$W/fake/daemon"
printf '{"hook_event_name":"SessionStart","source":"fork","session_id":"moved-id"}' > "$W/fake/start.json"
session() { cat "$P/eca/session.json"; ls "$P/eca/busy" 2>/dev/null; }
: > "$W/fake/busy.mark"; cp "$W/fake/busy.mark" "$P/eca/busy"; before=$(session)
export HOOK="$H/lib/agent/eca/eca-a2a/eca-a2a-hook" X="$P" JSON="$W/fake/start.json" SEEN="$W/fake/argv"
( cd "$W/fake" && exec -a claude bash daemon run )
grep -q '^claude daemon run' "$SEEN"; ok fake-argv $? "$(cat "$SEEN")"
[ "$(session)" = "$before" ]; ok moved-copy-changes-nothing $? "$before / $(session)"
"$HOOK" "$X" < "$JSON"
grep -q moved-id "$P/eca/session.json"; ok own-switch-changes $? "$(session)"
[ ! -e "$P/eca/busy" ]; ok own-switch-takes-mark $? ""
screen_exit
done_case
aos-shutdown "$R" >/dev/null 2>&1

# ---- a copy of the home with a quiet time of 3 s ----
Q=$W/h3; cp -a "$H" "$Q"
sed -i 's/^YIELD_QUIET_S = 600\b/YIELD_QUIET_S = 3/' "$Q/lib/agent/eca/agentyield.py"
H0=$H; H=$Q; export AOS_HOME=$Q PATH="$W/stub:$Q/bin:${PATH//$H0\/bin:/}"
boot "$W/r3"

mk f6      # a yielded round the screen cannot take: held with no quiet release, also after a kill -9 of the agent
running
AG=$(agent_pid)
open_y; [ $RC = 0 ] && yline; ok held $? "rc=$RC $OUT"
printf '%s' "$OUT" | grep -qE '^gave way: 1 round cut after [0-9]+ s; it runs after /exit'; ok none-waiting-reply $? "$OUT"
A status | grep -qE '^yielded: m1 .*cut after [0-9]+ s\); it runs after'; ok none-waiting-status $? "$(A status)"
S show-options -g status-left | grep -q '1 cut; runs after'; ok none-waiting-note $? "$(S show-options -g status-left)"
waitfor 10 test -s "$P/eca/a2a/events.jsonl"; rm -f "$P/eca/a2a/events.jsonl"      # the screen has told no inbox; the quiet time lets the round in
refused() { grep -q 'held again' "$P/log"; }
waitfor 25 refused; ok held-again $? "$(A status; tail -5 "$P/log")"
waitfor 5 idle; n=$(grep -c 'held again' "$P/log"); sleep 8
[ "$(grep -c 'held again' "$P/log")" = "$n" ] && yline; ok quiet-does-not-release $? "$(A status; tail -5 "$P/log")"
! A status | grep '^yielded:' | grep -q quiet; ok status-no-quiet $? "$(A status)"
saved_groups | grep -q '^yielded ' && grep -q '"escaped": *true' "$P/agent/save.json"; ok saved-escaped $? "$(saved_groups)"
tr '\0' ' ' < "/proc/$AG/cmdline" 2>/dev/null | grep -q agent && kill -9 "$AG"; waitfor 10 gone "$AG"; ok agent-killed $? "$AG"
waitfor 20 start_again; ok restarted $? "$(aos req "$R" kernel ls 2>&1)"
waitfor 10 yline; sleep 7
yline && ! A status | grep '^yielded:' | grep -q quiet; ok still-no-quiet $? "$(A status; tail -5 "$P/log")"
screen_exit
waitfor 20 eval '[ "$(count "^PROMPT off .*say-first")" = 2 ]'; ok runs-after-exit $? "$(prompts; A status)"
done_case
finish
