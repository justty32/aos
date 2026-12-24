#!/usr/bin/env bash
# p-proc-boot.sh checks `kernel exec|setenv --boot-behavior wake|stay|always` over a kernel stop and boot, and --grace-wait at a kill.
# One root at <work>/r; the probes are small bash programs.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init proc-boot "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/probe" "$W/deaf" "$W/slow"
R=$W/r; PD=$R/kernel/procs
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
k() { timeout 30 aos req "$R" kernel "$@"; }
call() { OUT=$(k "$@" 2>&1); RC=$?; }
row() {   # row ID KEY: a value of the proc's row in ls -j ("-": no such key)
  k ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]:
        v = d.get(sys.argv[2], "-"); print(v if isinstance(v, str) else json.dumps(v))' "$1" "$2"; }
is() { [ "$(row "$1" status)" = "$2" ]; }
ms() { date +%s%3N; }
mk() {   # mk DIR BODY: DIR/.exec writes P/ready once BODY (its TERM trap) is set, then waits
  printf '#!/bin/bash\n%s\necho y >"$AOS_PROC_SELF/ready"\nwhile :; do sleep 0.1; done\n' "$2" >"$1/.exec"; chmod +x "$1/.exec"
}
mk "$W/probe" "trap 'exit 0' TERM"
mk "$W/deaf" "trap '' TERM"
mk "$W/slow" "trap 'sleep 6; echo y >\"\$AOS_PROC_SELF/bye\"; exit 0' TERM"
reboot() {   # reboot NAME: shut down, forget the ready files, boot
  out=$(aos-shutdown "$R" 2>&1) || die "down-$1" "$out"
  rm -f "$PD"/*/ready
  out=$(aos-boot "$R" 2>&1) || die "boot-$1" "$out"
}

out=$(aos-boot "$R" 2>&1) || die boot "$out"
call exec --name d "$W/probe"; [ "$RC" = 0 ] || die exec-d "$OUT"
call exec --name s --boot-behavior stay "$W/probe"; eq exec-boot-stay '0 s' "$RC $OUT"
call exec --name a --boot-behavior always "$W/probe"; eq exec-boot-always '0 a' "$RC $OUT"
upto 10 test -f "$PD/a/ready"
call kill a
eq boot-in-ls '- stay always' "$(row d boot_behavior) $(row s boot_behavior) $(row a boot_behavior)"

reboot 1
upto 20 is d running; upto 20 is a running
eq default-woken running "$(row d status)"
eq always-started-though-killed running "$(row a status)"
eq stay-left-sleeping 'sleeping none' "$(row s status) $([ -e "$PD/s/ready" ] && echo ran || echo none)"
call start s; eq stay-can-be-started '0 running' "$RC $(row s status)"
upto 10 test -f "$PD/s/ready"

# setenv --boot-behavior wake: asleep, it wakes at the next boot again
call sleep s; call setenv s --boot-behavior wake
eq set-boot-wake '0 - sleeping' "$RC $(row s boot_behavior) $(row s status)"
reboot 2
upto 20 is s running; eq woken-after-set running "$(row s status)"

# cut off (kill -9 of the kernel and the proc): --boot-behavior stay is written down as sleeping, not only held in memory
call setenv d --boot-behavior stay; eq set-running-refused 1 "$RC"
call sleep d; call setenv d --boot-behavior stay; call start d; upto 10 is d running
kp=$(cat "$R/kernel/pid" 2>/dev/null); dp=$(row d pid)
[ -n "$kp" ] && [ "$dp" -gt 1 ] 2>/dev/null || die cut-pids "kernel [$kp] proc [$dp]"
kill -9 "$kp" "$dp"; upto 10 sh -c '! kill -0 "$1" 2>/dev/null && ! kill -0 "$2" 2>/dev/null' x "$kp" "$dp"
rm -f "$PD"/*/ready; out=$(aos-boot "$R" 2>&1) || die boot-cut "$out"
eq cut-stay-sleeping sleeping "$(row d status)"
eq cut-stay-in-the-file sleeping "$(python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["d"]["status"])' "$R/kernel/registry.json")"

# --grace-wait: less than the default 5 s, and more
call exec --name deaf --grace-wait 1 "$W/deaf"; eq exec-grace-wait '0 deaf' "$RC $OUT"
upto 10 test -f "$PD/deaf/ready"
eq grace-wait-in-ls 1 "$(row deaf grace_wait)"
t0=$(ms); call kill deaf; took=$(($(ms) - t0))
eq short-wait-kills-soon '0 soon SIGKILL' "$RC $([ "$took" -lt 4000 ] && echo soon || echo "${took}ms") $(row deaf exit)"
call exec --name slow --grace-wait 8 "$W/slow"; [ "$RC" = 0 ] || die exec-slow "$OUT"
upto 10 test -f "$PD/slow/ready"
eq long-wait-in-ls 8 "$(row slow grace_wait)"
call kill slow
eq long-wait-lets-it-end '0 bye 0' "$RC $([ -f "$PD/slow/bye" ] && echo bye || echo none) $(row slow exit)"

# setenv takes it away again
call setenv slow --grace-wait ''; eq set-grace-wait-off '0 -' "$RC $(row slow grace_wait)"

# bad values
ids=$(k ls)
call exec --grace-wait x "$W/probe"; eq grace-wait-word '2 1' "$RC $(printf '%s\n' "$OUT" | grep -c -- '--grace-wait x: it takes whole seconds')"
call exec --grace-wait -1 "$W/probe"; eq grace-wait-negative '2 1' "$RC $(printf '%s\n' "$OUT" | grep -c -- '--grace-wait -1: it takes whole seconds')"
call exec --boot always "$W/probe"; eq old-boot-refused 2 "$RC"
call exec --stop-wait 3 "$W/probe"; eq old-stop-wait-refused 2 "$RC"
call set slow --log x; eq old-set-refused 2 "$RC"
call rm --keep "$W/moved" slow; eq old-keep-refused 2 "$RC"
eq bad-values-started-nothing "$ids" "$(k ls)"
finish
