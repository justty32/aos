# tgup-lib.sh: what tg-up's steps share: running a change or only printing it, asking a kernel what it runs, the env file's two non-secret keys, the old serve's pid.
# Sourced by tg-up after AOS, HERE, DRY, ROOT, NAME, ENVF, STATE are set.
q() { "$AOS" "$@" 2>&1; }                 # a read-only request: always runs
say() { printf '%s\n' "$*"; }
run() {                                    # a change: printed, and run unless --dry-run
  if [ "$DRY" = 1 ]; then say "would run: $*"; return 0; fi
  say "run: $*"; local out rc; out=$("$@" 2>&1); rc=$?; [ -n "$out" ] && printf '%s\n' "$out" | sed 's/^/  /'
  [ $rc = 0 ] || { say "error: tg-up: that step failed (exit $rc); stopped here"; exit 1; }
}
need_root() {                              # sets ROOT (real), U (the user), B (the butler), P (the tg proc)
  [ -n "$ROOT" ] || bad "--root <tree root> is needed"
  case "$ROOT" in /*) ;; *) bad "--root must be absolute (got $ROOT)" ;; esac
  ROOT=$(realpath -m "$ROOT"); U=$ROOT/kernel/procs/user; B=$U/kernel/procs/$NAME; P=$U/kernel/procs/tg
  [ -d "$ROOT/kernel" ] && [ "$(head -n1 "$ROOT/state" 2>/dev/null)" = running ] && q req "$ROOT" kernel ls >/dev/null \
    || bad "$ROOT is not a running kernel (no kernel/, state not running, or it does not answer kernel ls)"
}
field_of() {                               # field_of <kernel root> <id> <key> -> that key of its kernel ls -j line
  q req "$1" kernel ls -j | python3 -c 'import json,sys
for l in sys.stdin:
    try: d = json.loads(l)
    except ValueError: continue
    if d.get("id") == sys.argv[1]: print(d.get(sys.argv[2]) or ""); break' "$2" "$3"
}
status_of() { field_of "$1" "$2" status; }   # running|sleeping|stopped|"" (not listed)
has_kernel() { q req "$U" ext ls | grep -qx kernel; }
hook_line() { q req "$U" agent hook new_mail ls | grep -w mail_copy; }
same() { [ "$(realpath -m -- "$1")" = "$(realpath -m -- "$2")" ]; }   # two paths lead to the same place
env_keys() { [ -r "$ENVF" ] && sed -n 's/^[[:space:]]*\(export[[:space:]]\+\)\?\([A-Za-z_][A-Za-z0-9_]*\)=.*/\2/p' "$ENVF"; }
env_get() {                                # the value of one non-secret key (AOS_TG_FROM/TO only)
  case "$1" in AOS_TG_FROM|AOS_TG_TO) ;; *) return 1 ;; esac
  [ -r "$ENVF" ] && sed -n "s/^[[:space:]]*\(export[[:space:]]\+\)\?$1=//p" "$ENVF" | tail -n1 | sed "s/^[\"']//; s/[\"']\$//"
}
old_state() {                              # sets OLD: --state, else <AOS_TG_FROM>/tg (the out-of-tree serve's folder)
  OLD=$STATE; [ -n "$OLD" ] && return 0
  local f; f=$(env_get AOS_TG_FROM) || true
  [ -n "$f" ] && OLD=$f/tg
}
ours() {                                   # ours <pid>: alive and its command line is "... <a tg> ... serve ..."
  local p=$1 a seen=0
  [ -n "$p" ] && [ -r "/proc/$p/cmdline" ] || return 1
  while IFS= read -r -d '' a; do
    [ $seen = 1 ] && [ "$a" = serve ] && return 0
    case "$(basename -- "$a")" in tg|aos-tg) seen=1 ;; esac
  done 2>/dev/null < "/proc/$p/cmdline"
  return 1
}
old_pid() { old_state; [ -n "$OLD" ] || return 1; local p; p=$(cat "$OLD/serve.pid" 2>/dev/null); ours "$p" && echo "$p"; }
