#!/usr/bin/env bash
# cwd.sh: cwd and cwd set of proc (cwd.md) on X = $AOS_OBJ: sets a real folder, reads it back, refused paths change nothing; puts the old cwd back.
# Exit 0 passes (also when X has no cwd: optional); 1 a rule broke.
fail() { echo "cwd: $1" >&2; exit 1; }
x() { aos req "$AOS_OBJ" "$@"; }
x state >/dev/null 2>&1 || fail "probe: state does not exit 0"
orig=$(x cwd); rc=$?
[ $rc -eq 2 ] && exit 0
[ $rc -eq 0 ] || fail "cwd exits $rc"
case $orig in /*) ;; *) fail "cwd is not an absolute path: $orig";; esac
d=$(mktemp -d) || fail mktemp; d=$(realpath "$d")
trap 'x cwd set "$orig" >/dev/null 2>&1; rm -rf "$d"' EXIT
trap 'exit 1' INT TERM
o=$(x cwd set "$d"); rc=$?
[ $rc -eq 0 ] || fail "cwd set of a real folder exits $rc"
[ -z "$o" ] || fail "cwd set prints something on success: $o"
[ "$(realpath "$(x cwd)")" = "$d" ] || fail "cwd is not the folder just set"
for p in ./no-such-rel-dir "$d/no-such-dir" "$AOS_OBJ/state"; do
  o=$(x cwd set "$p"); rc=$?
  { [ $rc -ne 0 ] && [ -n "$o" ]; } || fail "cwd set $p: exit $rc, stdout '$o' (want non-zero and a reason)"
  [ "$(realpath "$(x cwd)")" = "$d" ] || fail "cwd set $p was refused but changed the cwd"
done
x cwd set "$orig" >/dev/null || fail "cwd set back to $orig failed"
exit 0
