#!/usr/bin/env bash
# p-term-all.sh checks that procs ended by the same SIGTERM as their kernel wake at the next boot, and those someone ended alone do not.
# Tree: r / plain, trap (exits 0 on TERM), nk (kernel) / in, ag (agent, ext kernel) / in, and alone, down, late, near, tired, killed.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init term-all "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r; NK=$R/kernel/procs/nk; AG=$R/kernel/procs/ag
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
row() {   # row KERNEL ID KEY: a value of the proc's row in ls -j ("-": no such key)
  timeout 30 aos req "$1" kernel ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]: print(d.get(sys.argv[2], "-"))' "$2" "$3"; }
is() { [ "$(row "$1" "$2" status)" = "$3" ]; }
call() { OUT=$(timeout 30 aos req "$@" 2>&1) || die "$*" "$OUT"; }
boot() { out=$(aos-boot "$R" 2>&1) || die "boot-$1" "$out"; }
mine() {   # mine PID: a process of this root, or give up
  [[ $1 =~ ^[1-9][0-9]*$ ]] && [ "$1" -gt 1 ] && cat "/proc/$1/cmdline" "/proc/$1/environ" | tr '\0' '\n' | grep -Fq -- "$R" || die not-ours "pid [$1]"; }
pid() { local p; p=$(row "$1" "$2" pid); mine "$p"; echo "$p"; }
kpid() { local p; p=$(cat "$R/kernel/pid"); tr '\0' '\n' <"/proc/$p/cmdline" | grep -Fxq -- "$R" && echo "$p"; }
gone() { local p; for p; do while kill -0 "$p" 2>/dev/null && [ "$(awk '{print $3}' "/proc/$p/stat" 2>/dev/null)" != Z ]; do sleep 0.1; done; done; }
ended() { timeout 30 bash -c "$(declare -f gone); gone \"\$@\"" x "$@" || die still-alive "$*"; }

printf '#!/bin/sh\nexec sleep 1000\n' >"$W/plain"
printf '#!/bin/bash\ntrap "exit 0" TERM\necho y >"$AOS_PROC_SELF/ready"\nwhile :; do sleep 0.1; done\n' >"$W/trap"
chmod +x "$W/plain" "$W/trap"
boot 0
call "$R" kernel exec --name plain "$W/plain"
call "$R" kernel exec --name trap "$W/trap"
call "$R" kernel exec --name nk "$H/src/kernel"
upto 20 test -S "$NK/kernel/.sock" || die nk-up "$(ls -la "$NK")"
call "$NK" kernel exec --name in "$W/plain"
call "$R" kernel exec --name ag --cwd "$W/work" "$H/src/fsm-text"
upto 20 timeout 5 aos req "$AG" agent status || die ag-up "$(row "$R" ag status)"
call "$AG" ext add kernel
call "$AG" kernel exec --name in "$W/plain"
all() { echo "$(row "$R" plain status) $(row "$R" trap status) $(row "$R" nk status) $(row "$NK" in status) $(row "$R" ag status) $(row "$AG" in status)"; }
UP='running running running running running running'

for order in procs-first kernel-first; do
  upto 10 test -f "$R/kernel/procs/trap/ready" || die "trap-ready-$order" "$(all)"
  p=(); for x in "$R plain" "$R trap" "$R nk" "$NK in" "$R ag" "$AG in"; do v=$(pid $x) || die "pid-$x" "$v"; p+=("$v"); done
  kp=$(kpid) || die kernel-pid "$R"; mine "$kp"
  rm -f "$R/kernel/procs/trap/ready"
  if [ $order = procs-first ]; then kill -TERM "${p[@]}" "$kp"; else kill -TERM "$kp" "${p[@]}"; fi
  ended "$kp" "${p[@]}"
  boot "$order"
  upto 30 is "$AG" in running
  eq "all-wake-$order" "$UP" "$(all)"
done

# one someone ended alone, well before the kernel was told: stopped. One ended just before it: woken. A kill: stopped.
for n in alone down near killed; do call "$R" kernel exec --name $n "$W/plain"; done
printf '{"restart_tries": 0}\n' >"$R/kernel/conf.json"
call "$R" kernel exec --name tired --end-behavior on-failure "$W/plain"
p=$(pid "$R" alone) || die pid-alone "$p"; kill -TERM "$p"; sleep 2
kp=$(kpid) || die kernel-pid "$R"; mine "$kp"
call "$R" kernel kill killed
n=$(pid "$R" near) || die pid-near "$n"; t=$(pid "$R" tired) || die pid-tired "$t"
kill -TERM "$n" "$t"; sleep 0.3
eq near-was-seen-ending 'stopped self stopped' "$(row "$R" near status) $(row "$R" near by) $(row "$R" tired status)"
kill -TERM "$kp"; ended "$kp"
boot alone
upto 20 is "$R" near running
eq ended-alone-stays-stopped 'stopped self' "$(row "$R" alone status) $(row "$R" alone by)"
eq ended-just-before-wakes running "$(row "$R" near status)"
eq killed-stays-stopped 'stopped kill' "$(row "$R" killed status) $(row "$R" killed by)"
eq tries-used-up-stays-stopped 'stopped 0' "$(row "$R" tired status) $(row "$R" tired gave_up)"

p=$(pid "$R" down) || die pid-down "$p"; kill -TERM "$p"; sleep 2
out=$(aos-shutdown "$R" 2>&1) || die down "$out"
boot down
eq ended-alone-then-shutdown-stopped 'stopped self' "$(row "$R" down status) $(row "$R" down by)"
finish
