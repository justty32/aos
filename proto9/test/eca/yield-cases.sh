#!/usr/bin/env bash
# yield-cases.sh: harness eca-yield-more: the quiet time, a person's Escape, a staying CLI, pause and idle, restart and kill -9 in the hold, ctl cancel.
# yield-lib.sh is shared; yield-part-kernel.sh (eca kernel, codex) is sourced. Roots <work>/r3 (quiet time 3 s) and <work>/r.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-yield-more "$1" "$2"
. "$HERE/yield-lib.sh"
ppid_of() { awk '{sub(/^.*\) /, ""); print $2}' "/proc/$1/stat" 2>/dev/null; }
agent_pid() {      # up from the CLI (eca-run, keeper, eca-llm) to the agent
  local p; p=$(pid_of off)
  while [ -n "$p" ] && [ "$p" -gt 1 ]; do tr '\0' ' ' 2>/dev/null < "/proc/$p/cmdline" | grep -q '/agent-src ' && { echo "$p"; return; }; p=$(ppid_of "$p"); done
}
T() { tmux -L $TM -f /dev/null "$@"; }      # the person's terminal
pane() { T capture-pane -p -J -S - -t t 2>&1; }
person_open() {      # "aos call P eca open -a" typed on a terminal (eca-attach, the relay)
  T kill-server 2>/dev/null; sleep 0.2
  T new-session -d -s t -x 200 -y 40 'bash --norc --noprofile'
  T send-keys -t t -l "aos call $P eca open -a"; T send-keys -t t Enter
}
attached() { [ -n "$(S list-clients 2>/dev/null)" ]; }
in_screen() { has "^PROMPT screen .*$1"; }

# ---- 4 and 5: a copy of the home with a quiet time of 3 s ----
Q=$W/h3; cp -a "$H" "$Q"
sed -i 's/^YIELD_QUIET_S = 600\b/YIELD_QUIET_S = 3/' "$Q/lib/agent/eca/agentyield.py"
CUR=c4
grep -q '^YIELD_QUIET_S = 3' "$Q/lib/agent/eca/agentyield.py"; ok quiet-line-changed $? "$(grep -n YIELD_QUIET_S "$Q/lib/agent/eca/agentyield.py")"
H0=$H P0=$PATH
H=$Q; export AOS_HOME=$Q PATH="$W/stub:$Q/bin:${PATH//$H0\/bin:/}"
boot "$W/r3"

mk c4a      # nobody at the screen: the same as /exit, by itself
held
A status | grep -q '10 min quiet\|quiet'; ok status-says-quiet $? "$(A status)"
waitfor 15 in_screen say-first; ok quiet-releases $? "$(cat "$LG"; A status)"
answered first; ok asker-answered $? "rc=$(rc_of first) $(o first) $(A status)"
screen_up; ok screen-stays $? "$(cat "$LG")"
done_case

mk c4b      # a person typing keeps it held
running
person_open
waitfor 20 attached; ok person-attached $? "$(pane)"
waitfor 5 yline; ok held $? "$(A status; pane)"
for i in $(seq 8); do sleep 1; T send-keys -t t -l x; done
! in_screen say-first; ok typing-holds $? "$(prompts)"
waitfor 15 in_screen say-first; ok released-after-typing $? "$(cat "$LG"; A status)"
answered first; ok asker-answered $? "rc=$(rc_of first) $(o first)"
T send-keys -t t 'C-]'; sleep 0.3; T send-keys -t t d; sleep 1
pane | grep -q 'gave way:'; ok open-a-says-gave-way $? "$(pane)"
T kill-server 2>/dev/null
done_case

mk c4c      # a person's turn keeps it held
held
screen_type "person SLEEP 9 p1"
waitfor 10 has '^PROMPT screen .*person SLEEP 9'; ok person-turn $? "$(cat "$LG")"      # not "a person opened your screen", the reminder of the yielded round
sleep 6
! in_screen say-first; ok running-turn-holds $? "$(prompts)"
waitfor 20 in_screen say-first; ok released-after-turn $? "$(cat "$LG"; A status)"
answered first; ok asker-answered $? "rc=$(rc_of first) $(o first)"
done_case

mk c5      # Escape by the person on the put-in yielded round
held
echo 60 > "$W/slow/c5"
got=$(A ctl retry); ok retry-rc0 $? "$got"
waitfor 15 in_screen say-first; ok put-in $? "$(cat "$LG"; A status)"
sleep 1; S send-keys -t "$SN" Escape
waitfor 5 has '^ESC '; ok escaped $? "$(cat "$LG")"
waitfor 10 yline && waitfor 5 idle; ok held-again $? "$(A status)"
sleep 7
[ "$(count '^PROMPT screen .*say-first')" = 1 ]; ok quiet-does-not-release $? "$(prompts; A status)"
! ended first && ! grep -q cancelled "$P/log" && ! A status | grep -q cancelled; ok not-dropped $? "rc=$(rc_of first) $(o first) $(grep cancelled "$P/log")"
! A status | grep '^yielded:' | grep -q quiet; ok status-no-quiet $? "$(A status)"
rm -f "$W/slow/c5"
screen_exit
answered first; ok answered-after-exit $? "rc=$(rc_of first) $(o first) $(A status)"
[ "$(count '^PROMPT off .*say-first')" = 2 ]; ok ran-off-screen $? "$(prompts)"
done_case
aos-shutdown "$R" >/dev/null 2>&1

# ---- the installed home ----
H=$H0; export AOS_HOME=$H0 PATH=$P0
boot "$W/r"

