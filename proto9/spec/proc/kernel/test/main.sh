#!/bin/sh
# main.sh: the rules of kernel main.md that change things, on X = $AOS_OBJ, with children that it starts and removes: exec (id, env, 1 s), a target that exits at once, kill, add and rm, procs.
# Usage: main.sh (from the checker: AOS_OBJ, AOS_SPEC). Exit 0: all hold; 1: the first that fails (named on stderr). Never touches X itself; every child it makes is removed at the end.
# Left out here: a stand-in folder given to add must be kept by its real path (main.md add and rm): this kernel keeps the stand-in path, so it is a listed fault, not a check.
. "$AOS_SPEC/test/kernel-lib.sh"
P=$AOS_OBJ/kernel/procs
before=$(k ls | sort); dirs=$(ls "$P" | sort)

# exec: exit 0, the last line is the proc id, answered within 1 s (twice tried under load), listed; the instance is a folder here; the child has its endpoint and the kernel's in its env
child c1
for try in 1 2; do
  t0=$(date +%s.%N); kc exec "$T/c1"; t1=$(date +%s.%N)
  [ $RC -eq 0 ] || fail "exec: exit $RC, stdout '$OUT'"
  id=$(printf '%s\n' "$OUT" | tail -n 1)
  awk -v a="$t0" -v b="$t1" 'BEGIN { exit !(b - a <= 1.0) }' && break
  [ $try -lt 2 ] || fail "exec: took over 1 s twice (last $(awk -v a="$t0" -v b="$t1" 'BEGIN { print b - a }') s)"
  kc rm --kill "$id"
done
printf '%s\n' "$id" | grep -q '^[A-Za-z0-9_.-][A-Za-z0-9_.-]*$' || fail "exec: last stdout line '$id' is not a proc id"
k ls | grep -qx -- "$id" || fail "exec: $id is not in ls"
[ -d "$P/$id" ] && [ ! -L "$P/$id" ] || fail "exec: X/kernel/procs/$id is not a folder of its own (an exec-started instance lives there)"
up "$id"; e=$(envfile "$id")
rr "$(printf '%s\n' "$e" | sed -n 's/^SELF=//p')" "$P/$id" || fail "exec: AOS_PROC_SELF is not X/kernel/procs/$id"
rr "$(printf '%s\n' "$e" | sed -n 's/^KERN=//p')" "$AOS_OBJ" || fail "exec: AOS_KERNEL is not the endpoint of this kernel"
case $(printf '%s\n' "$e" | sed -n 's/^KERN=//p') in /*) ;; *) fail "exec: AOS_KERNEL is not an absolute path" ;; esac
printf '%s\n' "$e" | grep -qx 'BUSY=unset' || fail "exec: the child carries AOS_MT_BUSY"

# procs: the exit code is the one the proc replies with (7)
k procs "$id" state >/dev/null 2>&1; want $? 7 "procs exit code of the replying proc"

# rm of an exec-started proc is refused with a reason that names rm --kill; it stays
kc rm "$id"; no "rm of an exec-started proc"
printf '%s\n' "$OUT" | grep -q -- '--kill' || fail "rm refusal does not name rm --kill: $OUT"
[ -d "$P/$id" ] || fail "rm refused but the instance is gone"

# kill: exit 0, empty stdout, the sock is gone, the instance stays
kc kill "$id"; ok "kill"
[ ! -S "$P/$id/.sock" ] && [ -d "$P/$id" ] || fail "kill: the sock is still there, or the instance is gone"

# kill lets it stop itself first: a child that takes 1 s to end after TERM has ended (and left its mark) when kill answers, in under 5 s
child term
kc exec "$T/term"; [ $RC -eq 0 ] || fail "exec term: exit $RC $OUT"; tid=$(printf '%s\n' "$OUT" | tail -n 1); sleep 0.3
t0=$(date +%s.%N); kc kill "$tid"; t1=$(date +%s.%N); ok "kill of the slow child"
[ -f "$T/bye" ] || fail "kill: the proc was not given time to end itself"
awk -v a="$t0" -v b="$t1" 'BEGIN { exit !(b - a < 5.5) }' || fail "kill: took over 5.5 s"

# a target that exits right after start: exec fails with a reason and the exit status, nothing is kept or listed
child quit
kc exec "$T/quit"; no "exec of a target that exits at once"
printf '%s\n' "$OUT" | grep -q 3 || fail "the reason does not give the exit status 3: $OUT"
want "$(k ls | sort)" "$(printf '%s\n' "$before" "$id" "$tid" | grep . | sort)" "ls after the failed exec"
want "$(ls "$P" | sort)" "$(printf '%s\n' "$dirs" "$id" "$tid" | grep . | sort)" "X/kernel/procs after the failed exec"

# add: a real object that takes requests; the instance is a link to it, procs reaches it, rm takes only the link; an object with .exec only is refused
fake "$T/addt" "$T/reply0" "$T/log-add"
kc add "$T/addt"; [ $RC -eq 0 ] || fail "add: exit $RC, stdout '$OUT'"
aid=$(printf '%s\n' "$OUT" | tail -n 1)
[ -L "$P/$aid" ] && rr "$P/$aid" "$T/addt" || fail "add: X/kernel/procs/$aid is not a link to the target"
k procs "$aid" state >/dev/null 2>&1; want $? 0 "procs on an added proc"
kc rm "$aid"; ok "rm of an added proc"
[ ! -e "$P/$aid" ] && [ -S "$T/addt/.sock" ] && ! k ls | grep -qx -- "$aid" || fail "rm of an added proc: link still there, or the target was touched"
mkdir "$T/onlyexec"; printf '#!/bin/sh\nexit 0\n' > "$T/onlyexec/.exec"; chmod +x "$T/onlyexec/.exec"
kc add "$T/onlyexec"; no "add of an object with only .exec"
exit 0
