# Checks the registry switch on a disposable kernel without changing or restarting X.
. "$AOS_SPEC/test/kernel-lib.sh"
# The carrier cell keeps the cell short: this file runs only on the plain kernel.
if [[ -n ${KB_CARRIER:-} && $AOS_OBJ == "$KB_CARRIER" ]]; then exit 0; fi

D=$T/registry-kernel
RFILE=$D/kernel/registry.json
CONF=$D/kernel/conf.json
private_pid=
trap 'stop_private; kids=; cleanup' EXIT
trap 'exit 1' HUP INT TERM

# Only the private daemon is started and stopped; stopping it also reaps its test children.
stop_private() {
  if [[ -n $private_pid ]]; then
    kill -TERM "$private_pid" 2>/dev/null || :
    wait "$private_pid"
    local rc=$?
    private_pid=
    return "$rc"
  fi
}
start_private() {
  local i
  env -u AOS_PROC_SELF -u AOS_OBJ -u AOS_OP aos-kernel "$@" "$D" >"$T/kernel.out" 2>"$T/kernel.err" &
  private_pid=$!
  for ((i=0; i<60; i++)); do
    [[ -S $D/.sock ]] && k ls >/dev/null 2>&1 && return
    kill -0 "$private_pid" 2>/dev/null || break
    sleep 0.025
  done
  fail "private kernel not ready: $(cat "$T/kernel.out" "$T/kernel.err")"
}
# Once X is positively identified, use the shared request helpers on the private kernel only.
AOS_OBJ=$D
child decl-test-$$
target=$T/decl-test-$$
start_private
kc exec "$target"; [[ $RC == 0 && -n $OUT ]] || fail "default exec: $OUT"
old=$(printf '%s\n' "$OUT" | tail -n 1)
[[ -f $RFILE ]] || fail "default registry did not save the new proc"
cp -- "$RFILE" "$T/running" || fail "snapshot running registry"
oldp=$D/kernel/procs/$old
printf '%s\n' kept > "$oldp/decl-test" || fail "write instance marker"

printf '%s\n' '{"registry":"off"}' > "$CONF" || fail "write private kernel conf"
kc kill "$old"; ok "kill after editing conf"
[[ -f $RFILE ]] && ! cmp -s "$RFILE" "$T/running" || fail "editing conf disabled a registry write before restart"
cp -- "$RFILE" "$T/saved" || fail "snapshot stopped registry"
stop_private || fail "stop private kernel before starting with saving off"

start_private
kc ls; ok "saving off: old proc not read"
want "$(cat "$oldp/decl-test")" kept "saving off: old instance contents"
kc exec --name "$old" "$target"; no "saving off: explicit name occupied by an old instance"
kc exec "$target"; [[ $RC == 0 && -n $OUT ]] || fail "saving off: unnamed exec: $OUT"
fresh=$(printf '%s\n' "$OUT" | tail -n 1)
[[ $fresh != "$old" ]] || fail "saving off: unnamed exec reused the old id"
want "$(status "$fresh")" running "saving off: new proc in memory"
cmp -s "$RFILE" "$T/saved" || fail "saving off rewrote the old registry while running"
stop_private || fail "stop private kernel with saving off"
cmp -s "$RFILE" "$T/saved" || fail "saving off changed or deleted the old registry on stop"
want "$(cat "$oldp/decl-test")" kept "saving off: old instance after stop"

# Malformed config falls back to on: read the saved proc, not the unsaved one, and warn in the log.
printf '%s\n' '{' > "$CONF" || fail "write malformed conf"
start_private --log log.txt
kc ls -l; want "$RC" 0 "listing after startup with malformed conf"
want "$(printf '%s\n' "$OUT" | cut -f1,2)" "$old"$'\t'stopped "startup restored just the saved proc"
want "$(grep -Ec '^[^ ]+ kernel: .*conf\.json.*registry' "$D/log.txt")" 1 "one registry configuration warning"
stop_private || fail "stop private kernel after checking the saved list"
exit 0
