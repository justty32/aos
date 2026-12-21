# Exercises kernel rename and checks that only the id changes for test-owned procs.
. "$AOS_SPEC/test/kernel-lib.sh"
# The carrier cell keeps the cell short: this file runs only on the plain kernel.
if [[ -n ${KB_CARRIER:-} && $AOS_OBJ == "$KB_CARRIER" ]]; then exit 0; fi

P=$AOS_OBJ/kernel/procs
old=decl-test-$$-old
new=decl-test-$$-new
asleep=decl-test-$$-asleep
link=decl-test-$$-link
renamed_link=decl-test-$$-added
child c1
mkdir "$T/wd" || fail "make working folder"

# Track both sides before requesting a rename, so cleanup can find the child even on failure.
move_proc() {
  kids="$kids $2"
  kc rename "$1" "$2"; ok "rename $1 to $2"
  [[ ! -e $P/$1 && ! -L $P/$1 ]] || fail "rename left the old path $1"
}
start_args=(--log log.txt --name "$old" --cwd "$T/wd" --env FOO=kept)
kc exec "${start_args[@]}" "$T/c1"
[[ $RC == 0 && $OUT == "$old" ]] || fail "exec: $OUT"
up "$old"
mkdir "$P/$old/decl-test" || fail "make instance marker folder"
printf '%s\n' "$P/$old" > "$P/$old/decl-test/path" || fail "write instance marker"
inode=$(stat -c '%d:%i' -- "$P/$old") || fail "stat instance"

kc rename "$old" "$new"; no "rename of a running proc"
printf '%s\n' "$OUT" | grep -Eiq 'stop|kill|sleep' || fail "running refusal does not explain how to stop it"
[[ -S $P/$old/.sock && ! -e $P/$new && ! -L $P/$new ]] || fail "running refusal changed the instance"
kc kill "$old"; ok "kill before rename"
fake "$T/$link" "$T/reply0" "$T/added-requests"
kc add "$T/$link"; [[ $RC == 0 ]] || fail "add: $OUT"
link=$OUT

before=$(k ls -j) || fail "snapshot registry before refused renames"
kc rename "$old" "$old"; no "rename to the same name"
kc rename "$old" "$link"; no "rename to a registered name"
kc rename "$old" 'not/a/name'; no "rename to an invalid name"
kc rename "$new" "$asleep"; no "rename of an unknown id"
want "$(k ls -j)" "$before" "registry after refused renames"
[[ -d $P/$old && ! -e $P/$new && ! -e $P/$asleep ]] || fail "refused rename changed the instance paths"

move_proc "$old" "$new"
want "$(stat -c '%d:%i' -- "$P/$new")" "$inode" "rename kept the same instance"
want "$(cat "$P/$new/decl-test/path")" "$P/$old" "rename did not edit contents that mention the old path"
want "$(status "$new")" stopped "rename kept stopped state"
cp -- "$P/$new/log.txt" "$T/before-log" || fail "rename kept no log"
kc start "$new"; ok "start after rename"
e=$(envfile "$new")
printf '%s\n' "$e" | grep -qxF 'FOO=kept' || fail "rename changed the saved env value"
printf '%s\n' "$e" | grep -qxF "PWD=$T/wd" || fail "rename changed the saved cwd"
[[ $(grep -Fc ' kernel: starting ' "$P/$new/log.txt") == 2 ]] || fail "start after rename did not append a separator inside the new instance"
head -c "$(wc -c < "$T/before-log")" "$P/$new/log.txt" | cmp -s "$T/before-log" - || fail "start after rename changed the old log"
[[ ! -e $P/$old ]] || fail "start after rename recreated the old path"
kc sleep "$new"; ok "sleep before rename"
move_proc "$new" "$asleep"
want "$(status "$asleep")" sleeping "rename kept sleeping state"

where=$(readlink -- "$P/$link") || fail "added instance is not a link"
move_proc "$link" "$renamed_link"
want "$(readlink -- "$P/$renamed_link")" "$where" "rename of added proc changed only the link name"
[[ -S $P/$renamed_link/.sock && ! -e $T/added-requests.hits ]] || fail "renaming an added proc touched its target"
kc rm "$renamed_link"; ok "remove the test link"
exit 0
