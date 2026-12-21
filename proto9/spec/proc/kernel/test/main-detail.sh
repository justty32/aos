#!/bin/sh
# main-detail.sh: the table of kernel main-detail.md (start, wake, kill, sleep, rm, rm --kill, procs on a running, stopped, sleeping, added proc and on no such id) on X = $AOS_OBJ, own children.
# Also: start of a target that exits at once keeps the proc listed and recorded stopped; start carries AOS_KERNEL. Usage: main-detail.sh (from the checker: AOS_OBJ, AOS_SPEC).
# Exit 0: all hold; 1: the first that fails (named on stderr). Never touches X itself; every child is removed at the end.
. "$AOS_SPEC/test/kernel-lib.sh"
P=$AOS_OBJ/kernel/procs
mk() { kc exec --name "dt-$$-$1" "$T/c1"; [ $RC -eq 0 ] || fail "exec $1: exit $RC $OUT"; id=dt-$$-$1; }
st() { want "$(status "$1")" "$2" "$3"; }
gone() { [ ! -e "$P/$1" ] || fail "$2: the instance of $1 is still there"; }
# procs on a stopped or sleeping proc: 127, English with a note that says what it is and that start runs it again
note() { k procs "$1" state >"$T/o" 2>/dev/null; [ $? -eq 127 ] || fail "$2: procs did not exit 127"
  grep -qi "$3" "$T/o" && grep -q start "$T/o" || fail "$2: procs gives no note ($3, start): $(cat "$T/o")"; }
child c1

# a running proc: start, wake fail; rm refused; procs passes on (7); sleep records sleeping and takes the sock away
mk a; a=$id; up "$a"
kc start "$a"; no "start of a running proc"; kc wake "$a"; no "wake of a running proc"; kc rm "$a"; no "rm of a running proc"
k procs "$a" state >/dev/null 2>&1; want $? 7 "procs on a running proc"
kc sleep "$a"; ok "sleep of a running proc"; st "$a" sleeping "status after sleep"; [ ! -S "$P/$a/.sock" ] || fail "sleep: the sock is still there"
# a sleeping proc: sleep, rm fail; procs 127 and a note; wake starts again; kill records stopped instead
kc sleep "$a"; no "sleep of a sleeping proc"; kc rm "$a"; no "rm of a sleeping proc"; note "$a" "procs on a sleeping proc" sleeping
kc wake "$a"; ok "wake of a sleeping proc"; up "$a"; st "$a" running "status after wake"
kc sleep "$a"; ok "sleep again"; kc kill "$a"; ok "kill of a sleeping proc"; st "$a" stopped "kill of a sleeping proc records stopped"
# a stopped proc: kill, sleep, wake, rm fail; procs 127 and a note; start starts again with AOS_KERNEL
kc kill "$a"; no "kill of a stopped proc"; kc sleep "$a"; no "sleep of a stopped proc"; kc wake "$a"; no "wake of a stopped proc"
kc rm "$a"; no "rm of a stopped proc"; note "$a" "procs on a stopped proc" stopped
rm -f "$T/env-$a"; kc start "$a"; ok "start of a stopped proc"; up "$a"; st "$a" running "status after start"
envfile "$a" | sed -n 's/^KERN=//p' | { read -r v; rr "$v" "$AOS_OBJ"; } || fail "start: AOS_KERNEL is not this kernel"
# rm --kill: kills a running proc and deletes its instance; a stopped and a sleeping one too
kc rm --kill "$a"; ok "rm --kill of a running proc"; gone "$a" "rm --kill of a running proc"
mk b; b=$id; kc kill "$b"; ok "kill b"; kc rm --kill "$b"; ok "rm --kill of a stopped proc"; gone "$b" "rm --kill of a stopped proc"
mk c; c=$id; kc sleep "$c"; ok "sleep c"; kc rm --kill "$c"; ok "rm --kill of a sleeping proc"; gone "$c" "rm --kill of a sleeping proc"

# start of a target that exits at once: non-zero with the reason, the proc stays listed and recorded stopped, its instance is kept, the reason names start and rm --kill
mk d; d=$id; kc kill "$d"; ok "kill d"; : > "$T/fail"
kc start "$d"; no "start of a target that exits at once"; printf '%s\n' "$OUT" | grep -q -- '--kill' || fail "start: the reason does not name rm --kill: $OUT"
st "$d" stopped "start that failed keeps the proc stopped"; [ -d "$P/$d" ] || fail "start that failed: the instance is gone"
rm -f "$T/fail"

# an added proc: start, wake, sleep fail; kill sends ctl stop and answers its exit code, records nothing; rm --kill removes the link and sends ctl stop too
fake "$T/addt" "$T/reply0" "$T/log-add"; kc add "$T/addt"; [ $RC -eq 0 ] || fail "add: $OUT"; e=$(printf '%s\n' "$OUT" | tail -n 1)
kc start "$e"; no "start of an added proc"; kc wake "$e"; no "wake of an added proc"; kc sleep "$e"; no "sleep of an added proc"
kc kill "$e"; ok "kill of an added proc"; want "$(head -n 1 "$T/log-add")" "ctl stop" "the request kill sends to an added proc"
st "$e" added "kill of an added proc records nothing"; [ -S "$T/addt/.sock" ] || fail "kill of an added proc: the target is gone"
kc rm --kill "$e"; ok "rm --kill of an added proc"; gone "$e" "rm --kill of an added proc"; want "$(wc -l < "$T/log-add.hits")" 2 "requests to the added proc (ctl stop twice)"
# an added proc that does not answer 0 to ctl stop: kill fails with a reason; rm --kill fails too but takes it off the list all the same
fake "$T/addf" "$T/reply7" "$T/log-addf"; kc add "$T/addf"; [ $RC -eq 0 ] || fail "add: $OUT"; f=$(printf '%s\n' "$OUT" | tail -n 1)
kc kill "$f"; no "kill of an added proc that answers 7"
kc rm --kill "$f"; no "rm --kill of an added proc that answers 7"; gone "$f" "rm --kill of an added proc that answers 7"
# an id that is not there: every command fails with a reason
for w in start kill rm "rm --kill"; do kc $w zz-nosuch-$$; no "$w of no such id"; done
exit 0
