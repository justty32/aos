#!/usr/bin/env bash
# p-watch-taken.sh checks aos-watch on procs a restarted kernel took back alive: one that stopped in order or was killed by command is left, the rest are started.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init watch-taken "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
case "$W" in "$HOME/aos/scratch/"?*) ;; *) echo 'watch-taken: work must be below ~/aos/scratch/' >&2; exit 1;; esac
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r; K1=$R/kernel/procs/k1
P1=$K1/kernel/procs/ends; P2=$K1/kernel/procs/killed; P3=$K1/kernel/procs/late; P4=$K1/kernel/procs/leaves      # late, leaves: in no policy
A1=$K1/kernel/procs/stops; A2=$K1/kernel/procs/dies      # two agents: they write P/state, the plain scripts do not
PID1= PID2= PID3=      # the agents' runs: stops, dies, dies started again
S=$W/watch.state; T=$'\t'

on_root() {   # on_root PID DIR
  [[ $1 =~ ^[1-9][0-9]*$ ]] &&
    tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "AOS_PROC_SELF=$2"
}
cleanup() {   # every script run records its pid in runs; the agents' pids are kept here
  local p pid
  for p in "$P1" "$P2" "$P3" "$P4"; do
    for pid in $(cat "$p/runs" 2>/dev/null); do on_root "$pid" "$p" && kill -9 "$pid" 2>/dev/null; done
  done
  on_root "$PID1" "$A1" && kill -9 "$PID1" 2>/dev/null
  for pid in "$PID2" "$PID3"; do on_root "$pid" "$A2" && kill -9 "$pid" 2>/dev/null; done
  aos-shutdown "$R" >/dev/null 2>&1
}
trap cleanup EXIT
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq "$2"; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'
  fi
}
bad_setup() {
  fail=$((fail+1)); echo "FAIL $1"
  sed 's/^/  | /' "$W/setup"
  tail -n 12 "$K1/log.txt" 2>/dev/null | sed 's/^/  | /'
  finish; exit 1
}
wait_for() {
  local end=$((SECONDS + 10))
  until "$@"; do (( SECONDS < end )) || return 1; sleep 0.1; done
}
row() {   # row K ID KEY...: those values of the proc's row in kernel ls -j, "-" for an absent key
  timeout 5 aos req "$1" kernel ls -j | python3 -I -c '
import json, sys
for line in sys.stdin:
    row = json.loads(line)
    if row["id"] == sys.argv[1]:
        print(*(row.get(k, "-") for k in sys.argv[2:]))
' "${@:2}"
}
ready() { timeout 5 aos req "$1" agent status >"$W/setup" 2>&1; }
stopped() { [[ $(row "$1" "$2" status) = stopped ]]; }
lines() { [[ $(wc -l 2>/dev/null <"$1/runs") = "$2" ]]; }
state() {   # state ID: what the watchdog has recorded about starting or telling
  python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1]))["procs"][sys.argv[2]]
