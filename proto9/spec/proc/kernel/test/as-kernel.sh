# Checks the private agent's kernel domain through a remove/add cycle while the agent stays up.
. "$AOS_SPEC/test/kernel-lib.sh"
if [[ -z ${KB_CARRIER:-} || $AOS_OBJ != "$KB_CARRIER" ]]; then exit 0; fi
A=$AOS_OBJ
P=$A/kernel/procs
x() { aos req "$A" "$@"; }
x agent status >/dev/null || fail "carrier agent status probe"
[[ -n ${KB_PARENT:-} ]] || fail "fixture has no parent kernel path"

# If a check fails with the domain off, restore service before deleting our own children.
restore() {
  local rc=$?
  if ! k ls >/dev/null 2>&1; then
    x ext add kernel >/dev/null 2>&1 || { echo "as-kernel: could not restore the domain" >&2; rc=1; }
  fi
  cleanup
  return "$rc"
}
trap restore EXIT
trap 'exit 1' HUP INT TERM

same_aspect() {
  [[ -S $A/kernel/.sock && ! -e $A/kernel/.exec && ! -L $A/kernel/.exec ]] || fail "wrong carrier aspect layout"
  local top aspect
  top=$(k ls -l) && aspect=$(aos req "$A/kernel" ls -l) || fail "one kernel spelling failed"
  want "$aspect" "$top" "both kernel request paths"
}
child c1
live=decl-test-$$-live
stopped=decl-test-$$-stopped
added=decl-test-$$-added
kc exec --name "$live" "$T/c1"; [[ $RC == 0 && $OUT == "$live" ]] || fail "exec running child: $OUT"
up "$live"
e=$(envfile "$live")
printf '%s\n' "$e" | grep -qxF "KERN=$A" || fail "carrier did not give its endpoint as the child's AOS_KERNEL"
printf '%s\n' "$e" | grep -qxF "SELF=$P/$live" || fail "carrier child's endpoint is not its instance path"
: > "$P/$live/decl-test" || fail "write running child's marker"
kc exec --name "$stopped" "$T/c1"; [[ $RC == 0 && $OUT == "$stopped" ]] || fail "exec child to stop: $OUT"
kc kill "$stopped"; ok "stop second child"
fake "$T/$added" "$T/reply0" "$T/added-requests"
kc add "$T/$added"; [[ $RC == 0 && -n $OUT ]] || fail "add external test proc: $OUT"
added=$OUT
same_aspect
out=$(x agent tools call decl-test-kernel-env) || fail "fixture tool failed with kernel carried: $out"
want "$out" "$A" "tool AOS_KERNEL while carried"

[[ -f $A/kernel/registry.json ]] || fail "no saved registry before removal"
rm -- "$T/env-$live" || fail "clear child startup marker before domain cycle"
x ext rm kernel >/dev/null || fail "remove kernel domain"
x agent status >/dev/null || fail "agent stopped when kernel was removed"
for endpoint in "$A" "$A/kernel"; do
  if [[ $endpoint == "$A" ]]; then set -- kernel ls; else set -- ls; fi
  aos req "$endpoint" "$@" >/dev/null 2>&1 && fail "kernel requests still work at $endpoint"
done
[[ ! -S $A/kernel/.sock && -f $A/kernel/registry.json && -f $P/$live/decl-test ]] || fail "removal did not take down only the kernel service"
[[ ! -S $P/$live/.sock && ! -S $P/$stopped/.sock && -S $P/$added/.sock ]] || fail "removal did not stop just the running owned child"
out=$(x agent tools call decl-test-kernel-env) || fail "fixture tool failed without kernel: $out"
want "$out" "$KB_PARENT" "tool AOS_KERNEL reverted to the carrier's parent"

x ext add kernel >/dev/null || fail "add kernel domain back"
x agent status >/dev/null || fail "agent stopped when kernel was added"
same_aspect
up "$live"
e=$(envfile "$live")
printf '%s\n' "$e" | grep -qxF "KERN=$A" || fail "automatically woken child did not get the carrier endpoint"
[[ -f $P/$live/decl-test && ! -S $P/$stopped/.sock && -S $P/$added/.sock ]] || fail "adding kernel did not preserve all three instances"
want "$(status "$stopped")" stopped "re-adding kernel did not wake the stopped child"
want "$(status "$added")" added "re-adding kernel kept the added proc"
[[ ! -e $T/added-requests.hits ]] || fail "the carrier called the external proc during the cycle"
grep -Eq '^[^ ]+ kernel: .*decl-test-.*started' "$A/log" || fail "the kernel's start line is missing from the agent's log"
kc rm "$added"; ok "remove the test link without touching its target"
exit 0
