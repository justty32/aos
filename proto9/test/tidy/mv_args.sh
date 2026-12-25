# mv_args.sh: part of mv.sh: option values that are empty, start with "-" or make no sense are refused before anything is touched;
# and a move carries the proc's args, boot_behavior and grace_wait.
for o in --root --outside --also --staging-name; do
  refused "empty$o" "$o got \"\"" M "$o" '' --stop "$P/d" "$N/d3"
  refused "dash$o" "$o got \"--dry\"" M "$o=--dry" --stop "$P/d" "$N/d3"
done
refused env-empty 'has no "="' M --env '' --stop "$P/d" "$N/d3"
for v in nan inf -1; do
  refused "margin-$v" '--timer-margin got' M "--timer-margin=$v" --stop "$P/d" "$N/d3"
  refused "wait-$v" '--wait got' M "--wait=$v" --stop "$P/d" "$N/d3"
done
for v in AOS_HOME AOS_REFS AOS_REFS_ROOT AOS_REFS_OUTSIDE; do
  refused "env-$v" "$v is set but empty" env "$v=" bash -c '"$@" 2>&1' x "$MV" --stop "$P/d" "$N/d3"
done
refused root-missing 'aos-refs refuses: .*no tree at' M --root "$W/nowhere" --stop "$P/d" "$N/d3"

# a move carries args, boot_behavior, grace_wait: give a stopped agent all three (set holds args; exec kept boot/grace), move it,
# the staging exec aos-mv rebuilds (--stopped, so the arg-rejecting target is not run) keeps them in the new kernel's entry.
new_agent "$R" aak --boot-behavior stay --grace-wait 7
A "$R" kernel kill aak >/dev/null || die kill-aak failed
A "$R" kernel set aak -- "$H/src/fsm-text" moved-arg >/dev/null || die set-aak failed
out=$(M --stop "$P/aak" "$N/aak2"); rc=$?
eq keys-move-exit 0 "$rc"
[ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
eq keys-move-args '["moved-arg"]' "$(entry "$KN" aak2 args)"
eq keys-move-boot '"stay"' "$(entry "$KN" aak2 boot_behavior)"
eq keys-move-grace 7 "$(entry "$KN" aak2 grace_wait)"
