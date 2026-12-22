#!/usr/bin/env bash
# p-orphan.sh checks that a restarted nested kernel keeps the identity of a live orphan and does not start it twice.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init orphan "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
case "$W" in "$HOME/aos/scratch/"?*) ;; *) echo 'orphan: work must be below ~/aos/scratch/' >&2; exit 1;; esac
rm -rf "$W"; mkdir -p "$W"
R=$W/r
K1=$R/kernel/procs/k1
LRP=$K1/kernel/procs/lr
LRPID= KID=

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

cleanup() {
  local pid
  local -a later
  # A regression may start a second pair before we reach the last check.
  mapfile -t later < <(pids_on "$LRP")
  for pid in "$LRPID" "$KID" "${later[@]}"; do
    if on_root "$pid" "$LRP"; then kill -9 "$pid" 2>/dev/null; fi
  done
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

row_field() {   # row_field K ID KEY
  local rows
  rows=$(timeout 1 aos req "$1" kernel ls -j) || return 1
  python3 -I -c '
import json, sys
proc_id, key = sys.argv[1:]
for line in sys.stdin:
    row = json.loads(line)
    if row["id"] == proc_id and key in row:
        print(row[key])
        break
else:
    sys.exit(1)
' "$2" "$3" <<<"$rows"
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
chmod +x "$W/longrun" "$W/quick" >"$W/setup" 2>&1 || bad_setup targets

aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name k1 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k1
wait_for test -S "$K1/kernel/.sock" || bad_setup k1-socket
aos req "$K1" kernel exec --name lr --log log.txt "$W/longrun" >"$W/setup" 2>&1 || bad_setup exec-lr
LRPID=$(row_field "$K1" lr pid 2>"$W/setup") && [[ $LRPID =~ ^[1-9][0-9]*$ ]] || bad_setup lr-pid
wait_for test -s "$LRP/kid" || bad_setup kid-file
KID=$(cat "$LRP/kid" 2>"$W/setup") && [[ $KID =~ ^[1-9][0-9]*$ ]] || bad_setup kid-pid

stopped() {
  local status
  status=$(row_field "$R" k1 status 2>"$W/setup") || return 1
  printf '%s\n' "$status" >>"$W/setup"
  [[ $status = stopped ]]
}
KPID=$(cat "$K1/kernel/pid" 2>"$W/setup") && on_root "$KPID" "$K1" || bad_setup k1-pid
kill -9 "$KPID" >"$W/setup" 2>&1 || bad_setup cut-k1
wait_for stopped || bad_setup k1-stopped
kill -0 "$LRPID" 2>/dev/null; lr_alive=$?
kill -0 "$KID" 2>/dev/null; kid_alive=$?
count=$(count_on "$LRP")
[[ $lr_alive = 0 && $kid_alive = 0 && $count = 2 ]]
chk lr-alive-after-cut "$?" "kill -0: lr=$lr_alive kid=$kid_alive; live count=$count"

aos req "$R" kernel start k1 >"$W/setup" 2>&1 || bad_setup restart-k1
wait_for test -S "$K1/kernel/.sock" || bad_setup restarted-k1-socket
pid=$(reg_pid identity 2>&1)
[[ $pid = "$LRPID" ]]
chk reg-keeps-pid "$?" "expected pid $LRPID and identity strings; got $pid"

out=$(aos req "$K1" kernel kill lr); rc=$?
kill -0 "$LRPID" 2>/dev/null; lr_alive=$?
status=$(row_field "$K1" lr status)
[[ $rc = 1 && $out = *'still alive'* && $out =~ (^|[^0-9])$LRPID([^0-9]|$) && $lr_alive = 0 && $status = sleeping ]]
chk kill-refused "$?" "rc=$rc; lr kill -0=$lr_alive; status=$status; stdout=$out"

aos req "$K1" kernel exec --name x "$W/quick" >"$W/setup" 2>&1 || bad_setup exec-quick
sleep 3
pid=$(reg_pid 2>&1)
[[ $pid = "$LRPID" ]]
chk save-keeps-pid "$?" "expected pid $LRPID; got $pid"

out=$(aos req "$K1" kernel rm --kill lr); rc=$?
kill -0 "$LRPID" 2>/dev/null; lr_alive=$?
listing=$(aos req "$K1" kernel ls); ls_rc=$?
dir=no; [[ -d $LRP ]] && dir=yes
[[ $rc = 1 && $out = *'still alive'* && $dir = yes && $lr_alive = 0 && $ls_rc = 0 ]] && grep -Fxq lr <<<"$listing"
chk rm-refused "$?" "rc=$rc; directory=$dir; lr kill -0=$lr_alive; ls rc=$ls_rc; ls=$listing; stdout=$out"

out=$(aos req "$K1" kernel start lr); rc=$?
count=$(count_on "$LRP")
[[ $rc != 0 && $out = *'not started a second time'* && $count = 2 ]]
chk start-refused "$?" "rc=$rc; live count=$count; stdout=$out"

aos req "$R" kernel kill k1 >"$W/setup" 2>&1 || bad_setup clean-kill-k1
aos req "$R" kernel start k1 >"$W/setup" 2>&1 || bad_setup clean-start-k1
wait_for test -S "$K1/kernel/.sock" || bad_setup clean-start-k1-socket
sleep 1
count=$(count_on "$LRP")
pid=$(reg_pid 2>&1)
[[ $count = 2 && $pid = "$LRPID" ]]
chk no-second-run "$?" "live count=$count; expected pid $LRPID; got $pid"

cleanup
trap - EXIT
finish
