# tgup-check.sh: tg-up check (what is on the tree, read only) and tg-up undo (prints the lines that take it off again).
# Sourced by tg-up; uses tgup-lib.sh.
where() {                                  # where <path>: "installed" when it resolves into $AOS_HOME, else where it leads
  local r h; r=$(realpath -m -- "$1"); h=$(realpath -m "$AOS_HOME")
  case "$r" in "$h"/*) say "installed ($r)" ;; *) say "NOT installed: $r (remake the butler source after a reinstall)" ;; esac
}
expected_tools() { { ls "$AOS_HOME/tool/base"; printf 'line_connect\nshell\n'; } | sort -u; }

do_check() {
  need_root
  say "root: $ROOT (running kernel)"
  local s; s=$(status_of "$ROOT" user)
  say "user: ${s:-not there} ($U)"
  if [ "$s" = running ]; then
    has_kernel && say "user carries kernel: yes" || say "user carries kernel: no"
    local bs; bs=$(has_kernel && status_of "$U" "$NAME")
    say "butler: ${bs:-not there} ($B)"
    if [ "$bs" = running ]; then
      say "butler source: $(field_of "$U" "$NAME" target)"
      say "butler cwd: $(q req "$B" cwd)"
      local miss; miss=$(comm -23 <(expected_tools) <(q req "$B" agent tools ls | awk '{print $1}' | sort -u) | tr '\n' ' ')
      say "butler tools: $(q req "$B" agent tools ls | wc -l)${miss:+; missing: $miss}"
      local n src; src=$(field_of "$U" "$NAME" target)
      for n in line_connect shell; do               # where the source's link leads (what to remake after a reinstall)
        [ -L "$src/agent/tools/$n" ] && say "  source tool $n: $(where "$src/agent/tools/$n")"
      done
      if [ "$(q req "$B" agent system)" = "$("$HERE/butler-src" --print-system --user "$U")" ]; then
        say "butler system: same as butler-system.md (filled for $U)"
      else say "butler system: differs from $HERE/butler-system.md (filled for $U)"; fi
    fi
    local h; h=$(hook_line); say "hook mail_copy on user: ${h:-not hung}"
    [ -f "$U/agent/mail_copy/copies.jsonl" ] && say "copies.jsonl: $(wc -l < "$U/agent/mail_copy/copies.jsonl") rows"
  fi
  if [ -f "$ENVF" ]; then
    say "env file: $ENVF (mode $(stat -c %a "$ENVF")); keys: $(env_keys | sort -u | tr '\n' ' ')"
    local k; for k in AOS_TG_FROM AOS_TG_TO; do
      local v; v=$(env_get $k); local want=$U; [ $k = AOS_TG_TO ] && want=$B
      [ -z "$v" ] && say "  $k: missing (tg-up env)" || { [ "$v" = "$want" ] && say "  $k: this tree's" || say "  $k: $v (not $want)"; }
    done
    env_keys | grep -qx AOS_TG_TOKEN || say "next: put AOS_TG_TOKEN=<bot token> into $ENVF by hand (mode 0600)"
    env_keys | grep -qx AOS_TG_CHAT || say "next: press Start in the bot on the phone, then run: $TG --env $ENVF setup"
  else say "env file: $ENVF not there (tg-up env makes it; the token goes in by hand)"; fi
  local ps; ps=$(status_of "$U" tg)
  say "tg proc: ${ps:-not there} ($P)"
  if [ -n "$ps" ]; then say "  target: $(field_of "$U" tg target)"; fi
  if [ "$ps" = running ]; then say "  state: $(q req "$P" state | head -n1); line: $(q req "$P" tg line)"
    say "  log: $(tail -n1 "$P/tg/log" 2>/dev/null)"; fi
  old_state; local p; p=$(old_pid) && say "out-of-tree serve: running (pid $p, on $OLD): stop it (tg-up stop), the proc takes over"
  [ -n "$p" ] || say "out-of-tree serve: not running"
  [ -n "$OLD" ] && [ -d "$OLD" ] && [ -n "$ps" ] \
    && say "old state folder $OLD still there (the proc copied it at its first start; remove it by hand when all is well)"
  return 0
}

do_undo() {
  need_root
  say "# to take the Telegram line off $ROOT, in this order (tg-up runs none of them; removing is the user's call):"
  say "$AOS req $U kernel rm --kill tg        # stops the bridge and deletes $P with its state"
  say "$AOS req $U agent hook new_mail rm mail_copy"
  say "$AOS req $U kernel rm --kill $NAME        # deletes the butler's folder, its mailbox and history"
  say "$AOS req $U ext rm kernel"
  say "$AOS req $ROOT kernel rm --kill user        # deletes the user node and its mailbox"
  say "# then take the AOS_TG_FROM and AOS_TG_TO lines out of $ENVF by hand"
  say "# the butler's cwd folder (the --cwd given to tg-up node) stays; it is not under the tree"
}
