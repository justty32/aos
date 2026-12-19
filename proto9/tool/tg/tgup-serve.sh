# tgup-serve.sh: tg-up serve (the tg proc under the user node, started by its kernel) and tg-up stop (that proc, and an out-of-tree tg serve still running).
# Sourced by tg-up; uses tgup-lib.sh. The proc reads ~/.config/aos/tg.env of the tree's HOME; its state is <user>/kernel/procs/tg/tg.
tg_src() {                                 # sets SRCT: --tg-src, else $AOS_HOME/src/tg, else the repo's proto9/src/tg
  SRCT=${TGSRC:-$AOS_HOME/src/tg}
  [ -n "$TGSRC" ] || [ -e "$SRCT/.exec" ] || SRCT=$(realpath -m "$HERE/../../src/tg")
  [ -e "$SRCT/.exec" ] || die "no tg source folder: $SRCT/.exec is not there" 2
}

do_serve() {
  need_root
  [ "$(status_of "$ROOT" user)" = running ] || die "the user node $U is not running (tg-up node first)" 2
  same "$ENVF" "$HOME/.config/aos/tg.env" || die "the proc reads $HOME/.config/aos/tg.env only (not $ENVF)" 2
  [ -r "$ENVF" ] || die "env file $ENVF not readable" 2
  old_state; local p; p=$(old_pid) && die "the out-of-tree tg serve (pid $p) still runs on $OLD; tg-up stop first" 2
  has_kernel || die "the user node does not carry kernel (tg-up node first)" 2
  tg_src
  local s t; s=$(status_of "$U" tg); t=$(field_of "$U" tg target)
  [ -z "$s" ] || same "$t" "$SRCT" || say "warning: tg is there from $t, not $SRCT; kept (kernel rm --kill tg deletes its state)"
  case "$s" in
    running) say "tg: running (kept); target $t" ;;
    sleeping) run "$AOS" req "$U" kernel wake tg ;;
    stopped) run "$AOS" req "$U" kernel start tg ;;
    '') run "$AOS" req "$U" kernel exec --name tg --log log "$SRCT" ;;
    *) die "tg: status $s" ;;
  esac
  [ "$DRY" = 1 ] || [ "$s" = running ] || say "tg: $(q req "$P" state | head -n1); log: $P/log, state: $P/tg"
}

do_stop() {
  if [ -n "$ROOT" ]; then need_root
    case "$(status_of "$U" tg)" in
      running) run "$AOS" req "$U" kernel kill tg ;;
      '') say "tg proc: not there" ;;
      *) say "tg proc: $(status_of "$U" tg) (nothing to stop)" ;;
    esac
  fi
  old_state
  [ -n "$OLD" ] || { say "out-of-tree serve: no --state and no AOS_TG_FROM in $ENVF; not looked for"; return 0; }
  local p; p=$(cat "$OLD/serve.pid" 2>/dev/null)
  [ -n "$p" ] || { say "out-of-tree serve: no pid file ($OLD/serve.pid); nothing stopped"; return 0; }
  ours "$p" || { say "out-of-tree serve: pid $p is not a running tg serve; nothing killed"; return 0; }
  [ "$DRY" = 1 ] && { say "would run: kill $p (tg serve on $OLD)"; return 0; }
  kill "$p"; local i; for i in $(seq 50); do ours "$p" || break; sleep 0.2; done
  ours "$p" && { say "out-of-tree serve: pid $p did not end in 10 s; sending KILL"; kill -9 "$p"; }
  rm -f "$OLD/serve.pid"; say "out-of-tree serve: stopped (pid $p)"
}
