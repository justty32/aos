#!/bin/bash
# tests/run.sh: the one entry for this prototype's tests. usage: tests/run.sh [static|real]  (no argument = both); exit 0 only if every check passed.
# static: tests/static.sh, no kernel needed. real: tests/real.py, starts a real kernel from ../kernel-first-1204 (needs a writable cgroup v2;
# run it inside its own scope, e.g. systemd-run --user --scope --unit=<name> tests/run.sh real).
for v in $(env | sed -n 's/^\(AOS_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
D=$(cd "$(dirname "$0")" && pwd) || exit 2
what=${1:-all}
case $what in static|real|all) ;; *) echo "usage: tests/run.sh [static|real]" >&2; exit 2 ;; esac
r=0
if [ "$what" != real ]; then echo "=== static (tests/static.sh)"; "$D/static.sh" || r=1; fi
if [ "$what" != static ]; then echo; echo "=== real kernel (tests/real.py)"; python3 "$D/real.py" || r=1; fi
echo; [ "$r" = 0 ] && echo "all passed" || echo "SOME FAILED"
exit $r
