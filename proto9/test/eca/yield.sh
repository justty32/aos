#!/usr/bin/env bash
# yield.sh: harness eca-yield: "eca open --yield" during a call: the round is cut and kept, the hold, /exit and retry, refusals, the slow and stubborn stop.
# Shared part: yield-lib.sh; fake CLI: yield-stub.py (never a real one, no model). Boots <work>/r, one agent a case.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-yield "$1" "$2"
. "$HERE/yield-lib.sh"
boot "$W/r"

# ---- 1. open --yield during a call ----
mk c1
running
ask_bg plain "say-plain"
ask_bg keep -k "say-kk"
waitfor 10 has 'PROMPT off .*say-plain'; waitfor 10 has 'PROMPT off .*say-kk'; ok joined $? "$(prompts)"
OFF=$(pid_of off)
open_y
[ $RC = 0 ]; ok open-rc0 $? "rc=$RC $OUT"
[ $MS -lt 5000 ]; ok open-fast $? "$MS ms"
printf '%s\n' "$OUT" | head -1 | grep -qE '^gave way: 1 round cut after [0-9]+ s(, [0-9]+ messages? waits?)?; (it runs|they run) after /exit'; ok reply-gave-way $? "$OUT"
printf '%s\n' "$OUT" | grep -q '^attach: ' && [ "$(printf '%s\n' "$OUT" | tail -1)" = "$SN" ]; ok reply-attach-name $? "$OUT"
waitfor 3 gone "$OFF"; ok cli-stopped $? "$(cat "$LG")"
has "^TERM $OFF ended"; ok cli-got-term $? "$(cat "$LG")"
screen_up; ok screen-open $? "$(cat "$LG")"
waitfor 5 ended plain; [ "$(rc_of plain)" = 3 ]; ok plain-ask-3 $? "rc=$(rc_of plain) $(o plain)"
o plain | tail -1 | grep -qE '^m[0-9]+$'; ok plain-ask-id-last $? "$(o plain)"
o plain | grep -qi 'a person'; ok plain-ask-says-why $? "$(o plain)"
! ended first && ! ended keep; ok ask-k-waits $? "first=$(rc_of first) $(o first) keep=$(rc_of keep) $(o keep)"
g=$(saved_groups)
printf '%s\n' "$g" | grep -qE '^yielded .* yielded=\{.*"ran"'; ok saved-yielded $? "$g"
idle; ok status-idle $? "$(A status)"
A status | grep -qE '^yielded: m1.* since .*cut after [0-9]+ s.*10 min quiet'; ok status-yielded-line $? "$(A status)"
ask_bg q1 --queue -k "say-q1"
sleep 0.3
ask_bg q2 --queue -k "say-q2"
sleep 0.3
say "say-later"
n=$(count '^PROMPT '); sleep 5
[ "$(count '^PROMPT ')" = "$n" ]; ok hold-nothing-enters $? "$(prompts)"
! { cat "$P/agent/save.json" "$W"/o/$CUR-*; A status; cat "$P/log"; } | grep -q cancelled; ok no-cancelled $? "$(grep -h cancelled "$W"/o/$CUR-* "$P/log")"
# ---- 2. /exit: the yielded round first and alone, then the queue ----
CUR=c2
screen_exit
P1=$P; CUR=c1
answered first; a=$?; answered keep; b=$?; answered q1; c=$?; answered q2; d=$?; CUR=c2
[ $a$b = 00 ]; ok yielded-askers-answered $? "first=$a keep=$b $(cat "$W"/o/c1-first "$W"/o/c1-keep)"
[ $c$d = 00 ]; ok queued-askers-answered $? "q1=$c q2=$d $(cat "$W"/o/c1-q[12])"
waitfor 20 idle
after=$(prompts | sed -n "$((n+1)),\$p")
r1=$(printf '%s\n' "$after" | head -1)
printf '%s' "$r1" | grep -q '^PROMPT off .*a person opened your screen'; ok rerun-first-with-reminder $? "$after"
printf '%s' "$r1" | grep -q say-first && printf '%s' "$r1" | grep -q say-plain && printf '%s' "$r1" | grep -q say-kk; ok rerun-own-sentences $? "$r1"
! printf '%s' "$r1" | grep -qE 'say-(q1|q2|later)'; ok rerun-alone $? "$r1"
order=$(printf '%s\n' "$after" | grep -oE 'say-(first|q1|q2)' | tr '\n' ' ')
[ "$order" = "say-first say-q1 say-q2 " ]; ok queue-order $? "$order | $after"
printf '%s\n' "$after" | grep -q say-later; ok later-said-enters $? "$after"
h=$(A history ls -a)
! printf '%s' "$h" | grep -q 'a person opened your screen'; ok history-no-reminder $? "$h"
no_yline; ok hold-over $? "$(A status)"
CUR=c1; done_case

