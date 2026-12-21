#!/usr/bin/env bash
# pause.sh: ctl pause and ctl resume of proc (pause.md) on X = $AOS_OBJ: optional (exit 0 when ctl pause exits 2); both exit 0, the process remains while paused;
# resume at the end whatever happens. Exit 1: a rule broke.
fail() { echo "pause: $1" >&2; exit 1; }
x() { aos req "$AOS_OBJ" "$@"; }
x state >/dev/null 2>&1 || fail "probe: state does not exit 0"
x ctl pause >/dev/null 2>&1; rc=$?
[ $rc -eq 2 ] && exit 0
trap 'x ctl resume >/dev/null 2>&1' EXIT
trap 'exit 1' INT TERM
[ $rc -eq 0 ] || fail "ctl pause exits $rc"
x state >/dev/null 2>&1 || fail "paused: the process does not answer state"
x ctl resume >/dev/null 2>&1 || fail "ctl resume exits non-zero"
x state >/dev/null 2>&1 || fail "resumed: state does not answer"
exit 0
