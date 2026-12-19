# tgup-node.sh: tg-up node (the user node, the butler, the mail_copy hook) and tg-up env (the two non-secret lines of the env file).
# Sourced by tg-up; uses tgup-lib.sh.
do_node() {
  need_root
  [ -n "$SRC" ] && [ -d "$SRC" ] || bad "--butler-src <folder> is needed (made by butler-src)"
  SRC=$(realpath "$SRC")
  case "$CWD" in /*) [ -d "$CWD" ] || bad "--cwd $CWD is not a folder (make it first)"; CWD=$(realpath "$CWD") ;;
    *) bad "--cwd <absolute folder> is needed (a plain folder outside the tree, e.g. ~/aos/user)" ;; esac
  case "$CWD/" in "$(realpath "$ROOT")"/*) bad "--cwd $CWD is inside the tree $ROOT; give a folder outside it" ;; esac
  [ -x "$MC" ] || bad "mail_copy not found: $MC"
  local s up=1; s=$(status_of "$ROOT" user)          # up: the user answers requests (in a dry run: it did already)
  local ut; ut=$(field_of "$ROOT" user target)
  [ -z "$s" ] || same "$ut" "$AOS_HOME/src/human" \
    || die "user is there but made from $ut, not $AOS_HOME/src/human; tg-up does not replace it (look at it yourself)"
  case "$s" in
    running) say "user: running (kept)" ;;
    sleeping) run "$AOS" req "$ROOT" kernel wake user ;;
    stopped) run "$AOS" req "$ROOT" kernel start user ;;
    '') run "$AOS" req "$ROOT" kernel exec --name user "$AOS_HOME/src/human" ;;
    *) die "user: status $s" ;;
  esac
  [ "$DRY" = 1 ] && [ "$s" != running ] && up=0
  if [ $up = 1 ] && has_kernel; then say "user carries kernel (kept)"
  else run "$AOS" req "$U" ext add kernel; [ "$DRY" = 1 ] && up=0; fi
  local bs=; [ $up = 1 ] && bs=$(status_of "$U" "$NAME")
  local want=$CWD
  if [ -n "$bs" ]; then local t; t=$(field_of "$U" "$NAME" target)
    same "$t" "$SRC" || die "$NAME is there ($bs) but made from $t, not $SRC; tg-up does not replace it (kernel rm it yourself to start over)"
  fi
  case "$bs" in
    running) say "butler: running (kept)" ;;
    sleeping) run "$AOS" req "$U" kernel wake "$NAME" ;;
    stopped) run "$AOS" req "$U" kernel start "$NAME" ;;
    '') run "$AOS" req "$U" kernel exec --name "$NAME" --cwd "$CWD" "$SRC" ;;
    *) die "butler: status $bs" ;;
  esac
  if [ "$DRY" = 0 ] || [ "$bs" = running ]; then
    local now; now=$(q req "$B" cwd)
    if [ "$now" = "$want" ]; then say "butler cwd: $now"
    else run "$AOS" req "$B" cwd set "$want"; fi
  fi
  local h=; [ $up = 1 ] && h=$(hook_line)
  if [ -n "$h" ]; then say "hook: $h (kept)"
    [[ " $h " == *" $B "* ]] || say "warning: that hook copies to another butler, not $B; not changed (hook rm it to change)"
  else
    run "$MC" --mark-seen "$U"
    run "$AOS" req "$U" agent hook new_mail add --name mail_copy -- "$MC" "$B" butler-in
  fi
  [ "$DRY" = 1 ] && say "dry run: nothing was changed"
  return 0
}

do_env() {
  need_root
  local d; d=$(dirname "$ENVF")
  [ -d "$d" ] || bad "$d is not a folder"
  local k v want add=()
  for k in AOS_TG_FROM AOS_TG_TO; do
    want=$U; [ $k = AOS_TG_TO ] && want=$B
    if env_keys | grep -qx "$k"; then v=$(env_get $k)
      [ "$v" = "$want" ] && say "$k: already this tree's (kept)" || say "warning: $k is $v, not $want; left as it is (change it by hand)"
    else add+=("$k=$want"); fi
  done
  [ ${#add[@]} = 0 ] && { say "env file: nothing to add"; return 0; }
  if [ "$DRY" = 1 ]; then for k in "${add[@]}"; do say "would append to $ENVF: $k"; done; return 0; fi
  ( umask 077
    [ -s "$ENVF" ] && [ "$(tail -c1 "$ENVF" | od -An -c | tr -d ' ')" != '\n' ] && printf '\n' >> "$ENVF"
    printf '%s\n' "${add[@]}" >> "$ENVF" ) || die "could not write $ENVF"
  chmod 600 "$ENVF" || die "could not chmod 600 $ENVF"
  for k in "${add[@]}"; do say "appended to $ENVF: $k"; done
}
