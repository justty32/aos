#!/usr/bin/env bash
# kernel-race.sh: harness kernel-race: kill racing start on one proc, a kill in flight when the kernel stops, and a proc id that cannot be help.
# Boots a root of its own at <work>/r; every process a target starts writes its pid to its root's "pids", and all are killed at the end.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init kernel-race "$1" "$2"
rm -rf "$W"; mkdir -p "$W/t/help"
R=$W/r
cleanup() {   # then any target process still alive (checked to be ours: sleep 300 or the stubborn loop)
  aos-shutdown "$R" >/dev/null 2>&1
  for p in $(cat "$R"/kernel/procs/*/pids 2>/dev/null); do
    case "$(ps -o args= -p "$p" 2>/dev/null)" in "sleep 300"|*"$W/t/"*) kill -9 "$p" 2>/dev/null;; esac
  done
}
trap cleanup EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
# slow: never opens .sock, dies at once on SIGTERM; stubborn: takes 3 s to stop after SIGTERM
printf '#!/bin/sh\necho $$ >> "$AOS_PROC_SELF/pids"\nexec sleep 300\n' > "$W/t/slow"
printf '#!/bin/bash\necho $$ >> "$AOS_PROC_SELF/pids"\ntrap "sleep 3; exit 0" TERM\nwhile :; do sleep 0.2; done\n' > "$W/t/stubborn"
cp "$W/t/slow" "$W/t/help/.exec"
chmod +x "$W/t/slow" "$W/t/stubborn" "$W/t/help/.exec"
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")

# (a) kill || start ("kill", "start" in aos-spec/proc/kernel): never a live process the registry calls stopped, never two
out=$(aos req "$R" kernel exec --name r1 "$W/t/slow" 2>&1) || die exec-r1 "$out"
res=$(python3 "$HERE/kernel-race.py" "$H" "$R" r1 4 0.0005 2>&1)
bad=$(printf '%s\n' "$res" | grep -Ev 'status=running live=1$|status=stopped live=0$')
chk kill-start-race '^$' "$bad"
chk kill-start-race-tries '^4$' "$(printf '%s\n' "$res" | grep -c '^try ')"

# (b) a kill in flight when the kernel stops is recorded stopped, not sleeping ("After kill, it records stopped" in kernel/main-restart)
out=$(aos req "$R" kernel exec --name m1 "$W/t/stubborn" 2>&1) || die exec-m1 "$out"
sleep 0.3
( aos req "$R" kernel kill m1 >"$W/kill.out" 2>&1; echo "rc=$?" >>"$W/kill.out" ) &
kp=$!
sleep 0.5
aos req "$R" ctl stop >/dev/null 2>&1
wait $kp
for i in $(seq 100); do [ -S "$R/.sock" ] || break; sleep 0.1; done
sleep 0.5
st=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["m1"]["status"])' "$R/kernel/registry.json" 2>&1)
chk kill-at-stop-saved-stopped '^stopped$' "$st"
chk kill-at-stop-answered 'rc=0' "$(cat "$W/kill.out")"
out=$(aos-boot "$R" 2>&1) || die reboot "$out"
chk kill-at-stop-not-woken "^m1	stopped	" "$(aos req "$R" kernel ls -l 2>&1 | grep '^m1	')"

# (c) a proc id cannot be help ("A user-chosen name used as a level cannot be help" in aos-spec/base/call-help)
out=$(aos req "$R" kernel exec "$W/t/help" 2>&1); rc=$?
chk basename-help-rc '^0$' "$rc"
chk basename-help-id '^help-2$' "$out"
out=$(aos req "$R" kernel exec --name help "$W/t/slow" 2>&1); rc=$?
chk name-help-refused-rc '^1$' "$rc"
chk name-help-nothing-started '^$' "$(aos req "$R" kernel ls 2>&1 | grep -x help)"
# (d) a stop asked while the kernel wakes its sleeping procs at start: it stops waking, the rest stay sleeping (aos-spec/proc/main: once stopping, no new calls)
for n in 1 2 3 4 5 6 7 8; do aos req "$R" kernel exec --name w$n "$W/t/slow" >/dev/null 2>&1; done
aos-shutdown "$R" >/dev/null 2>&1
out=$(aos-boot "$R" 2>&1) || die boot-w "$out"
t0=$(date +%s%N); aos req "$R" ctl stop >/dev/null 2>&1
for i in $(seq 400); do [ -e "$R/state" ] || break; sleep 0.05; done      # it drops K/state as it ends
ms=$(( ($(date +%s%N) - t0) / 1000000 ))
chk wake-stop-quick '^yes$' "$([ "$ms" -lt 4000 ] && echo yes || echo "took $ms ms")"
left=$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(sum(1 for k,v in d.items() if k.startswith("w") and v["status"]=="sleeping"))' "$R/kernel/registry.json" 2>&1)
chk wake-stop-rest-sleeping '^[1-8]$' "$left"
finish
