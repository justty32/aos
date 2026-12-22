#!/usr/bin/env bash
# p-orphan.sh checks that a restarted nested kernel takes back live procs, stops them, and refuses a second run while children remain.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init orphan "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
case "$W" in "$HOME/aos/scratch/"?*) ;; *) echo 'orphan: work must be below ~/aos/scratch/' >&2; exit 1;; esac
rm -rf "$W"; mkdir -p "$W"
R=$W/r
K1=$R/kernel/procs/k1
LRP=$K1/kernel/procs/lr
SH1=$K1/kernel/procs/sh1
LRPID= KID= LRPID2= KID2= SHPID= SHKID=

on_root() {   # on_root PID DIR
  [[ $1 =~ ^[1-9][0-9]*$ ]] &&
    tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "AOS_PROC_SELF=$2"
}

pids_on() {
  local d line state
  for d in /proc/[0-9]*; do
    line=$(cat "$d/stat" 2>/dev/null) || continue
    state=${line##*) }
    [[ -n $state && ${state%% *} != Z ]] || continue
    if on_root "${d##*/}" "$1"; then printf '%s\n' "${d##*/}"; fi
  done
}

count_on() { pids_on "$1" | awk 'END {print NR}'; }

cleanup_root() {
  local root=$1 pid
  local -a later
  shift
  # A regression may have started a second pair before the check caught it.
  mapfile -t later < <(pids_on "$root")
  for pid in "$@" "${later[@]}"; do
    if on_root "$pid" "$root"; then kill -9 "$pid" 2>/dev/null; fi
  done
}

cleanup() {
  cleanup_root "$LRP" "$LRPID" "$KID" "$LRPID2" "$KID2"
  cleanup_root "$SH1" "$SHPID" "$SHKID"
  aos-shutdown "$R" >/dev/null 2>&1
}
trap cleanup EXIT

chk() {   # chk NAME MATCHED GOT (MATCHED is the exit code of the condition)
  if [ "$2" -eq 0 ]; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  got: %s\n' "$3" | sed 's/^/  | /'
  fi
}

bad_setup() {
  fail=$((fail+1)); echo "FAIL $1"
  sed 's/^/  | /' "$W/setup"
  cleanup
  trap - EXIT
  finish
  exit 1
}

wait_for() {
  local end=$((SECONDS + 5))
  until "$@"; do
    (( SECONDS < end )) || return 1
    sleep 0.1
  done
}

row_field() {   # row_field K ID [KEY]; with no key, print the whole row
  local rows
  rows=$(timeout 1 aos req "$1" kernel ls -j) || return 1
  python3 -I -c '
import json, sys
proc_id, key = sys.argv[1:]
for line in sys.stdin:
    row = json.loads(line)
    if row["id"] == proc_id and (not key or key in row):
        print(row[key] if key else json.dumps(row))
        break
else:
    sys.exit(1)
' "$2" "${3:-}" <<<"$rows"
}

reg_pid() {   # reg_pid [identity]: print the pid, and optionally check the two identity fields
  python3 -I -c '
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    row = json.load(f)["lr"]
if sys.argv[2] == "identity":
    for k in ("pid_start", "boot_id"):
        if not isinstance(row.get(k), str):
            sys.exit(f"{k} is not a string: {row.get(k)!r}")
print(json.dumps(row.get("pid")))
' "$K1/kernel/registry.json" "${1:-}"
}

stopped() {
  local status
  status=$(row_field "$1" "$2" status 2>"$W/setup") || return 1
  printf '%s\n' "$status" >>"$W/setup"
  [[ $status = stopped ]]
}

cut_k1() {
  local pid
  pid=$(cat "$K1/kernel/pid" 2>"$W/setup") && on_root "$pid" "$K1" || bad_setup k1-pid
  kill -9 "$pid" >"$W/setup" 2>&1 || bad_setup cut-k1
  wait_for stopped "$R" k1 || bad_setup k1-stopped
}

start_k1() {
  aos req "$R" kernel start k1 >"$W/setup" 2>&1 || bad_setup start-k1
  wait_for test -S "$K1/kernel/.sock" || bad_setup restarted-k1-socket
}

cat >"$W/longrun" <<'SH'
#!/bin/bash
sleep 900 &
echo $! > "$AOS_PROC_SELF/kid"
exec sleep 901
SH
cat >"$W/quick" <<'SH'
#!/bin/sh
sleep 2
SH
cat >"$W/short" <<'SH'
#!/bin/bash
sleep 900 & echo $! > "$AOS_PROC_SELF/kid"
exec sleep 6
SH
chmod +x "$W/longrun" "$W/quick" "$W/short" >"$W/setup" 2>&1 || bad_setup targets

aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name k1 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k1
wait_for test -S "$K1/kernel/.sock" || bad_setup k1-socket
aos req "$K1" kernel exec --name lr --log log.txt "$W/longrun" >"$W/setup" 2>&1 || bad_setup exec-lr
LRPID=$(row_field "$K1" lr pid 2>"$W/setup") && [[ $LRPID =~ ^[1-9][0-9]*$ ]] || bad_setup lr-pid
since=$(row_field "$K1" lr since 2>"$W/setup") && [[ -n $since ]] || bad_setup lr-since
wait_for test -s "$LRP/kid" || bad_setup kid-file
KID=$(cat "$LRP/kid" 2>"$W/setup") && [[ $KID =~ ^[1-9][0-9]*$ ]] || bad_setup kid-pid

cut_k1
kill -0 "$LRPID" 2>/dev/null; lr_alive=$?
kill -0 "$KID" 2>/dev/null; kid_alive=$?
count=$(count_on "$LRP")
[[ $lr_alive = 0 && $kid_alive = 0 && $count = 2 ]]
chk lr-alive-after-cut "$?" "kill -0: lr=$lr_alive kid=$kid_alive; live count=$count"

start_k1
pid=$(reg_pid identity 2>&1)
[[ $pid = "$LRPID" ]]
chk reg-keeps-pid "$?" "expected pid $LRPID and identity strings; got $pid"

status=$(row_field "$K1" lr status)
pid=$(row_field "$K1" lr pid)
got_since=$(row_field "$K1" lr since)
count=$(count_on "$LRP")
[[ $status = running && $pid = "$LRPID" && $got_since = "$since" && $count = 2 ]]
chk taken-back "$?" "status=$status; pid=$pid (want $LRPID); since=$got_since (want $since); live count=$count"
grep -Fq 'taken back as running' "$K1/log.txt"
chk taken-back-logged "$?" "$(tail -n 12 "$K1/log.txt")"

aos req "$K1" kernel exec --name x "$W/quick" >"$W/setup" 2>&1 || bad_setup exec-quick
sleep 3
pid=$(reg_pid 2>&1)
[[ $pid = "$LRPID" ]]
chk save-keeps-pid "$?" "expected pid $LRPID; got $pid"

aos req "$R" kernel kill k1 >"$W/setup" 2>&1 || bad_setup clean-kill-k1
start_k1
sleep 1
LRPID2=$(row_field "$K1" lr pid 2>"$W/setup")
KID2=$(cat "$LRP/kid" 2>"$W/setup")
status=$(row_field "$K1" lr status)
kill -0 "$LRPID" 2>/dev/null; lr_alive=$?
[[ $status = running && $lr_alive != 0 && $LRPID2 != "$LRPID" && $KID2 != "$KID" ]] && on_root "$LRPID2" "$LRP" && on_root "$KID2" "$LRP"
chk clean-restart "$?" "status=$status; old pid=$LRPID (kill -0=$lr_alive); new pid=$LRPID2; old kid=$KID; new kid=$KID2"
count=$(count_on "$LRP")
[[ $count = 2 ]]
chk no-second-run "$?" "live count=$count (want 2)"

cut_k1
start_k1
status=$(row_field "$K1" lr status)
pid=$(row_field "$K1" lr pid)
[[ $status = running && $pid = "$LRPID2" && -n $LRPID2 ]]
chk taken-back-2 "$?" "status=$status; pid=$pid (want $LRPID2)"

out=$(timeout 10 aos req "$K1" kernel kill lr); rc=$?
kill -0 "$LRPID2" 2>/dev/null; lr_alive=$?
status=$(row_field "$K1" lr status)
by=$(row_field "$K1" lr by)
[[ $rc = 0 && -n $LRPID2 && $lr_alive != 0 && $status = stopped && $by = kill ]]
chk kill-works "$?" "rc=$rc; lr kill -0=$lr_alive; status=$status; by=$by; stdout=$out"

aos req "$K1" kernel exec --name sh1 --log log.txt "$W/short" >"$W/setup" 2>&1 || bad_setup exec-sh1
SHPID=$(row_field "$K1" sh1 pid 2>"$W/setup") && [[ $SHPID =~ ^[1-9][0-9]*$ ]] || bad_setup sh1-pid
wait_for test -s "$SH1/kid" || bad_setup sh1-kid-file
SHKID=$(cat "$SH1/kid" 2>"$W/setup") && [[ $SHKID =~ ^[1-9][0-9]*$ ]] || bad_setup sh1-kid-pid
cut_k1
start_k1
status=$(row_field "$K1" sh1 status)
pid=$(row_field "$K1" sh1 pid)
[[ $status = running && $pid = "$SHPID" ]]
chk sh1-taken-back "$?" "status=$status; pid=$pid (want $SHPID)"

end=$((SECONDS + 10))
until stopped "$K1" sh1; do
  (( SECONDS < end )) || break
  sleep 0.1
done
row=$(row_field "$K1" sh1)
python3 -I -c '
import json, sys
row = json.load(sys.stdin)
sys.exit(not (row.get("status") == "stopped" and row.get("by") == "self" and "exit" not in row))
' <<<"$row" 2>/dev/null
chk ends-alone "$?" "row=$row"

grep -F 'still alive on its root' "$K1/log.txt" | grep -Fq sh1
chk left-logged "$?" "$(tail -n 12 "$K1/log.txt")"
out=$(aos req "$K1" kernel start sh1); rc=$?
count=$(count_on "$SH1")
[[ $rc != 0 && $out = *'not started a second time'* && $count = 1 ]] && on_root "$SHKID" "$SH1"
chk left-refuses "$?" "rc=$rc; live count=$count; stdout=$out"
if on_root "$SHKID" "$SH1"; then kill -9 "$SHKID" 2>/dev/null; fi

cleanup
trap - EXIT
finish
