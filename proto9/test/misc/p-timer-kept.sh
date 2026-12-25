#!/usr/bin/env bash
# p-timer-kept.sh: a kept timer list that cannot be read stops the agent from starting, is named, and is never written over ("Carrying on after a new install" in aos-spec/proc/updatable).
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init timer-kept "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
waitfor() { local n=$(( $1 * 10 )) i; shift; for i in $(seq "$n"); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
out=$(timeout 60 aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R"); X=$R/kernel/procs/a; F=$X/agent/timer/list.json
req() { timeout 40 aos req "$@"; }
out=$(req "$R" kernel exec --name a --log log.txt "$H/src/fsm-text" 2>&1) || die exec "$out"
waitfor 10 req "$X" agent status || die up "a does not answer"
out=$(req "$X" agent timer add --name keep --every 1h -- /bin/true 2>&1) || die add "$out"
out=$(req "$R" kernel sleep a 2>&1) || die sleep "$out"
cp "$F" "$W/good"
up() { req "$R" kernel wake a || req "$R" kernel start a; }      # asleep: wake; stopped (its last start failed): start
# bad: with F as it is now: start a -> does it answer, how many lines of its log name the file, is the file as it was, is a state left
bad() {
  cp "$F" "$W/was"; : >"$X/log.txt"
  up >/dev/null 2>&1
  local up=down; req "$X" agent timer ls >/dev/null 2>&1 && up=up
  local named=unnamed; grep -q "^error: agent $X not started: $F: .*fix or remove it" "$X/log.txt" && named=named
  local kept=changed; cmp -s "$F" "$W/was" && kept=kept
  local st=no-state; [ -e "$X/state" ] || [ -e "$X/agent/status" ] && st=state-left
  echo "$up $named $kept $st"
  [ "$up" = down ] || req "$R" kernel sleep a >/dev/null 2>&1
}
OK="down named kept no-state"
head -c $(( $(stat -c %s "$W/good") / 2 )) "$W/good" >"$F"
t cut-in-half 0 "$OK" "" bad
: >"$F";                             t empty 0 "$OK" "" bad
echo '[1]' >"$F";                    t not-an-object 0 "$OK" "" bad
echo '{"n": 3}' >"$F";               t no-timers-array 0 "$OK" "" bad
sed 's/"next"/"nxt"/' "$W/good" >"$F"; t timer-without-next 0 "$OK" "" bad
printf '{"n": 0, "timers": [1]}' >"$F"; t timer-not-an-object 0 "$OK" "" bad
# put back: the agent starts and has its timer; with no file at all it starts with none
back() { up >/dev/null 2>&1; waitfor 10 req "$X" agent status; req "$X" agent timer ls | cut -f1; req "$R" kernel sleep a >/dev/null 2>&1; }
cp "$W/good" "$F"; t put-back 0 keep "" back
rm "$F";           t no-file-is-nothing-kept 0 "" "" back
# the timer proc alone (started again by a running agent): exit 1, a warning for status, the file as it was
alone() { mkdir -p "$W/x/agent/timer"; echo '[1]' >"$W/x/agent/timer/list.json"
  timeout 20 "$H/lib/agent/timer/timerproc" "$W/x" 2>/dev/null </dev/null | grep -c "\"warn\": \"timer: cannot start: $W/x/agent/timer/list.json: "
  echo "${PIPESTATUS[0]} $(cat "$W/x/agent/timer/list.json")"; }
t timer-proc-alone 0 $'1\n1 [1]' "" alone
finish