print(len(e.get("starts", [])), "incident" in e, "pending" in e)' "$S" "$1" 2>&1
}
watch() {   # one acting pass: got = "rc;line;line"
  local out rc
  out=$(timeout 60 aos-watch "$K1" "$W/act.json" --state "$S" --act 2>&1); rc=$?
  got="$rc;${out//$'\n'/;}"
}
cut_k1() {
  local pid
  pid=$(cat "$K1/kernel/pid" 2>"$W/setup") && on_root "$pid" "$K1" || bad_setup k1-pid
  kill -9 "$pid" >"$W/setup" 2>&1 || bad_setup cut-k1
  wait_for stopped "$R" k1 || bad_setup k1-stopped
}
start_k1() {
  aos req "$R" kernel start k1 >"$W/setup" 2>&1 || bad_setup start-k1
  wait_for test -S "$K1/.sock" || bad_setup restarted-k1-socket
}
cat >"$W/waits" <<'SH'
#!/bin/sh
echo $$ >>"$AOS_PROC_SELF/runs"
until [ -e "$AOS_PROC_SELF/go" ]; do sleep 0.1; done
rm "$AOS_PROC_SELF/go"
exit 0
SH
cat >"$W/late" <<'SH'
#!/bin/sh
# Writes its state file only when told, as a proc cut off while it was starting does; takes it away in order.
echo $$ >>"$AOS_PROC_SELF/runs"
until [ -e "$AOS_PROC_SELF/up" ]; do sleep 0.1; done
echo running >"$AOS_PROC_SELF/state"
until [ -e "$AOS_PROC_SELF/go" ]; do sleep 0.1; done
rm "$AOS_PROC_SELF/state"
SH
cat >"$W/leaves" <<'SH'
#!/bin/sh
# Ends when told and leaves a child alive on its root.
echo $$ >>"$AOS_PROC_SELF/runs"
sleep 900 & echo $! >>"$AOS_PROC_SELF/runs"
until [ -e "$AOS_PROC_SELF/go" ]; do sleep 0.1; done
SH
chmod +x "$W/waits" "$W/late" "$W/leaves" >"$W/setup" 2>&1 || bad_setup waits
cat >"$W/act.json" <<'JSON'
{"format": "watch.policy/1", "procs": {"ends": {}, "killed": {}, "stops": {}, "dies": {}}, "notify": {},
 "budget": {"tries": 3, "window_sec": 600, "wait_sec": [0, 0, 0]}, "timing": {"grace_sec": 600}}
JSON
aos-boot --log log.txt "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name k1 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k1
wait_for test -S "$K1/.sock" || bad_setup k1-socket
for id in ends killed; do
  aos req "$K1" kernel exec --name "$id" "$W/waits" >"$W/setup" 2>&1 || bad_setup "exec-$id"
  wait_for lines "$K1/kernel/procs/$id" 1 || bad_setup "run-$id"
done
aos req "$K1" kernel exec --name late "$W/late" >"$W/setup" 2>&1 || bad_setup exec-late
wait_for lines "$P3" 1 || bad_setup run-late
aos req "$K1" kernel exec --name leaves "$W/leaves" >"$W/setup" 2>&1 || bad_setup exec-leaves
wait_for lines "$P4" 2 || bad_setup run-leaves
for id in stops dies; do
  aos req "$K1" kernel exec --name "$id" --cwd "$W/work" "$H/src/fsm-text" >"$W/setup" 2>&1 || bad_setup "exec-$id"
  wait_for ready "$K1/kernel/procs/$id" || bad_setup "ready-$id"
done
PID1=$(row "$K1" stops pid); PID2=$(row "$K1" dies pid)
on_root "$PID1" "$A1" && on_root "$PID2" "$A2" || bad_setup agent-pids
both() {
  local id
  for id in dies ends killed stops; do printf '%s;' "$(row "$K1" "$id" status since pid)"; done
  echo "$(wc -l <"$P1/runs") $(wc -l <"$P2/runs")"
}
watch
chk ok-before-cut "^0;dies${T}ok${T}-;ends${T}ok${T}-;killed${T}ok${T}-;stops${T}ok${T}-\$" "$got"
before=$(both)
cut_k1
cp "$S" "$W/state.before" >"$W/setup" 2>&1 || bad_setup state-copy
watch
chk down-pass-refused "^1;! [^$T]*\$" "$got"
chk down-pass-no-record '^0$' "$(cmp "$S" "$W/state.before" >&2; echo $?)"
start_k1
touch "$P3/up"
for id in dies ends killed stops; do chk "taken-back-$id" "$id was running .*taken back as running" "$(tail -n 20 "$K1/log.txt")"; done
watch
chk ok-after-take-back "^0;dies${T}ok${T}-;ends${T}ok${T}-;killed${T}ok${T}-;stops${T}ok${T}-\$" "$got"
after=$(both)
chk same-runs '^same$' "$([[ $after = "$before" && $after = "running "*";running "*";running "*";running "*";1 1" ]] && echo same || echo "before: $before after: $after")"

