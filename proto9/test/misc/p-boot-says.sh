#!/usr/bin/env bash
# p-boot-says.sh checks what aos-boot says after "up:": the procs that did not wake, and the processes of an earlier run that are no proc's.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init boot-says "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/a" "$W/b" "$W/c" "$W/work"
R=$W/r; PD=$R/kernel/procs; K=$PD/k2; stray=
# kills only what was started here: the pid it keeps must hold this run's folder in its cmdline or environ
ours() { [[ $1 =~ ^[0-9]+$ ]] && [ "$1" -gt 1 ] && cat "/proc/$1/cmdline" "/proc/$1/environ" 2>/dev/null | tr '\0' '\n' | grep -qF -- "$R"; }
trap 'ours "$stray" && kill "$stray"; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
must() { local o; o=$("$@" 2>&1) || die "setup: $*" "$o"; }
ms() { date +%s%3N; }
row() { timeout 30 aos req "$1" kernel ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]: print(d.get(sys.argv[2], "-"))' "$2" "$3"; }      # row KERNEL ID KEY
running() { [ "$(row "$1" "$2" status)" = running ]; }
boot() { t0=$(ms); OUT=$(timeout 60 aos-boot "$R" 2>&1); RC=$?; took=$(($(ms) - t0)); REST=$(grep -v '^aos-boot: up: ' <<<"$OUT"); }
down() { must aos-shutdown "$R"; }
# each probe keeps one child: bash hands it its env sorted, AOS_KERNEL before AOS_PROC_SELF
for d in a b c; do printf '#!/bin/bash\nsleep 300 & s=$!\ntrap "kill $s; exit 0" TERM\nwhile :; do sleep 0.1; done\n' >"$W/$d/.exec"; chmod +x "$W/$d/.exec"; done

boot; [ "$RC" = 0 ] || die first-boot "$OUT"
must aos req "$R" kernel exec --name p "$W/a"
must aos req "$R" kernel exec --name k2 --cwd "$W/work" "$H/src/kernel"
upto 10 aos req "$K" state
must aos req "$K" kernel exec --name q "$W/b"
must aos req "$R" kernel exec --name s --boot-behavior stay "$W/c"
down
boot; eq nothing-wrong '0 ' "$RC $REST"
eq nothing-wrong-is-quick quick "$([ "$took" -lt 2500 ] && echo quick || echo "${took}ms")"

# targets moved away: each proc is named with its path and why, the one under the sub-kernel too
down; mv "$W/a" "$W/a.away"; mv "$W/b" "$W/b.away"
boot; eq gone-exit 0 "$RC"
eq gone-top 1 "$(grep -c "^aos-boot: note: did not wake: $PD/p: .*$W/a" <<<"$REST")"
eq gone-nested 1 "$(grep -c "^aos-boot: note: did not wake: $K/kernel/procs/q: .*$W/b" <<<"$REST")"
eq gone-nothing-else 2 "$(grep -c '' <<<"$REST")"
down; mv "$W/a.away" "$W/a"; mv "$W/b.away" "$W/b"
boot; eq put-back-says-nothing '0 ' "$RC $REST"

# kill -9 of the top kernel only: everything is taken back, nothing is called left over
upto 10 running "$R" p; upto 10 running "$K" q
pids="$(row "$R" p pid) $(row "$R" k2 pid) $(row "$K" q pid)"
kp=$(cat "$R/kernel/pid" 2>/dev/null)
ours "$kp" || die cut-pid "kernel pid [$kp]"
kill -9 "$kp"; upto 10 sh -c '! kill -0 "$1" 2>/dev/null' x "$kp"
boot; eq taken-back-says-nothing '0 ' "$RC $REST"
eq taken-back-same-pids "$pids" "$(row "$R" p pid) $(row "$R" k2 pid) $(row "$K" q pid)"

# a real leftover: a process of a proc no registry knows
down
AOS_PROC_SELF=$PD/gone sleep 100 >/dev/null 2>&1 & stray=$!
boot; eq leftover "0 aos-boot: note: still alive from an earlier run, and no proc of this one: $stray" "$RC $REST"
ours "$stray" && kill "$stray" && stray=
finish
