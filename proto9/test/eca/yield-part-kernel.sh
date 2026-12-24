#!/usr/bin/env bash
# yield-part-kernel.sh: part of harness eca-yield-more (sourced by yield-cases.sh, root $R booted): with an eca kernel, and with codex as the llm.

got=$(aos req "$R" kernel exec --name eca-kernel --log k.log "$H/src/eca-kernel" </dev/null 2>&1)
K=$R/kernel/procs/eca-kernel
queue() { aos req "$K" eca-kernel queue </dev/null 2>&1; }
CUR=k; waitfor 15 queue || ok kernel-start 1 "$got"
limits() { printf '%s\n' "$1" > "$K/eca-kernel/limits.json"; }
with_kernel() { got=$(A llm set "$H/lib/agent/eca/eca-llm" claude --eca-kernel "$K") || ok llm-set 1 "$got"; }
holder() {   # holder TAG [aos-eca-run flags]: another caller of K; <work>/o/<case>-TAG is written when it is given a slot
  local f=$W/o/$CUR-$1; shift
  aos-eca-run --eca-kernel "$K" "$@" claude -- sh -c "echo given > '$f'; exec sleep 120" </dev/null > "$f.err" 2>&1 &
  HOLD=$!; HELPERS+=($HOLD)
}

# ---- 15a: a limit of one running, another caller in line: the screen gets the slot, the other goes on waiting ----
limits '[{"cost": "running", "who": "all", "per": "now", "max": 1, "then": "wait"}]'
mk c15
with_kernel
running
holder waiter; W1=$HOLD
waiting() { queue | head -1 | grep -q 'waiting 1'; }
waitfor 15 waiting; ok other-in-line $? "$(queue; cat "$W/o/c15-waiter.err")"
open_y
[ $RC = 0 ]; ok open-rc0 $? "rc=$RC $OUT"
sleep 2
screen_up && [ ! -e "$W/o/c15-waiter" ] && waiting; ok other-still-waits $? "$(queue)"
queue | grep -q screen; ok slot-is-screen $? "$(queue)"
kill "$W1" 2>/dev/null
screen_exit
answered first; ok answered-after $? "rc=$(rc_of first) $(o first) $(A status; queue)"
done_case

# ---- 15b: the screen limit is full: refused, holders named, the round untouched ----
limits '[{"cost": "running", "how": "screen", "who": "all", "per": "now", "max": 1, "then": "wait"}]'
mk c15b
with_kernel
holder screenholder --how screen; W1=$HOLD
waitfor 15 test -e "$W/o/c15b-screenholder"; ok holder-given $? "$(queue; cat "$W/o/c15b-screenholder.err")"
ask_bg first -k "say-first SLEEP 10 t1"
waitfor 20 has '^PROMPT off .*say-first'
OFF=$(pid_of off)
open_y
[ $RC = 1 ]; ok open-rc1 $? "rc=$RC $OUT"
printf '%s' "$OUT" | grep -q 'held by .*screen'; ok holders-named $? "$OUT"
! has '^TERM ' && ! gone "$OFF" && ! screen_up && no_yline; ok round-untouched $? "$(cat "$LG"; A status)"
answered first; ok answered $? "rc=$(rc_of first) $(o first)"
[ "$(pid_of off)" = "$OFF" ] && [ "$(count '^PROMPT off .*say-first')" = 1 ]; ok same-cli $? "$(cat "$LG")"
kill "$W1" 2>/dev/null
done_case
aos req "$R" kernel kill eca-kernel </dev/null >/dev/null 2>&1

# ---- 16: codex: as today, a running round is not cut ----
mk c16
got=$(A llm set "$H/lib/agent/eca/eca-llm" codex) || ok llm-set 1 "$got"
ask_bg first -k "say-first SLEEP 10 t1"
waitfor 20 has '^PROMPT off .*say-first'; ok codex-running $? "$(cat "$LG"; A status)"
open_y
[ $RC = 1 ] && printf '%s' "$OUT" | grep -q 'a round is running without the screen'; ok refused-as-today $? "rc=$RC $OUT"
no_yline; ok no-hold $? "$(A status)"
waitfor 30 ended first; [ "$(rc_of first)" = 0 ] && o first | grep -q 'stub answer (codex)'; ok answered $? "rc=$(rc_of first) $(o first)"
done_case
