#!/bin/sh
# exec.sh: the rules of kernel exec.md that change things: exec --cwd, --name, --env (any order, kept by start, refused forms start nothing, values never printed) on X = $AOS_OBJ, own children.
# Usage: exec.sh (from the checker: AOS_OBJ, AOS_SPEC). Exit 0: all hold; 1: the first that fails (named on stderr). Never touches X itself; every child is removed at the end.
. "$AOS_SPEC/test/kernel-lib.sh"
P=$AOS_OBJ/kernel/procs
child c1; mkdir "$T/wd"
snap() { ls "$P" | sort; }
before=$(snap)
# nothing: a refused exec exits non-zero with a reason and adds nothing to X/kernel/procs
none() { kc exec "$@" "$T/c1"; no "exec $*"; want "$(snap)" "$before" "exec $*: the list or the folder changed"; }
cenv() { printf '%s\n' "$1" | sed -n "s/^$2=//p"; }
sec=s3cr3t-v4lue-$$

# --cwd, --name, --env together (flags in a free order): the id is the name, the child has the cwd and the variables, the later of two equal names wins, a value may hold = or be empty
nm=dt-$$-a
kc exec --env FOO=a=b --env EMP= --name "$nm" --env FOO=c --cwd "$T/wd" --env HOME=/zz --env SEC="$sec" "$T/c1"; [ $RC -eq 0 ] || fail "exec with the three flags: exit $RC, $OUT"
want "$(printf '%s\n' "$OUT" | tail -n 1)" "$nm" "last line of exec --name"
[ -d "$P/$nm" ] || fail "exec --name: X/kernel/procs/$nm is not there"
e=$(envfile "$nm")
rr "$(cenv "$e" PWD)" "$T/wd" || fail "exec --cwd: the child's cwd is '$(cenv "$e" PWD)', not $T/wd"
want "$(cenv "$e" FOO)" c "later --env FOO wins"; want "$(cenv "$e" HOME)" /zz "--env HOME overrides the kernel's own"; want "$(cenv "$e" SEC)" "$sec" "--env value"
want "$(cenv "$e" EMP)" "" "empty --env value"
# the same set and cwd stay with the proc: after kill and start the child sees them again
kc kill "$nm"; ok "kill"; rm -f "$T/env-$nm"; kc start "$nm"; ok "start"
e=$(envfile "$nm"); rr "$(cenv "$e" PWD)" "$T/wd" || fail "start: the cwd did not stay"
want "$(cenv "$e" FOO)" c "start: --env FOO stays"; want "$(cenv "$e" HOME)" /zz "start: --env HOME stays"; want "$(cenv "$e" SEC)" "$sec" "start: --env SEC stays"
# ls -l and ls -j: cwd, and the env names without values; the values are in no list, and not in a failure explanation
lj=$(k ls -j); ll=$(k ls -l)
printf '%s\n' "$lj" | grep "\"id\": \"$nm\"" | grep "\"cwd\": \"$T/wd\"" | grep -q '"env": \["EMP", "FOO", "HOME", "SEC"\]' || fail "ls -j: cwd or env names of $nm are not as given"
printf '%s\n%s\n' "$lj" "$ll" | grep -q -- "$sec" && fail "ls -l or ls -j prints an env value"
kc exec --env SEC="$sec" --cwd "$T/nosuch" "$T/c1"; no "exec with a cwd that is not there"; printf '%s\n' "$OUT" | grep -q -- "$sec" && fail "the failure explanation prints an env value"
touch "$T/afile"; before=$(snap); none --cwd "$T/afile"

# --name: letters, digits, _ - . are fine, 64 characters are fine; the rest is refused (a clash with a running, a stopped, an added proc too) and nothing starts
long=$(printf 'a%.0s' $(seq 64))
child idle
for m in a_b-c.d "$long"; do
  t=c1; [ "$m" != "$long" ] || t=idle
  kc exec --name "$m" "$T/$t"; [ $RC -eq 0 ] || fail "exec --name $m: exit $RC, $OUT"; want "$(printf '%s\n' "$OUT" | tail -n 1)" "$m" "name $m"
done
kc kill "$nm"; ok "kill the first"; fake "$T/addt" "$T/reply0" "$T/log-add"; kc add "$T/addt"; [ $RC -eq 0 ] || fail "add: $OUT"
ad=$(printf '%s\n' "$OUT" | tail -n 1); before=$(snap)
for m in "" .. help "a:b" "$ad" a_b-c.d "$nm"; do none --name "$m"; done
want "$(status "$nm")" stopped "the stopped proc whose name was asked again"

# --env: names of letters, digits and _ not starting with a digit; the names the kernel or the caller sets
for a in =x AOS_MT_BUSY=1 AOS_OBJ=x AOS_OP=x; do none --env "$a"; done
# a value starting with ~ is taken as it is, with a warning line before the id
kc exec --env "A=~" "$T/c1"; [ $RC -eq 0 ] || fail "exec --env A=~: exit $RC, $OUT"
case $OUT in "warning: "*) ;; *) fail "exec --env A=~: no warning line: $OUT" ;; esac
exit 0
