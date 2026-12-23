# mv_cuts.sh: part of mv.sh: (4) the move cut after the staging entry, the folder rename the old entry's rm and the publish, then run again.
cut_case() {   # cut_case STEP NAME REBOOT
  local at=$1 n=$2 out rc
  new_agent "$R" "$n"
  A "$P/s" agent mail send --to "$P/$n" "keep$at" >/dev/null || die "letter-$n" failed
  settled "$P/$n" "keep$at"
  out=$(AOS_MV_STOP_AFTER=$at M --stop "$P/$n" "$N/${n}x"); rc=$?
  chk "cut$at-exit" "^1\$" "$rc"
  chk "cut$at-where" "aos-mv: cut after step $at" "$out"
  if [ "$3" = reboot ]; then
    aos-shutdown "$R" >/dev/null 2>&1 || die "cut$at-shutdown" failed
    out=$(aos-boot "$R" 2>&1) || die "cut$at-boot" "$out"
    up "$KN"; up "$P/s"
  fi
  out=$(M --stop "$P/$n" "$N/${n}x"); rc=$?
  chk "cut$at-rerun-exit" '^0$' "$rc"
  [ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
  chk "cut$at-rerun-resumed" 'resume: a cut move' "$out"
  chk "cut$at-rerun-not-started" "kernel start ${n}x" "$(printf '%s\n' "$out" | tail -1)"
  chk "cut$at-one-instance" '^gone there gone$' "$(has "$P/$n") $(has "$N/${n}x") $(has "$N/${n}x.mv")"
  chk "cut$at-entries" '^0 1$' "$(A "$R" kernel ls | grep -cx "$n") $(A "$KN" kernel ls | grep -c "^$n")"
  A "$KN" kernel start "${n}x" >/dev/null || die "cut$at-start" failed
  up "$N/${n}x"
  chk "cut$at-letter" "^keep$at\$" "$(letters "$N/${n}x" "keep$at")"
}
cut_case 3 c3 -
cut_case 4 c4 reboot
cut_case 5 c5 -
cut_case 6 c6 -