mk c11      # a CLI that only stays for background work: ended, named; nothing waits: no hold
got=$(A ask -t 30 "say-bg BG b1"); printf '%s' "$got" | grep -q 'stub answer'; ok bg-answered $? "$got"
stays() { A status | grep -q '^background:'; }
waitfor 10 stays; ok bg-stays $? "$(A status)"
OFF=$(pid_of off) BG=$(awk '$1=="BGPID"{print $2}' "$LG")
open_y
[ $RC = 0 ]; ok open-rc0 $? "rc=$RC $OUT"
printf '%s' "$OUT" | grep -q 'job-b1'; ok job-named $? "$OUT"
waitfor 5 gone "$OFF" && waitfor 5 gone "$BG"; ok bg-ended $? "cli $OFF job $BG $(cat "$LG")"
screen_up && no_yline; ok screen-no-hold $? "$(A status)"
screen_exit
done_case

mk c12      # open while paused, a message in the inbox
A ctl pause >/dev/null
ask_bg first -k "say-p"
sleep 0.5
open_y
[ $RC = 0 ] && yline; ok open-held $? "rc=$RC $OUT $(A status)"
A status | grep -q '^yielded: no round since '; ok status-no-round $? "$(A status)"
A ctl resume >/dev/null; sleep 4
! has '^PROMPT ' && ! ended first; ok resume-still-held $? "$(prompts)"
screen_exit
answered first; ok answered-after-exit $? "rc=$(rc_of first) $(o first) $(A status)"
done_case

mk c12i      # open of an idle agent: no hold, a later message goes in
open_y
[ $RC = 0 ] && no_yline; ok idle-no-hold $? "rc=$RC $OUT $(A status)"
waitfor 15 has '^START screen'; sleep 1
got=$(A ask -t 30 "say-idle"); printf '%s' "$got" | grep -q 'stub answer (screen)'; ok later-goes-in $? "$got $(cat "$LG")"
done_case

mk c13a      # kernel kill in the hold, then start: it runs at once
held
aos req "$R" kernel kill c13a </dev/null >/dev/null 2>&1
waitfor 15 screen_gone; ok screen-closed-with-agent $? "$(cat "$LG")"
got=$(aos req "$R" kernel start c13a </dev/null 2>&1); ok restarted $? "$got"
waitfor 20 has 'PROMPT off .*a person opened your screen'; ok runs-at-once $? "$(cat "$LG"; A status; cat "$P/log" | tail -5)"
got=$(timeout 30 aos req "$P" agent listen m1 </dev/null 2>&1); printf '%s' "$got" | grep -q 'stub answer'; ok answered $? "$got $(A status)"
done_case

mk c13b      # kill -9 of the agent in the hold, the screen still up
running
AG=$(agent_pid); tr '\0' ' ' < "/proc/$AG/cmdline" 2>/dev/null | grep -q agent; ok agent-pid $? "$AG $(tr '\0' ' ' < /proc/$AG/cmdline)"
open_y; [ $RC = 0 ] && yline; ok held $? "rc=$RC $OUT"
kill -9 "$AG"; waitfor 10 gone "$AG"; sleep 1
screen_up; ok screen-up-after-kill $? "$(cat "$LG")"
start_again() { aos req "$R" kernel start c13b </dev/null >/dev/null 2>&1 && A status >/dev/null; }
waitfor 20 start_again; ok restarted $? "$(aos req "$R" kernel ls 2>&1)"
waitfor 10 yline; ok still-held $? "$(A status; tail -5 "$P/log")"
sleep 4; [ "$(count '^PROMPT off .*say-first')" = 1 ]; ok nothing-runs-in-hold $? "$(prompts)"
screen_exit
got=$(timeout 30 aos req "$P" agent listen m1 </dev/null 2>&1); printf '%s' "$got" | grep -q 'stub answer'; ok answered $? "$got $(A status)"
sleep 2; [ "$(count '^PROMPT off .*say-first')" = 2 ]; ok ran-once-more $? "$(prompts)"
done_case

mk c13c      # kill -9 in the middle of the cut
running NOTERM
AG=$(agent_pid)
( timeout 40 aos req "$P" eca open --yield </dev/null > "$W/o/c13c-open" 2>&1 ) & HELPERS+=($!)
waitfor 15 has '^TERM .* ignored'; ok cut-underway $? "$(cat "$LG")"
tr '\0' ' ' < "/proc/$AG/cmdline" 2>/dev/null | grep -q agent && kill -9 "$AG"; waitfor 10 gone "$AG"; ok agent-killed $? "$AG"
start_again() { aos req "$R" kernel start c13c </dev/null >/dev/null 2>&1 && A status >/dev/null; }
waitfor 20 start_again; ok restarted $? "$(aos req "$R" kernel ls 2>&1)"
got=$(timeout 40 aos req "$P" agent listen m1 </dev/null 2>&1)
printf '%s' "$got" | grep -q 'stub answer'; ok not-lost $? "$got $(A status; cat "$LG"; tail -8 "$P/log")"
[ "$(count '^PROMPT off .*say-first')" = 2 ]; ok ran-once-more $? "$(prompts)"
done_case

mk c14      # ctl cancel in the hold: the yielded round dropped, the queue still held
held
ask_bg q --queue -k "say-q"
sleep 0.5
got=$(A ctl cancel); ok cancel-rc0 $? "$got"
waitfor 10 ended first; o first | grep -q cancelled; ok asker-cancelled $? "rc=$(rc_of first) $(o first)"
sleep 5; ! ended q && ! has '^PROMPT .*say-q' && yline; ok queue-held $? "$(prompts; A status)"
screen_exit
answered q; ok queue-answered $? "rc=$(rc_of q) $(o q)"
[ "$(count '^PROMPT .*say-first')" = 1 ]; ok dropped-not-rerun $? "$(prompts)"
done_case

. "$HERE/yield-part-kernel.sh"
finish
