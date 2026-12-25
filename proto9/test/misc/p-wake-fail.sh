#!/usr/bin/env bash
# p-wake-fail.sh checks that a proc whose target or cwd is not there when its kernel wakes it stays sleeping, with the reason in ls -j.
# One root at <work>/r; each probe is its own copy of a small script.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init wake-fail "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/dir"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
k() { timeout 30 aos req "$R" kernel "$@"; }
call() { OUT=$(k "$@" 2>&1); RC=$?; }
row() {   # row ID KEY: a value of the proc's row in ls -j ("-": no such key)
  k ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]: print(d.get(sys.argv[2], "-"))' "$1" "$2"; }
names() { row "$1" unwoken | grep -Fc -- "$2"; }      # 1: the reason names that path
down() { out=$(aos-shutdown "$R" 2>&1) || die "down-$1" "$out"; }
boot() { out=$(aos-boot "$R" 2>&1) || die "boot-$1" "$out"; sleep 5; }      # it wakes them after it answers, 0.8 s each
states() { echo "$(row gone status) $(row nox status) $(row cwd status) $(row good status)"; }

for n in gone nox cwd good off; do
  printf '#!/bin/sh\nexec sleep 300\n' >"$W/t-$n"; chmod +x "$W/t-$n"
done
boot 0
for n in gone nox good off; do call exec --name $n "$W/t-$n"; [ "$RC" = 0 ] || die "exec-$n" "$OUT"; done
call exec --name cwd --cwd "$W/dir" "$W/t-cwd"; [ "$RC" = 0 ] || die exec-cwd "$OUT"
call kill off; [ "$RC" = 0 ] || die kill-off "$OUT"
down 1
mv "$W/t-gone" "$W/gone.away"; mv "$W/t-off" "$W/off.away"; chmod -x "$W/t-nox"; mv "$W/dir" "$W/dir.away"
boot 1
eq broken-left-sleeping 'sleeping sleeping sleeping running' "$(states)"
eq unwoken-names-target 1 "$(names gone "$W/t-gone")"
eq unwoken-names-not-executable 1 "$(names nox "$W/t-nox")"
eq unwoken-names-cwd 1 "$(names cwd "$W/dir")"
eq good-has-no-unwoken - "$(row good unwoken)"
for n in gone nox cwd; do
  call wake $n
  eq "wake-fails-$n" '1 sleeping' "$RC $(row $n status)"
done
since=$(row off since)
call start off
eq stopped-start-fails-stays '1 stopped -' "$RC $(row off status) $(row off unwoken)"
eq stopped-since-untouched "$since" "$(row off since)"
down 2
boot 2
eq still-broken-still-sleeping 'sleeping sleeping sleeping running' "$(states)"
eq still-says-why 1 "$(names gone "$W/t-gone")"

mv "$W/gone.away" "$W/t-gone"
call wake gone
eq wake-by-hand-after-mending '0 running -' "$RC $(row gone status) $(row gone unwoken)"
down 3
chmod +x "$W/t-nox"; mv "$W/dir.away" "$W/dir"
boot 3
eq mended-all-running 'running running running running' "$(states)"
eq mended-no-unwoken '- - - -' "$(row gone unwoken) $(row nox unwoken) $(row cwd unwoken) $(row good unwoken)"
eq killed-stays-stopped stopped "$(row off status)"
finish
