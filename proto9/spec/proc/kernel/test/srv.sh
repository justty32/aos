# Exercises kernel srv on test-owned children: the link while the proc runs, and only then.
. "$AOS_SPEC/test/kernel-lib.sh"
# The carrier cell keeps the cell short: this file runs only on the plain kernel.
if [[ -n ${KB_CARRIER:-} && $AOS_OBJ == "$KB_CARRIER" ]]; then exit 0; fi

role=api-local
top=$AOS_OBJ
while [[ ${top%/*} == */kernel/procs ]]; do top=${top%/*/*/*}; done
link=$top/kernel/srv/$role
one=decl-test-$$-srv
two=decl-test-$$-srv2
child c1

kc exec --name "$one" "$T/c1"
[[ $RC == 0 ]] || fail "exec: $OUT"
up "$one"
kc srv "$one" "$role"
# The role belongs to someone else in this tree, or this kernel keeps no roles: nothing to test here.
if [[ $RC == 1 && ( $OUT == *'is held by'* || $OUT == *'take it away first'* || $OUT == *'registry'*'is off'* ) ]]; then exit 0; fi
ok "srv on a running proc"
has_role() { k ls -j | grep -F "\"id\": \"$one\"" | grep -qF "\"srv\": \"$role\""; }
up_at() { [[ -L $link ]] && rr "$link" "$AOS_OBJ/kernel/procs/$one"; }
has_role || fail "ls -j does not show the role"
up_at || fail "no link to the running proc at $link"
[[ $(readlink -- "$link") != /* ]] || fail "the link is not relative"

kc kill "$one"; ok "kill"
[[ ! -L $link ]] || fail "the link stayed after kill"
has_role || fail "kill dropped the role"
kc start "$one"; ok "start"
up "$one"
up_at || fail "no link after start"

kc exec --stopped --name "$two" "$T/c1"
[[ $RC == 0 ]] || fail "exec --stopped: $OUT"
before=$(k ls -j) || fail "snapshot"
kc srv "$two" "$role"; no "a role that is held"
kc srv "$two" 'decl-test/role'; no "a role name with /"
kc srv "$two" '.decl-test-role'; no "a role name with a leading ."
kc srv "$two" "$(printf 'n%.0s' $(seq 65))"; no "a role name of 65 characters"
kc srv "decl-test-$$-none" "$role"; no "an unknown proc"
want "$(k ls -j)" "$before" "registry after refused calls"
up_at || fail "a refused call changed the link"

kc srv --rm "$one"; ok "srv --rm"
[[ ! -L $link ]] || fail "the link stayed after srv --rm"
! has_role || fail "ls -j still shows the role"
kc srv --rm "$one"; no "srv --rm of a proc without a role"
exit 0
