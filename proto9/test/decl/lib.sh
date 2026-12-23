#!/usr/bin/env bash
# lib.sh: the helpers every harness sources (init, t = one exact-output check, finish; counters).
# Source it, then call `init <harness name> <home> <work>`. The runner has already cleared AOS_* and put the home's bin first on PATH.
export DECL_CHECK="$(dirname "$(realpath "${BASH_SOURCE[0]}")")/checker/decl-check"
pass=0; fail=0
init() {   # init NAME HOME WORK: sets NAME H W (the work folder)
  NAME=$1; H=$2; W=$3
  exec </dev/null      # "aos req" hands its stdin on: one that never ends (a socket, from an agent's background shell) would hang the harness
  case "$W" in "$HOME/aos/scratch/"*) ;; *) echo "$NAME: $W is not under ~/aos/scratch/" >&2; exit 2;; esac
}
# t NAME RC STDOUT STDERR CMD...: STDOUT and STDERR without their last newline ('' for empty)
t() {
  local name=$1 rc=$2 out=$3 err=$4; shift 4
  local got_out got_err got_rc
  got_out=$("$@" 2>"$W/.err"; echo "rc=$?")
  got_rc=${got_out##*rc=}; got_out=${got_out%rc=*}; got_out=${got_out%$'\n'}; got_err=$(cat "$W/.err")
  if [ "$got_rc" = "$rc" ] && [ "$got_out" = "$out" ] && [ "$got_err" = "$err" ]; then
    pass=$((pass+1)); echo "PASS $name"
  else
    fail=$((fail+1)); echo "FAIL $name"
    printf '  want rc=%s\n%s\n  ---\n%s\n  got rc=%s\n%s\n  ---\n%s\n' "$rc" "$out" "$err" "$got_rc" "$got_out" "$got_err" | sed 's/^/  | /'
  fi
}
finish() { echo "$NAME: $pass pass, $fail fail"; [ "$fail" = 0 ]; }
