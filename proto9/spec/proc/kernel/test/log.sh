# Checks default output, log opening, append on restart, and diagnostics for a child that exits at startup.
. "$AOS_SPEC/test/kernel-lib.sh"
# Cell budget: with the fixture, this file runs on the carrier cell only (registry.sh and rename.sh run on the plain kernel cell).
if [[ -n ${KB_CARRIER:-} && $AOS_OBJ != "$KB_CARRIER" ]]; then exit 0; fi

P=$AOS_OBJ/kernel/procs
plain=decl-test-$$-plain
logged=decl-test-$$-log
bad=decl-test-$$-badlog
mkdir "$T/target" "$T/wd" || fail "make child and working folders"
cat > "$T/target/.exec" <<SH
#!/bin/sh
# Writes distinct stdout and stderr lines before serving, or exits 3 with a numbered startup trace.
id=\${AOS_PROC_SELF##*/}
printf '%s\n' "\${KB_LOG_MARK:-plain}" >> "$T/ran-\$id"
if [ -e "$T/crash" ]; then
  for n in \$(seq 1 25); do printf 'kb-failed-%02d  detail\n' "\$n"; done
  exit 3
fi
printf '%s\n' 'kb example on stdout'
printf '%s\n' 'kb example on stderr' >&2
o1=\$(readlink "/proc/\$\$/fd/1"); o2=\$(readlink "/proc/\$\$/fd/2")
printf '%s\n' "\$o1" > "$T/stdout-\$id"; printf '%s\n' "\$o2" > "$T/stderr-\$id"
cd "\$AOS_PROC_SELF" && exec python3 "$FE" unix .sock "$T/reply0" "$T/requests"
SH
TGT=$T/target
chmod +x "$TGT/.exec" || fail "make child executable"

kc exec --name "$plain" "$TGT"; [[ $RC == 0 && $OUT == "$plain" ]] || fail "exec without --log: $OUT"
up "$plain"
for fd in stdout stderr; do
  want "$(cat "$T/$fd-$plain")" /dev/null "default child $fd"
done
[[ ! -e $P/$plain/log ]] && ! compgen -G "$P/$plain/log.*" >/dev/null || fail "default exec created a log"
: > "$T/crash"
kc exec --name "$bad" "$TGT"; no "early exit without a log"
printf '%s\n' "$OUT" | grep -qi 'no log' || fail "early exit did not explain the lack of a log"
[[ $OUT != *kb-failed-* ]] || fail "exec included child output with logging off"
rm -- "$T/crash" "$T/ran-$bad" || fail "reset startup marker"

for name in '' . .. x/y "$T/absolute-log"; do
  kc exec --log "$name" --name "$bad" "$TGT"; no "invalid --log name '$name'"
  [[ $OUT != *$'\n'* && ! -e $T/ran-$bad && ! -e $P/$bad ]] || fail "bad --log name started a proc or returned more than one line"
done

kc exec --env KB_LOG_MARK=logged --log log.txt --cwd "$T/wd" --name "$logged" "$TGT"
[[ $RC == 0 && $OUT == "$logged" ]] || fail "exec with --log: $OUT"
up "$logged"
F=$P/$logged/log.txt
want "$(stat -c %a -- "$F")" 600 "log permissions"
want "$(head -n 1 "$F" | cut -d ' ' -f2-)" "kernel: starting $TGT" "first log separator"
want "$(tail -n +2 "$F")" $'kb example on stdout\nkb example on stderr' "unchanged stdout and stderr in the log"

check_append() {
  local n=$1
  head -c "$(wc -c < "$T/log-before")" "$F" | cmp -s "$T/log-before" - || fail "restart overwrote the log instead of appending"
  want "$(grep -Fc " kernel: starting $TGT" "$F")" "$n" "one separator per start"
  want "$(grep -Fxc 'kb example on stderr' "$F")" "$n" "stderr appended on every start"
}
cp -- "$F" "$T/log-before" || fail "snapshot first log"
kc kill "$logged"; ok "kill logged child"
kc start "$logged"; ok "start logged child"; up "$logged"; check_append 2
kc sleep "$logged"; ok "sleep logged child"
kc wake "$logged"; ok "wake logged child"; up "$logged"; check_append 3
kc sleep "$logged"; ok "sleep before failed wake"
: > "$T/crash"
kc wake "$logged"; no "logged wake that exits at once"
seq -f 'kb-failed-%02g  detail' 6 25 > "$T/expected-tail"
printf '%s\n' "$OUT" | tail -n 20 | cmp -s "$T/expected-tail" - || fail "failed wake did not show its last 20 lines unchanged"
[[ $OUT != *'kb-failed-05'* && $OUT != *'kb example on '* && $OUT != *'kernel: starting '* ]] || fail "failed wake leaked lines outside its own tail"

# Substitute only a test-owned log and target; refusal must leave both of them alone.
rm -- "$T/crash" || fail "clear startup failure"
cp -- "$T/ran-$logged" "$T/ran-before" || fail "snapshot starts"
printf 'keep this file\n' > "$T/other"
mv -- "$F" "$T/saved-log" && ln -s -- "$T/other" "$F" || fail "set up log link"
kc start "$logged"; no "start with a log link"
[[ -L $F ]] && cmp -s "$T/ran-before" "$T/ran-$logged" || fail "start with a log link changed the link or ran the target"
printf 'keep this file\n' | cmp -s "$T/other" - || fail "start wrote through the log link"
exit 0
