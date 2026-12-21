#!/bin/sh
# cmd-shell.sh: runs the two shell checks of base/cmd (cmd-shell-enter.py, cmd-shell-words.py) at the same time and exits 0 only when both do.
# Usage: cmd-shell.sh (from the checker: AOS_OBJ, AOS_SPEC; AOS_SPEC is the base/cmd folder). Exit 0: both hold; 1: one failed (its line is on stderr). Needs python3 on PATH.
exec </dev/null
T=${AOS_SPEC:?}/test
python3 -B "$T/cmd-shell-enter.py" "$AOS_OBJ" & p1=$!
python3 -B "$T/cmd-shell-words.py" "$AOS_OBJ" & p2=$!
trap 'kill $p1 $p2 2>/dev/null; wait; exit 1' TERM INT
wait $p1; r1=$?; wait $p2; r2=$?
[ "$r1" -eq 0 ] && [ "$r2" -eq 0 ] || exit 1
