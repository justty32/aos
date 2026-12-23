#!/usr/bin/env bash
# p-orphan.sh checks orphan recovery, descendant cleanup, and restart warnings with the registry off.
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
identity_roots=()
HOLDPID=
K3=$R/kernel/procs/k3
K4=$K3/kernel/procs/k4
LR4=$K4/kernel/procs/lr4
K4PID= LR4PID= LR4KID=
STP=$R/kernel/procs/st
K5=$R/kernel/procs/k5
LR5P=$K5/kernel/procs/lr5
STPID= GKID= LR5PID= LR5KID=

on_root() {   # on_root PID DIR
  [[ $1 =~ ^[1-9][0-9]*$ ]] &&
    tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "AOS_PROC_SELF=$2"
}

alive() {   # alive PID: there and not a zombie (kill -0 also finds one that a slow pid 1 has not reaped yet)
  local line
  line=$(cat "/proc/$1/stat" 2>/dev/null) || return 1
  line=${line##*) }
  [[ ${line%% *} != Z ]]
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

stop_holder() {
  if [[ -n $HOLDPID ]]; then
    kill "$HOLDPID" 2>/dev/null
    wait "$HOLDPID" 2>/dev/null
    HOLDPID=
  fi
}

cleanup() {
  local root
  stop_holder
  for root in "${identity_roots[@]}"; do cleanup_root "$root"; done
  cleanup_root "$LRP" "$LRPID" "$KID" "$LRPID2" "$KID2"
  cleanup_root "$SH1" "$SHPID" "$SHKID"
  cleanup_root "$LR4" "$LR4PID" "$LR4KID"
  cleanup_root "$K4" "$K4PID"
  cleanup_root "$STP" "$STPID" "$GKID"
  cleanup_root "$LR5P" "$LR5PID" "$LR5KID"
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

aos-boot --log log.txt "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name k1 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k1
wait_for test -S "$K1/kernel/.sock" || bad_setup k1-socket
aos req "$K1" kernel exec --name lr --log log.txt "$W/longrun" >"$W/setup" 2>&1 || bad_setup exec-lr
LRPID=$(row_field "$K1" lr pid 2>"$W/setup") && [[ $LRPID =~ ^[1-9][0-9]*$ ]] || bad_setup lr-pid
since=$(row_field "$K1" lr since 2>"$W/setup") && [[ -n $since ]] || bad_setup lr-since
wait_for test -s "$LRP/kid" || bad_setup kid-file
KID=$(cat "$LRP/kid" 2>"$W/setup") && [[ $KID =~ ^[1-9][0-9]*$ ]] || bad_setup kid-pid

cut_k1
alive "$LRPID"; lr_alive=$?
alive "$KID"; kid_alive=$?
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
alive "$LRPID"; lr_alive=$?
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
alive "$LRPID2"; lr_alive=$?
status=$(row_field "$K1" lr status)
by=$(row_field "$K1" lr by)
[[ $rc = 0 && -n $LRPID2 && $lr_alive != 0 && $status = stopped && $by = kill ]]
chk kill-works "$?" "rc=$rc; lr kill -0=$lr_alive; status=$status; by=$by; stdout=$out"

# Keep the old process detectable independently of any registry identity.
cat >"$W/socket-proc" <<'PY'
#!/usr/bin/env python3
# Accept connections on the proc root and record each launch.
import os
import socket

os.chdir(os.environ['AOS_PROC_SELF'])
with open('launches', 'a', encoding='utf-8') as log:
    print(os.getpid(), file=log)
with socket.socket(socket.AF_UNIX) as s:
    s.bind('.sock')
    s.listen()
    while True:
        conn, _ = s.accept()
        conn.close()
PY
chmod +x "$W/socket-proc" >"$W/setup" 2>&1 || bad_setup socket-target

# The same, but busy: a listen queue of one that is never accepted from.
cat >"$W/busy-proc" <<'PY'
#!/usr/bin/env python3
# Listen on the proc root without ever accepting and record each launch.
import os
import signal
import socket

os.chdir(os.environ['AOS_PROC_SELF'])
with open('launches', 'a', encoding='utf-8') as log:
    print(os.getpid(), file=log)
with socket.socket(socket.AF_UNIX) as s:
    s.bind('.sock')
    s.listen(0)
    while True:
        signal.pause()
PY
chmod +x "$W/busy-proc" >"$W/setup" 2>&1 || bad_setup busy-target

# Fill that queue and hold the connections: print "full" once a connect gives EAGAIN.
cat >"$W/fill-queue" <<'PY'
import errno
import os
import socket
import sys
import time

os.chdir(sys.argv[1])      # the whole path is over 107 bytes
held, end = [], time.monotonic() + 4
while len(held) < 16 and time.monotonic() < end:
    c = socket.socket(socket.AF_UNIX)
    c.setblocking(False)
    try:
        c.connect('.sock')
        held.append(c)
    except ConnectionRefusedError:      # bound, not listening yet
        c.close()
        time.sleep(0.05)
    except OSError as e:
        if e.errno != errno.EAGAIN:
            sys.exit(f'connect: {e}')
        print('full', flush=True)
        time.sleep(120)
        sys.exit(0)
sys.exit(f'no EAGAIN after {len(held)} connections')
PY

fill_queue() {   # fill_queue DIR: leaves HOLDPID holding the queue of DIR/.sock full
  python3 -I "$W/fill-queue" "$1" >"$W/setup" 2>&1 &
  HOLDPID=$!
  wait_for grep -Fxq full "$W/setup" || bad_setup "$label-queue-not-full"
}

start_identity_proc() {   # start_identity_proc LABEL [TARGET]: sets label (printed) and trial (the proc id)
  label=$1
  # Pad the id to its 64-character limit: .sock then passes AF_UNIX's 107 bytes at any work path, which a raw connect cannot reach.
  printf -v trial '%-64s' "$label"; trial=${trial// /_}
  P=$K1/kernel/procs/$trial
  echo "$P/.sock is not over 107 bytes" >"$W/setup"
  (( $(printf %s "$P/.sock" | wc -c) > 107 )) || bad_setup "$label-path-length"
  identity_roots+=("$P")
  aos req "$K1" kernel exec --name "$trial" "${2:-$W/socket-proc}" >"$W/setup" 2>&1 || bad_setup "exec-$label"
  wait_for test -S "$P/.sock" || bad_setup "$label-socket"
  old_pid=$(row_field "$K1" "$trial" pid 2>"$W/setup") && on_root "$old_pid" "$P" || bad_setup "$label-pid"
}

remove_identity_proc() {
  cleanup_root "$P" "$old_pid"
  wait_for no_identity_proc || bad_setup "$label-cleanup"
  timeout 10 aos req "$K1" kernel rm --kill "$trial" >"$W/setup" 2>&1 || bad_setup "rm-$label"
}

no_identity_proc() { [[ $(count_on "$P") = 0 ]]; }

change_identity() {
  python3 -I - "$K1/kernel/registry.json" "$label" "$trial" "$old_pid" >"$W/setup" 2>&1 <<'PY'
import json
import sys

path, case, proc_id, pid = sys.argv[1:]
with open(path, 'r+', encoding='utf-8') as file:
    registry = json.load(file)
    row = registry[proc_id]
    assert row['status'] == 'running' and row['pid'] == int(pid), row
    assert isinstance(row['pid_start'], str) and isinstance(row['boot_id'], str), row
    if case == 'fake-boot-id':
        row['boot_id'] += '-other-boot'
    elif case == 'reused-pid':
        row['pid_start'] = str(int(row['pid_start']) + 1)
    else:
        # Without a saved PID, the socket is the only identity hint.
        for key in ('pid', 'pid_start', 'boot_id'):
            del row[key]
    file.seek(0)
    json.dump(registry, file)
    file.truncate()
PY
}

can_see_failed_wake() {
  grep -F "$trial did not wake:" "$K1/log.txt" | grep -Fq -- "$P/.sock"
}

registry_pid_dropped() {
  python3 -I -c '
import json, sys
with open(sys.argv[1], encoding="utf-8") as file:
    row = json.load(file)[sys.argv[2]]
sys.exit(row.get("pid") is not None)
' "$K1/kernel/registry.json" "$trial"
}

for case_name in fake-boot-id reused-pid sock-only sock-busy; do
  if [[ $case_name = sock-busy ]]; then
    start_identity_proc "$case_name" "$W/busy-proc"
    fill_queue "$P"
  else
    start_identity_proc "$case_name"
  fi
  cut_k1
  change_identity || bad_setup "$label-registry"
  start_k1
  wait_for can_see_failed_wake; wake_rc=$?
  before=$(row_field "$K1" "$trial")
  status=$(row_field "$K1" "$trial" status)
  row_field "$K1" "$trial" pid >/dev/null; listed_pid_rc=$?
  out=$(timeout 10 aos req "$K1" kernel start "$trial"); rc=$?
  detail="wake log rc=$wake_rc; row=$before; start rc=$rc: $out"
  match=0
  [[ $wake_rc = 0 && $status = sleeping && $listed_pid_rc = 1 && $rc = 1 && $out = *"$P/.sock"* ]] || match=1
  if [[ $label = fake-boot-id ]]; then
    # Force a registry save to distinguish dropping the PID from just hiding it in ls.
    aos req "$K1" kernel exec --stopped --name boot-save "$W/quick" >"$W/setup" 2>&1 || bad_setup boot-save
    registry_pid_dropped || { match=1; detail="$detail; saved PID was retained"; }
    aos req "$K1" kernel rm --kill boot-save >"$W/setup" 2>&1 || bad_setup rm-boot-save
  elif [[ $label = sock-only || $label = sock-busy ]]; then
    for verb in kill 'rm --kill'; do
      read -r -a args <<<"$verb"
      out=$(timeout 10 aos req "$K1" kernel "${args[@]}" "$trial"); rc=$?
      detail="$detail; $verb rc=$rc: $out"
      [[ $rc = 1 && $out = *"$P/.sock"* ]] || match=1
    done
  fi
  after=$(row_field "$K1" "$trial")
  [[ -n $before && $after = "$before" && -S $P/.sock ]] && on_root "$old_pid" "$P" || match=1
  [[ $(cat "$P/launches" 2>/dev/null) = "$old_pid" ]] || match=1
  chk "$label" "$match" "$detail; row after=$after; log=$(tail -n 6 "$K1/log.txt")"
  stop_holder
  remove_identity_proc
done

start_identity_proc if-since-taken-back
run_since=$(row_field "$K1" "$trial" since 2>"$W/setup") && [[ -n $run_since ]] || bad_setup "$label-since"
cut_k1
start_k1
before=$(row_field "$K1" "$trial")
status=$(row_field "$K1" "$trial" status)
pid=$(row_field "$K1" "$trial" pid)
got_since=$(row_field "$K1" "$trial" since)
refusal=$(timeout 10 aos req "$K1" kernel kill --if-since 2000-01-01T00:00:00.000Z "$trial"); refused=$?
after=$(row_field "$K1" "$trial")
match=0
[[ $status = running && $pid = "$old_pid" && $got_since = "$run_since" && $before = "$after" ]] && on_root "$old_pid" "$P" || match=1
[[ $refused = 1 && $refusal = *'since differs'* ]] || match=1
out=$(timeout 10 aos req "$K1" kernel kill --if-since "$run_since" "$trial"); rc=$?
status=$(row_field "$K1" "$trial" status)
by=$(row_field "$K1" "$trial" by)
[[ $rc = 0 && -z $out && $status = stopped && $by = kill ]] && no_identity_proc || match=1
chk if-since-taken-back "$match" "wrong since: rc=$refused $refusal; correct since: rc=$rc $out; status=$status; by=$by; before=$before; after refusal=$after"
remove_identity_proc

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

aos req "$R" kernel exec --name k3 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k3
wait_for test -S "$K3/kernel/.sock" || bad_setup k3-socket
aos req "$K3" kernel exec --name k4 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k4
wait_for test -S "$K4/kernel/.sock" || bad_setup k4-socket
K4PID=$(cat "$K4/kernel/pid" 2>"$W/setup") && on_root "$K4PID" "$K4" || bad_setup k4-pid
aos req "$K4" kernel exec --name lr4 --log log.txt "$W/longrun" >"$W/setup" 2>&1 || bad_setup exec-lr4
LR4PID=$(row_field "$K4" lr4 pid 2>"$W/setup") && [[ $LR4PID =~ ^[1-9][0-9]*$ ]] || bad_setup lr4-pid
wait_for test -s "$LR4/kid" || bad_setup lr4-kid-file
LR4KID=$(cat "$LR4/kid" 2>"$W/setup") && [[ $LR4KID =~ ^[1-9][0-9]*$ ]] || bad_setup lr4-kid-pid

K3PID=$(cat "$K3/kernel/pid" 2>"$W/setup") && on_root "$K3PID" "$K3" || bad_setup k3-pid
kill -9 "$K3PID" >"$W/setup" 2>&1 || bad_setup cut-k3
wait_for stopped "$R" k3 || bad_setup k3-stopped
wait_for grep -Fq 'k3 was a kernel and ended; still alive under its root' "$R/log.txt"
chk above-logged "$?" "$(tail -n 12 "$R/log.txt")"

out=$(timeout 35 aos req "$R" kernel rm --kill k3); rc=$?
listing=$(aos req "$R" kernel ls); ls_rc=$?
dir=no; [[ -d $K3 ]] && dir=yes
on_root "$K4PID" "$K4"; k4_alive=$?
[[ $rc = 1 && $out = *'was not deleted'* && $out = *'still alive'* && $dir = yes && $ls_rc = 0 && $k4_alive = 0 ]] && grep -Fxq k3 <<<"$listing"
chk rm-refused-under "$?" "rc=$rc; directory=$dir; k4 identity rc=$k4_alive; ls rc=$ls_rc; ls=$listing; stdout=$out"

out=$(timeout 35 aos req "$R" kernel kill k3); rc=$?
on_root "$K4PID" "$K4"; k4_alive=$?
[[ $rc = 1 && $out = *'is stopped already'* && $k4_alive = 0 ]]
chk kill-stopped-unchanged "$?" "rc=$rc; k4 identity rc=$k4_alive; stdout=$out"

timeout 15 aos req "$R" kernel start k3 >"$W/setup" 2>&1 || bad_setup start-k3
wait_for test -S "$K3/kernel/.sock" || bad_setup restarted-k3-socket
status=$(row_field "$K3" k4 status)
pid=$(row_field "$K3" k4 pid)
[[ $status = running && $pid = "$K4PID" ]]
chk k4-taken-back "$?" "status=$status; pid=$pid (want $K4PID)"

# A kernel taken back that is cut off again: what lives below it is its own procs, and starting it takes them back.
kill -9 "$K4PID" >"$W/setup" 2>&1 || bad_setup cut-k4
wait_for stopped "$K3" k4 || bad_setup k4-stopped
on_root "$LR4PID" "$LR4" || bad_setup lr4-alive
out=$(timeout 15 aos req "$K3" kernel start k4); rc=$?
wait_for test -S "$K4/kernel/.sock"
status=$(row_field "$K4" lr4 status)
pid=$(row_field "$K4" lr4 pid)
count=$(count_on "$LR4")
[[ $rc = 0 && $status = running && $pid = "$LR4PID" && $count = 2 ]]
chk k4-started-again "$?" "rc=$rc $out; lr4 status=$status; pid=$pid (want $LR4PID); live count=$count"

timeout 35 aos req "$R" kernel kill k3 >"$W/setup" 2>&1 || bad_setup clean-kill-k3
nothing_under_k3() {
  count=$(python3 -I -c '
import os, sys

root = b"AOS_PROC_SELF=" + os.fsencode(sys.argv[1])
count = 0
for name in os.listdir("/proc"):
    if not name.isdecimal():
        continue
    try:
        with open(f"/proc/{name}/stat", "rb") as f:
            if f.read().rsplit(b")", 1)[1].split()[0] == b"Z":
                continue
        with open(f"/proc/{name}/environ", "rb") as f:
            env = f.read().split(b"\0")
    except (OSError, IndexError):
        continue
    if any(v == root or v.startswith(root + b"/") for v in env):
        count += 1
print(count)
' "$K3") && [[ $count = 0 ]]
}
wait_for nothing_under_k3
chk nothing-left "$?" "live count at or below k3=$count (want 0)"

out=$(timeout 35 aos req "$R" kernel rm --kill k3); rc=$?
exists=no; if [[ -e $K3 || -L $K3 ]]; then exists=yes; fi
[[ $rc = 0 && $exists = no ]]
chk rm-after-clean "$?" "rc=$rc; k3 root exists=$exists; stdout=$out"

cat >"$W/stubborn" <<'SH'
#!/bin/bash
trap '' TERM
setsid sleep 905 &
echo $! > "$AOS_PROC_SELF/gkid"
while :; do sleep 1; done
SH
chmod +x "$W/stubborn" >"$W/setup" 2>&1 || bad_setup stubborn-target
aos req "$R" kernel exec --name st --log log.txt "$W/stubborn" >"$W/setup" 2>&1 || bad_setup exec-st
STPID=$(row_field "$R" st pid 2>"$W/setup") && on_root "$STPID" "$STP" || bad_setup st-pid
wait_for test -s "$STP/gkid" || bad_setup gkid-file
GKID=$(cat "$STP/gkid" 2>"$W/setup") && on_root "$GKID" "$STP" || bad_setup gkid-pid

gkid_own_session() {
  local line state ppid pgid
  line=$(cat "/proc/$GKID/stat" 2>/dev/null) || return 1
  read -r state ppid pgid sid _ <<<"${line##*) }"
  [[ $state != Z && $sid =~ ^[1-9][0-9]*$ && $sid != "$STPID" ]]
}
sid=
wait_for gkid_own_session
chk gkid-own-session "$?" "st pid=$STPID; grandchild pid=$GKID; grandchild session=$sid"

timeout 20 aos req "$R" kernel kill st >"$W/setup" 2>&1 || bad_setup kill-st
grandchild_gone() {
  local line
  if ! kill -0 "$GKID" 2>/dev/null; then
    gstate=gone
  elif line=$(cat "/proc/$GKID/stat" 2>/dev/null); then
    gstate=${line##*) }
    gstate=${gstate%% *}
  else
    gstate=unknown
  fi
  count=$(count_on "$STP")
  [[ ( $gstate = gone || $gstate = Z ) && $count = 0 ]]
}
end=$((SECONDS + 3))
until grandchild_gone; do
  (( SECONDS < end )) || break
  sleep 0.1
done
[[ ( $gstate = gone || $gstate = Z ) && $count = 0 ]]
chk grandchild-killed "$?" "grandchild state=$gstate; live count at st=$count"

aos req "$R" kernel exec --stopped --name k5 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k5
{ mkdir -p "$K5/kernel" && printf '{"registry": "off"}\n' >"$K5/kernel/conf.json"; } >"$W/setup" 2>&1 || bad_setup registry-off
start_k5() {
  timeout 15 aos req "$R" kernel start k5 >"$W/setup" 2>&1 || bad_setup start-k5
  wait_for test -S "$K5/kernel/.sock" || bad_setup k5-socket
}
start_k5
aos req "$K5" kernel exec --name lr5 --log log.txt "$W/longrun" >"$W/setup" 2>&1 || bad_setup exec-lr5
LR5PID=$(row_field "$K5" lr5 pid 2>"$W/setup") && on_root "$LR5PID" "$LR5P" || bad_setup lr5-pid
wait_for test -s "$LR5P/kid" || bad_setup lr5-kid-file
LR5KID=$(cat "$LR5P/kid" 2>"$W/setup") && on_root "$LR5KID" "$LR5P" || bad_setup lr5-kid-pid

K5PID=$(cat "$K5/kernel/pid" 2>"$W/setup") && on_root "$K5PID" "$K5" || bad_setup k5-pid
kill -9 "$K5PID" >"$W/setup" 2>&1 || bad_setup cut-k5
wait_for stopped "$R" k5 || bad_setup k5-stopped
start_k5
off_warning() {
  grep -F 'the registry is off: processes of procs of an earlier run are still alive under' "$K5/log.txt" |
    grep -Eq "(^|[^0-9])$LR5PID([^0-9]|$)"
}
wait_for off_warning
chk off-logged "$?" "expected lr5 pid $LR5PID in warning; log=$(tail -n 12 "$K5/log.txt")"

listing=$(timeout 5 aos req "$K5" kernel ls); ls_rc=$?
on_root "$LR5PID" "$LR5P"; lr5_alive=$?
[[ $ls_rc = 0 && $lr5_alive = 0 ]] && ! grep -Fxq lr5 <<<"$listing"
chk off-not-killed "$?" "lr5 identity rc=$lr5_alive; ls rc=$ls_rc; ls=$listing"
cleanup_root "$LR5P" "$LR5PID" "$LR5KID"

cleanup
trap - EXIT
finish
