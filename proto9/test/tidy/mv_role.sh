# mv_role.sh: part of mv.sh: (6) a service with a role (`kernel srv`) moved, by aos-mv and by its --dry script, cut and resumed, refused.
S=$R/kernel/srv
new_agent "$R" p
A "$R" kernel srv p api-local >/dev/null || die role-p failed
where() { echo "$(readlink "$S/api-local") $(entry "$1" "$2" srv)"; }
at_kn() { echo "../procs/kn/kernel/procs/$1 \"api-local\""; }
held() { A "$R" kernel ls | grep -cx "$1"; }      # held ID: is it still on R's list
eq role-start '../procs/p "api-local"' "$(where "$R" p)"

out=$(M --dry --stop "$P/p" "$N/p2"); rc=$?
eq role-dry-exit 0 "$rc"
printf '%s\n' "$out" >"$W/role.sh"
chk role-dry-line 'kernel srv p2\.mv api-local </dev/null$' "$out"
chk role-dry-leave "^# $S/api-local: leave it, its role moves along" "$out"
eq role-dry-no-ln 0 "$(grep -c '^ln .*srv/api-local' "$W/role.sh")"
out=$(timeout 300 sh "$W/role.sh" 2>&1); rc=$?
eq role-script-exit 0 "$rc"; [ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
up "$N/p2"; up "$S/api-local"
eq role-script-link "$(at_kn p2)" "$(where "$KN" p2)"
eq role-script-old 0 "$(held p)"

out=$(M --stop "$N/p2" "$P/p"); rc=$?
eq role-back-exit 0 "$rc"; [ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
up "$S/api-local"
eq role-back-link '../procs/p "api-local"' "$(where "$R" p)"
eq role-back-old '' "$(A "$KN" kernel ls | grep -x p2)"

# the new kernel cannot take the role: the staging entry goes, the old one runs again
chmod a-w "$S"
out=$(M --stop "$P/p" "$N/p3"); rc=$?
chmod u+w "$S"
eq role-fail-exit 1 "$rc"
chk role-fail-says 'no role api-local on the staging entry .*staging entry removed.*p was started again' "$out"
up "$P/p"; up "$S/api-local"
eq role-fail-left '../procs/p "api-local" 1 gone' "$(where "$R" p) $(held p) $(has "$N/p3.mv")"

out=$(M --stop "$P/p" "$N/p3"); rc=$?
eq role-move-exit 0 "$rc"; [ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
up "$N/p3"; up "$S/api-local"
eq role-move-link "$(at_kn p3)" "$(where "$KN" p3)"
eq role-move-old 0 "$(held p)"

role_cut() {   # role_cut STEP OLD NEW-ID DROP: cut after STEP, run again; DROP: the cut came before the staging entry got the role
  local out rc from=$2 to=$3
  out=$(AOS_MV_STOP_AFTER=$1 M --stop "$from" "$P/$to"); eq "role-cut$1$4-exit" 1 "$?"
  chk "role-cut$1$4-where" "cut after step $1" "$out"
  [ -z "$4" ] || A "$R" kernel srv --rm "$to.mv" >/dev/null || die "role-cut$1-drop" failed
  out=$(M --stop "$from" "$P/$to"); rc=$?
  eq "role-cut$1$4-rerun" 0 "$rc"; [ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
  eq "role-cut$1$4-kept" '"api-local"' "$(entry "$R" "$to" srv)"
  A "$R" kernel start "$to" >/dev/null || die "role-cut$1-start" failed
  up "$P/$to"; up "$S/api-local"
  eq "role-cut$1$4-link" "../procs/$to" "$(readlink "$S/api-local")"
}
role_cut 3 "$N/p3" p4 ''
role_cut 4 "$P/p4" p5 ''
role_cut 3 "$P/p5" p6 -drop

# a kernel whose service holds the role, moved whole
A "$R" kernel srv --rm p6 >/dev/null || die role-rm-p6 failed
A "$R" kernel exec --name g "$H/src/kernel" >/dev/null || die exec-g failed
up "$P/g"
A "$P/g" kernel exec --name s "$H/src/fsm-text" >/dev/null || die exec-s failed
up "$P/g/kernel/procs/s"
A "$P/g" kernel srv s api-local >/dev/null || die role-s failed
out=$(M --stop "$P/g" "$N/gs"); rc=$?
eq role-group-exit 0 "$rc"; [ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
up "$S/api-local"
eq role-group-link '../procs/kn/kernel/procs/gs/kernel/procs/s "api-local"' "$(where "$N/gs" s)"
A "$N/gs" kernel srv --rm s >/dev/null || die role-rm-s failed
A "$R" kernel srv p6 api-local >/dev/null || die role-p6 failed

# a kernel without the call (the same kernel with the word taken out of its help): refused before anything changes
cp -a "$H/lib" "$W/oldlib"      # run as a file: a kernel starts the program of a source folder from its own install
sed -i "/('srv <id> <role>'/,/('--rm <id>'/d" "$W/oldlib/proc/kernel/kerncalls.py"
A "$R" kernel exec --name ko "$W/oldlib/proc/kernel/kernel" >/dev/null || die exec-ko failed
up "$P/ko"
chk role-oldhelp '^0$' "$(A "$P/ko" kernel help | grep -c '^srv')"
before=$(cat "$R/kernel/registry.json"; ls -A "$P" "$P/ko/kernel/procs"; readlink "$S/api-local")
out=$(M --stop "$P/p6" "$P/ko/kernel/procs/p7"); rc=$?
eq role-old-exit 2 "$rc"
chk role-old-says 'p6 has the role api-local and the kernel .*/ko has no "kernel srv" call' "$out"
eq role-old-unchanged "$before" "$(cat "$R/kernel/registry.json"; ls -A "$P" "$P/ko/kernel/procs"; readlink "$S/api-local")"