# ---- 3. ctl retry in the hold: into the open screen, after the running turn ----
mk c3
held
ask_bg q --queue -k "say-q"
sleep 0.3
screen_type "person SLEEP 6 p1"
waitfor 10 has '^PROMPT screen .*person SLEEP 6'; ok person-turn $? "$(cat "$LG")"
got=$(A ctl retry); ok retry-rc0 $? "$got"
sleep 3
! has '^PROMPT screen .*say-first'; ok retry-waits-for-turn $? "$(prompts)"
waitfor 15 has '^PROMPT screen .*say-first'; ok retry-goes-into-screen $? "$(cat "$LG"; A status)"
has '^PROMPT screen .*a person opened your screen'; ok retry-has-reminder $? "$(prompts)"
answered first; ok retry-asker-answered $? "rc=$(rc_of first) $(o first) $(A status)"
answered q; ok retry-queue-answered $? "rc=$(rc_of q) $(o q) $(A status)"
order=$(prompts | grep '^PROMPT screen' | grep -oE 'say-(first|q)\b' | tr '\n' ' ')
[ "$order" = "say-first say-q " ]; ok retry-order $? "$(prompts)"
screen_up; ok screen-still-open $? "$(cat "$LG")"
done_case

# ---- 6. the screen cannot open after the cut: the round runs again at once ----
mk c6
running
: > "$W/no-screen"
open_y
rm -f "$W/no-screen"
[ $RC = 1 ]; ok open-rc1 $? "rc=$RC $OUT"
answered first 15; ok answered-at-once $? "rc=$(rc_of first) $(o first) $(A status)"
[ "$(count '^PROMPT off .*say-first')" = 2 ]; ok ran-twice $? "$(prompts)"
no_yline && ! screen_up; ok no-hold-no-screen $? "$(A status)"
done_case

# ---- 7. the answer comes during the stop: counted, not run again ----
mk c7
running ANSWERTERM
open_y
[ $RC = 0 ]; ok open-rc0 $? "rc=$RC $OUT"
has '^TERM [0-9]+ answered'; ok answered-on-term $? "$(cat "$LG")"
answered first 10; ok asker-answered $? "rc=$(rc_of first) $(o first) $(A status)"
no_yline; ok no-hold $? "$(A status)"
screen_exit; sleep 3
[ "$(count '^PROMPT off .*say-first')" = 1 ]; ok not-run-again $? "$(prompts)"
done_case

# ---- 8. SIGTERM ignored: stopped after about 3 s all the same ----
mk c8
running NOTERM
OFF=$(pid_of off)
open_y
[ $RC = 0 ]; ok open-rc0 $? "rc=$RC $OUT"
[ $MS -ge 2500 ] && [ $MS -lt 12000 ]; ok about-3s $? "$MS ms"
has "^TERM $OFF ignored" && gone "$OFF"; ok killed $? "$(cat "$LG")"
yline && screen_up; ok held $? "$(A status)"
screen_exit
answered first; ok answered-after $? "rc=$(rc_of first) $(o first) $(A status)"
done_case

# ---- 9. two opens --yield at once ----
mk c9
running
for i in 1 2; do ( timeout 40 aos req "$P" eca open --yield </dev/null > "$W/o/c9-open$i" 2>&1; echo $? > "$W/o/c9-open$i.rc" ) & HELPERS+=($!); done
waitfor 40 ended open1; waitfor 40 ended open2
[ "$(rc_of open1)$(rc_of open2)" = 00 ]; ok both-0 $? "$(o open1) / $(o open2)"
[ "$(o open1 | tail -1)" = "$SN" ] && [ "$(o open2 | tail -1)" = "$SN" ]; ok same-name $? "$(o open1) / $(o open2)"
waitfor 10 has '^START screen'; sleep 1
[ "$(count '^START screen')" = 1 ]; ok one-screen-cli $? "$(cat "$LG")"
screen_exit
answered first; ok answered-after $? "rc=$(rc_of first) $(o first) $(A status)"
done_case

# ---- 10. bare open, --wait and --yield --wait never cut ----
mk c10
ask_bg first -k "say-first SLEEP 12 t1"
waitfor 20 has '^PROMPT off .*say-first'
OFF=$(pid_of off)
got=$(E open); rc=$?
[ $rc = 1 ] && printf '%s' "$got" | grep -qE '^error: eca open: a round is running without the screen \(since .*Nothing opened'; ok bare-refused $? "rc=$rc $got"
got=$(E open --wait 1); rc=$?
[ $rc = 1 ] && printf '%s' "$got" | grep -q '^error: eca open --wait: waited 1 s'; ok wait-1-refused $? "rc=$rc $got"
got=$(E open --yield --wait 1); rc=$?
[ $rc = 2 ]; ok yield-wait-2 $? "rc=$rc $got"
! has '^TERM ' && ! gone "$OFF" && ! screen_up; ok call-untouched $? "$(cat "$LG")"
answered first; ok answered $? "rc=$(rc_of first) $(o first)"
[ "$(pid_of off)" = "$OFF" ]; ok same-cli $? "$(cat "$LG")"
done_case
finish
