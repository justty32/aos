#!/usr/bin/env bash
# p-end-taken.sh checks kernel `--end-behavior` on a proc a restarted kernel took back alive after a cut-off:
#   the live one taken back is left running and not started again just for being adopted; once it then dies unclean
#   (its exit is unknown, so a failure) it is started again by --end-behavior on-failure, with the restart budget;
#   a sibling that died while the kernel was down (process gone) is recorded sleeping and, with --boot-behavior stay,
#   is not started. "exec --end-behavior" and "When the kernel stops and starts again" in aos-spec/proc/kernel.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init end-taken "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
case "$W" in "$HOME/aos/scratch/"?*) ;; *) echo 'end-taken: work must be below ~/aos/scratch/' >&2; exit 1;; esac
rm -rf "$W"; mkdir -p "$W"
R=$W/r; K1=$R/kernel/procs/k1; PE=$K1/kernel/procs/e; PG=$K1/kernel/procs/g
EPID= GPID=
on_root() {   # on_root PID DIR: pid is alive and its env names DIR as its root
  [[ $1 =~ ^[1-9][0-9]*$ ]] &&
    tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "AOS_PROC_SELF=$2"
}
cleanup() {
  local pid
  for pid in $(cat "$PE/runs" 2>/dev/null) $EPID; do on_root "$pid" "$PE" && kill -9 "$pid" 2>/dev/null; done
  for pid in $(cat "$PG/runs" 2>/dev/null) $GPID; do on_root "$pid" "$PG" && kill -9 "$pid" 2>/dev/null; done
  aos-shutdown "$R" >/dev/null 2>&1
}
trap cleanup EXIT
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
bad_setup() {
  fail=$((fail+1)); echo "FAIL $1"; sed 's/^/  | /' "$W/setup"
  tail -n 15 "$K1/log.txt" 2>/dev/null | sed 's/^/  | k1log: /'; finish; exit 1
}
wait_for() { local end=$((SECONDS+15)); until "$@"; do (( SECONDS < end )) || return 1; sleep 0.1; done; }
row() {   # row ID KEY...: those values of the proc's row in k1's ls -j ("-" for an absent key)
  timeout 5 aos req "$K1" kernel ls -j | python3 -I -c 'import json, sys
for line in sys.stdin:
    r = json.loads(line)
    if r["id"] == sys.argv[1]: print(*(r.get(k, "-") for k in sys.argv[2:]))' "$@"; }
col4() { timeout 5 aos req "$K1" kernel ls -l | awk -F'\t' -v id="$1" '$1 == id {print $4; exit}'; }      # the fourth column of ID's ls -l line
rstatus() { aos req "$R" kernel ls -l | awk -F'\t' -v id="$1" '$1 == id {print $2}'; }
k1stopped() { [[ "$(rstatus k1)" = stopped ]]; }
estatus() { [[ "$(row "$1" status)" = "$2" ]]; }
eruns() { [[ "$(grep -c '' "$PE/runs" 2>/dev/null)" = "$1" ]]; }
up2() { estatus e running && eruns 2; }
cut_k1() {
  local pid
  pid=$(cat "$K1/kernel/pid" 2>"$W/setup") && on_root "$pid" "$K1" || bad_setup k1-pid
  kill -9 "$pid" >"$W/setup" 2>&1 || bad_setup cut-k1
  wait_for k1stopped || bad_setup k1-stopped
}
start_k1() {
  aos req "$R" kernel start k1 >"$W/setup" 2>&1 || bad_setup start-k1
  wait_for test -S "$K1/kernel/.sock" || bad_setup k1-socket-again
}

# A probe that stays up (survives its kernel being cut off, as a non-shut-in proc does) and records each run's pid.
# It exec's sleep so the run is one childless process: a SIGKILL of it leaves nothing alive on its root, so a restart
# is not held back by "others still alive on the instance" (which is a separate rule, tested elsewhere).
cat >"$W/probe" <<'SH'
#!/bin/bash
P=$AOS_PROC_SELF
echo $$ >>"$P/runs"
echo y >"$P/ready"
exec sleep 2147483647
SH
chmod +x "$W/probe"

aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name k1 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k1
wait_for test -S "$K1/kernel/.sock" || bad_setup k1-socket
printf '{"restart_tries": 3, "restart_window": 600, "restart_waits": [0.2]}\n' >"$K1/kernel/conf.json"

for id in e g; do
  aos req "$K1" kernel exec --name "$id" --end-behavior on-failure --boot-behavior stay "$W/probe" >"$W/setup" 2>&1 || bad_setup "exec-$id"
done
wait_for test -f "$PE/ready" || bad_setup e-ready
wait_for test -f "$PG/ready" || bad_setup g-ready
EPID=$(row e pid); GPID=$(row g pid)
on_root "$EPID" "$PE" && on_root "$GPID" "$PG" || bad_setup probe-pids
ESINCE=$(row e since)

# Cut the kernel off (kill -9), leaving both probes alive; while it is down, kill g so its process is gone.
cut_k1
on_root "$EPID" "$PE" || bad_setup e-survived-cut
on_root "$GPID" "$PG" && kill -9 "$GPID" >"$W/setup" 2>&1 || bad_setup kill-g-while-down
sleep 0.5      # let init reap the killed g so load() cannot take it back

start_k1
chk e-taken-back-logged 'e was running .*taken back as running' "$(tail -n 20 "$K1/log.txt")"

# The live one taken back: still running, same since, same pid, still its first run, no restart counted, not "restarting".
sleep 1
eq adopted-not-restarted "running $ESINCE $EPID 1 0 -" \
  "$(row e status since pid) $(grep -c '' "$PE/runs") $(row e restarts restarting)"
eq adopted-ls-column "on-failure: 0 of 3 restarts in 600 s" "$(col4 e)"

# The sibling gone while the kernel was down: process not found, recorded sleeping, and --boot-behavior stay leaves it.
eq down-dead-sleeping "sleeping 1" "$(row g status) $(grep -c '' "$PG/runs")"

# Now the adopted, live proc dies unclean (SIGKILL from outside): exit unknown => a failure => on-failure starts it again.
on_root "$EPID" "$PE" && kill -9 "$EPID" >"$W/setup" 2>&1 || bad_setup kill-e
wait_for up2 || bad_setup e-not-restarted
sleep 0.3
eq adopted-restarted-on-failure "running 2 1 -" "$(row e status) $(grep -c '' "$PE/runs") $(row e restarts gave_up)"
chk adopted-restart-new-pid "^(1|no)$" "$([[ "$(row e pid)" != "$EPID" ]] && echo 1 || echo no)"
eq adopted-restart-ls-column "on-failure: 1 of 3 restarts in 600 s" "$(col4 e)"

finish
