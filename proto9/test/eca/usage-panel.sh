#!/usr/bin/env bash
# usage-panel.sh: harness eca-usage-panel: eca quota on a fake screen waits for the /usage panel to settle, says when it is not complete, and names Claude Code's dialogs (no kernel).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-usage-panel "$1" "$2"
export PYTHONPATH="$H/lib/base:$H/lib/agent/eca"
out=$(timeout 100 python3 "$HERE/usage-panel.py" 2>&1); rc=$?
printf '%s\n' "$out"
pass=$(printf '%s\n' "$out" | grep -c '^PASS '); fail=$(printf '%s\n' "$out" | grep -c '^FAIL ')
[ $rc = 0 ] || { fail=$((fail+1)); echo "FAIL usage-panel.py exited $rc"; }
finish
