#!/usr/bin/env bash
# hook.sh: the round trip of the hook interface (proc/hook main, main-detail) on one holder, generic; leaves its hooks as found.
# Usage: hook.sh [--part reg|notify|block] EVENT [LEVEL WORD...] [-- FIRE WORD...]
#   X is $AOS_OBJ; every call is `aos req "$AOS_OBJ" LEVEL WORD... hook EVENT ...` (no LEVEL words when X is the aspect folder R/D).
#   EVENT: an event the holder has; one starting with before_ also gets the blocking checks.
#   FIRE WORDs: a command that makes the holder fire EVENT once. Exit 0 = the action went ahead; non-zero = refused (a before_ event after a blocking hook said no). No FIRE: only the
#   registration checks run. Exit codes of this script: 0 all passed; 1 a check failed (stderr says which); 2 bad usage. It adds only names dt<pid>*.
# Checks: add (name from the target's file name, a clash fails, --name), ls and ls -a, a relative target refused, -b refused outside before_ events. With FIRE: the hook ran with AOS_HOOK_EVENT, JSON
#   on stdin and only its recorded arguments; notify hooks not waited for, in ls order, -t kills one and the next runs; -b waits, non-zero blocks and the rest do not run, a timeout blocks, a hook
#   that cannot be called lets it through, a later one can still block. About 6 s with FIRE; --part runs one third of it (reg, notify, block) for a level that must keep each require short.
[ $# -ge 1 ] || { echo "usage: hook.sh [--part P] EVENT [LEVEL WORD...] [-- FIRE WORD...]" >&2; exit 2; }
[ -n "$AOS_OBJ" ] || { echo "hook: AOS_OBJ is not set" >&2; exit 2; }
PART=all; [ "$1" = --part ] && { PART=$2; shift 2; }
case $PART in all|reg|notify|block) ;; *) echo "hook: --part is reg, notify or block" >&2; exit 2;; esac
EV=$1; shift
LW=(); FIRE=()
while [ $# -gt 0 ]; do
  if [ "$1" = -- ]; then shift; FIRE=("$@"); break; fi
  LW+=("$1"); shift
done
h() { aos req "$AOS_OBJ" "${LW[@]}" hook "$@"; }
fail() { echo "hook: $1" >&2; exit 1; }
now() { date +%s.%N; }
since() { awk -v a="$1" -v b="$(now)" 'BEGIN { printf "%.1f", b - a }'; }
lt() { awk -v a="$1" -v b="$2" 'BEGIN { exit !(a < b) }'; }
waitf() { local i; for i in $(seq $(($2 * 10))); do [ -e "$1" ] && return 0; sleep 0.1; done; return 1; }
count() { h ls | awk -F'\t' -v e="$EV" '$1 == e { n = $2 } END { print n + 0 }'; }
lines() { h "$EV" ls | awk -F'\t' -v n="$1" '$1 == n'; }
h ls >/dev/null 2>&1 || fail "probe: hook ls does not exit 0"
T=$(mktemp -d) || fail "mktemp"
P=dt$$          # every name we add starts with this
BASE=$(h ls -a | sort)
LEFT=()   # names added and not yet removed
cleanup() { local n; for n in "${LEFT[@]}"; do [ -n "$n" ] && h "$EV" rm "$n" >/dev/null 2>&1; done; rm -rf "$T"; }
rmh() { h "$EV" rm "$P$1" >/dev/null || fail "rm $1"; LEFT=("${LEFT[@]/$P$1}"); }
trap cleanup EXIT
trap 'exit 1' INT TERM
# the hook program: rec NAME SLEEP RC: records the event, stdin and the number of arguments, notes the order, sleeps, prints a reason, exits RC
cat > "$T/${P}rec" <<'SH'
#!/bin/sh
d=$1; n=$2
echo "$AOS_HOOK_EVENT" > "$d/$n.event"; echo $# > "$d/$n.argc"; cat > "$d/$n.in"
echo "$n" >> "$d/order"
[ "$3" = 0 ] || sleep "$3"
echo "reason-$n"; : > "$d/$n.done"; exit "$4"
SH
chmod +x "$T/${P}rec"
REC="$T/${P}rec"
add() { local n=$1; shift; h "$EV" add --name "$P$n" "$@" && LEFT+=("$P$n"); }   # add NAME [flags] -- target argv...
BEFORE=$(count)
# --- registration: the name from the file name, a clash, ls, ls -a, a relative target
if [ $PART = all ] || [ $PART = reg ]; then
h "$EV" add -- "$REC" "$T" a 0 0 >/dev/null || fail "add: a hook with only a target failed"; LEFT+=("${P}rec")
[ "$(count)" -eq $((BEFORE + 1)) ] || fail "hook ls: the count of $EV did not go up by one"
A=$(h ls -a); l=$(lines "${P}rec"); [ -n "$l" ] || fail "ls: the name is not the target's file name"
[ "$(printf '%s' "$l" | awk -F'\t' '{print NF}')" -eq 3 ] || fail "ls: the line of a plain hook has not 3 columns"
[ "$(printf '%s' "$l" | cut -f2)" = notify ] || fail "ls: not notify without -b"
[ "$(printf '%s' "$l" | cut -f3)" = "$REC $T a 0 0" ] || fail "ls: the target column is not target and argv"
printf '%s\n' "$A" | awk -F'\t' -v e="$EV" -v n="${P}rec" '$1 == e && $2 == n && $3 == "notify" && NF == 4 { f = 1 } END { exit !f }' || fail "ls -a: no line event TAB name TAB notify TAB target"
h "$EV" add -- "$REC" "$T" a 0 0 >/dev/null 2>&1 && fail "add: a name clash did not fail"
add n1 -- "$REC" "$T" n1 0 0 >/dev/null || fail "add --name failed"
o=$(h "$EV" add --name "${P}rel" -- no-such-dir/x 2>&1); [ $? -ne 0 ] && [ -n "$o" ] || fail "add: a relative target is not refused with a reason on stdout"
if [ "${EV#before_}" = "$EV" ]; then
  h "$EV" add -b --name "${P}nb" -- "$REC" "$T" nb 0 0 >/dev/null 2>&1 && fail "add: -b on an event not starting with before_ was accepted"
fi
rmh n1
rmh rec
fi
# --- notify hooks
if [ ${#FIRE[@]} -gt 0 ] && { [ $PART = all ] || [ $PART = notify ]; }; then
  add n1 -- "$REC" "$T" n1 0 0 >/dev/null || fail "add n1"
  add n2 -t 1 -- "$REC" "$T" n2 3 0 >/dev/null || fail "add -t 1"
  add n3 -- "$REC" "$T" n3 0 0 >/dev/null || fail "add n3"
  t0=$(now)
  "${FIRE[@]}" >/dev/null 2>&1 || fail "fire: exit non-zero with only notify hooks"
  lt "$(since "$t0")" 2 || fail "notify: the hooks were waited for"
  [ ! -e "$T/n3.done" ] || fail "notify: the third ran before the second timed out"
  waitf "$T/n1.done" 3 || fail "notify: the hook did not run"
  [ "$(cat "$T/n1.event")" = "$EV" ] || fail "notify: AOS_HOOK_EVENT is not $EV"
  [ "$(cat "$T/n1.argc")" = 4 ] || fail "notify: not only the 4 recorded arguments"
  python3 -c 'import json,sys; json.load(sys.stdin)' < "$T/n1.in" 2>/dev/null || fail "notify: stdin is not JSON"
  waitf "$T/n3.done" 5 || fail "notify: the hook after a timed out one never ran"
  [ ! -e "$T/n2.done" ] || fail "notify: -t 1 did not kill a hook that sleeps 3 s"
  [ "$(tr '\n' ' ' < "$T/order")" = "n1 n2 n3 " ] || fail "notify: not in ls order"
  for n in n1 n2 n3; do rmh $n; done
  rm -f "$T"/order "$T"/n*.*
fi
# --- blocking hooks
if [ "${EV#before_}" != "$EV" ] && [ ${#FIRE[@]} -gt 0 ] && { [ $PART = all ] || [ $PART = block ]; }; then
  add b1 -b -- "$REC" "$T" b1 0.5 0 >/dev/null || fail "add -b"
  lines "${P}b1" | cut -f2 | grep -qx blockable || fail "ls: a -b hook is not blockable"
  t0=$(now)
  "${FIRE[@]}" >/dev/null 2>&1 || fail "block: exit non-zero with a blocking hook that exits 0"
  lt 0.4 "$(since "$t0")" || fail "block: not waited for"
  [ -e "$T/b1.done" ] || fail "block: not finished when the action went ahead"
  [ "$(cat "$T/b1.event")" = "$EV" ] && [ "$(cat "$T/b1.argc")" = 4 ] || fail "block: AOS_HOOK_EVENT or the arguments of the blocking hook"
  add b2 -b -- "$REC" "$T" b2 0 1 >/dev/null || fail "add -b b2"
  add b3 -b -- "$REC" "$T" b3 0 0 >/dev/null || fail "add -b b3"
  rm -f "$T"/order "$T"/b*.*
  "${FIRE[@]}" >/dev/null 2>&1 && fail "block: a hook exited 1 and the action went ahead"
  [ -e "$T/b2.done" ] && [ ! -e "$T/b3.event" ] || fail "block: the hooks after the one that blocked still ran"
  [ "$(tr '\n' ' ' < "$T/order")" = "b1 b2 " ] || fail "block: order of the blocking hooks"
  rmh b2
  "${FIRE[@]}" >/dev/null 2>&1 || fail "block: still refused after rm"
  for n in b1 b3; do rmh $n; done
  add b4 -b -t 1 -- "$REC" "$T" b4 5 0 >/dev/null || fail "add -b -t 1"
  t0=$(now)
  "${FIRE[@]}" >/dev/null 2>&1 && fail "block: a hook that timed out did not block"
  lt "$(since "$t0")" 3.5 || fail "block: -t 1 took too long"
  rmh b4
  cp "$REC" "$T/${P}gone"; add gone -b -- "$T/${P}gone" "$T" g 0 0 >/dev/null || fail "add -b gone"
  rm -f "$T/${P}gone"
  "${FIRE[@]}" >/dev/null 2>&1 || fail "block: a hook that cannot be called blocked"
  add b5 -b -- "$REC" "$T" b5 0 1 >/dev/null || fail "add -b b5"
  "${FIRE[@]}" >/dev/null 2>&1 && fail "block: a later hook did not block"
fi
cleanup; trap - EXIT
[ "$(h ls -a | sort)" = "$BASE" ] || fail "the hooks of X are not as found"
exit 0