# A script ends by itself and an agent is killed by force (both unknown); an agent stops in order; a script is stopped by command.
touch "$P1/go"
wait_for stopped "$K1" ends
chk ends-exit-unknown '^stopped self - -$' "$(row "$K1" ends status by exit clean)"
sleep 2      # the kernel looks for a late state file twice a second
touch "$P3/go"
wait_for stopped "$K1" late
chk late-state-clean '^stopped self - True$' "$(row "$K1" late status by exit clean)"
timeout 20 aos req "$A1" ctl stop >"$W/setup" 2>&1 || bad_setup ctl-stop
wait_for stopped "$K1" stops
chk stops-clean '^stopped self - True$' "$(row "$K1" stops status by exit clean)"
on_root "$PID2" "$A2" && kill -9 "$PID2" >"$W/setup" 2>&1 || bad_setup kill-dies
wait_for stopped "$K1" dies
chk dies-not-clean '^stopped self - -$' "$(row "$K1" dies status by exit clean)"
timeout 20 aos req "$K1" kernel kill killed >"$W/setup" 2>&1 || bad_setup kill-killed
chk killed-by-command '^stopped kill - -$' "$(row "$K1" killed status by exit clean)"
got=$(timeout 60 aos-watch "$K1" "$W/act.json" --state "$S" 2>&1)
chk dry-run-down "^ends${T}down${T}by self exit - " "$got"
chk dry-run-agent-down "^dies${T}down${T}by self exit - " "$got"
chk dry-run-left "^killed${T}left${T}by kill exit - " "$got"
chk dry-run-clean-left "^stops${T}left${T}by self exit clean " "$got"
chk dry-run-starts-nothing '^stopped;stopped;stopped;stopped;1 1$' \
  "$(row "$K1" dies status);$(row "$K1" ends status);$(row "$K1" killed status);$(row "$K1" stops status);$(wc -l <"$P1/runs") $(wc -l <"$P2/runs")"
watch
chk act-verdicts "^1;dies${T}down${T}[^;]*;ends${T}down${T}[^;]*;killed${T}left${T}[^;]*;stops${T}left${T}" "$got"
wait_for lines "$P1" 2
chk ends-started "^running $(tail -n 1 "$P1/runs");2;1 False False\$" "$(row "$K1" ends status pid);$(wc -l <"$P1/runs");$(state ends)"
wait_for ready "$A2"
PID3=$(row "$K1" dies pid)
chk dies-started '^new;running;1 False False$' \
  "$([[ $PID3 != "$PID2" ]] && on_root "$PID3" "$A2" && echo new || echo "old=$PID2 now=$PID3");$(row "$K1" dies status);$(state dies)"
chk killed-not-started '^stopped;1;0 False False$' "$(row "$K1" killed status);$(wc -l <"$P2/runs");$(state killed)"
chk stops-not-started '^stopped;0 False False$' "$(row "$K1" stops status);$(state stops)"

# The new run is the kernel's own child: its exit 0 is known, and it is left alone as before.
touch "$P1/go"
wait_for stopped "$K1" ends
watch
chk known-exit-left "^0;dies${T}ok${T}-;ends${T}left${T}by self exit 0 .*;killed${T}left${T}[^;]*;stops${T}left${T}" "$got"
chk known-exit-not-started '^stopped;2$' "$(row "$K1" ends status);$(wc -l <"$P1/runs")"

# "clean" and what still lives on a root are kept in the registry: another cut and start change nothing.
touch "$P4/go"
wait_for stopped "$K1" leaves
got=$(timeout 20 aos req "$K1" kernel start leaves 2>&1)
chk left-refused 'not started a second time' "$got"
cut_k1
start_k1
got=$(timeout 20 aos req "$K1" kernel start leaves 2>&1)
chk left-refused-after-cut 'not started a second time' "$got"
chk left-one-run '^stopped;2$' "$(row "$K1" leaves status);$(wc -l <"$P4/runs")"
chk clean-kept '^stopped self - True$' "$(row "$K1" stops status by exit clean)"
watch
chk still-left "^0;dies${T}ok${T}-;ends${T}left${T}[^;]*;killed${T}left${T}[^;]*;stops${T}left${T}by self exit clean " "$got"
chk stops-never-started '^stopped;0 False False$' "$(row "$K1" stops status);$(state stops)"
finish
