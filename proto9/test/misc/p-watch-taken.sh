#!/usr/bin/env bash
# p-watch-taken.sh checks aos-watch on procs a restarted kernel took back alive: one that then ends by itself is started again, one that was killed is not.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init watch-taken "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
case "$W" in "$HOME/aos/scratch/"?*) ;; *) echo 'watch-taken: work must be below ~/aos/scratch/' >&2; exit 1;; esac
rm -rf "$W"; mkdir -p "$W"
R=$W/r; K1=$R/kernel/procs/k1
P1=$K1/kernel/procs/ends; P2=$K1/kernel/procs/killed
S=$W/watch.state; T=$'\t'

on_root() {   # on_root PID DIR
  [[ $1 =~ ^[1-9][0-9]*$ ]] &&
    tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "AOS_PROC_SELF=$2"
}
cleanup() {   # every run records its pid in runs
  local p pid
  for p in "$P1" "$P2"; do
    for pid in $(cat "$p/runs" 2>/dev/null); do on_root "$pid" "$p" && kill -9 "$pid" 2>/dev/null; done
  done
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
chmod +x "$W/waits" >"$W/setup" 2>&1 || bad_setup waits
cat >"$W/act.json" <<'JSON'
{"format": "watch.policy/1", "procs": {"ends": {}, "killed": {}}, "notify": {},
 "budget": {"tries": 3, "window_sec": 600, "wait_sec": [0, 0, 0]}, "timing": {"grace_sec": 600}}
JSON
aos-boot --log log.txt "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name k1 --log log.txt "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k1
wait_for test -S "$K1/.sock" || bad_setup k1-socket
for id in ends killed; do
  aos req "$K1" kernel exec --name "$id" "$W/waits" >"$W/setup" 2>&1 || bad_setup "exec-$id"
  wait_for lines "$K1/kernel/procs/$id" 1 || bad_setup "run-$id"
done
both() { echo "$(row "$K1" ends status since pid);$(row "$K1" killed status since pid);$(wc -l <"$P1/runs") $(wc -l <"$P2/runs")"; }
watch
chk ok-before-cut "^0;ends${T}ok${T}-;killed${T}ok${T}-\$" "$got"
before=$(both)
cut_k1
cp "$S" "$W/state.before" >"$W/setup" 2>&1 || bad_setup state-copy
watch
chk down-pass-refused "^1;! [^$T]*\$" "$got"
chk down-pass-no-record '^0$' "$(cmp "$S" "$W/state.before" >&2; echo $?)"
start_k1
for id in ends killed; do chk "taken-back-$id" "$id was running .*taken back as running" "$(tail -n 12 "$K1/log.txt")"; done
watch
chk ok-after-take-back "^0;ends${T}ok${T}-;killed${T}ok${T}-\$" "$got"
after=$(both)
chk same-runs '^same$' "$([[ $after = "$before" && $after = "running "*";running "*";1 1" ]] && echo same || echo "before: $before after: $after")"

# One ends by itself, with an exit the kernel cannot read; the other is stopped by command.
touch "$P1/go"
wait_for stopped "$K1" ends
chk ends-exit-unknown '^stopped self -$' "$(row "$K1" ends status by exit)"
timeout 20 aos req "$K1" kernel kill killed >"$W/setup" 2>&1 || bad_setup kill-killed
chk killed-by-command '^stopped kill -$' "$(row "$K1" killed status by exit)"
got=$(timeout 60 aos-watch "$K1" "$W/act.json" --state "$S" 2>&1)
chk dry-run-down "^ends${T}down${T}by self exit - " "$got"
chk dry-run-left "^killed${T}left${T}by kill exit - " "$got"
chk dry-run-starts-nothing '^stopped;stopped;1 1$' "$(row "$K1" ends status);$(row "$K1" killed status);$(wc -l <"$P1/runs") $(wc -l <"$P2/runs")"
watch
chk act-verdicts "^1;ends${T}down${T}[^;]*;killed${T}left${T}" "$got"
wait_for lines "$P1" 2
chk ends-started "^running $(tail -n 1 "$P1/runs");2;1 False False\$" "$(row "$K1" ends status pid);$(wc -l <"$P1/runs");$(state ends)"
chk killed-not-started '^stopped;1;0 False False$' "$(row "$K1" killed status);$(wc -l <"$P2/runs");$(state killed)"

# The new run is the kernel's own child: its exit 0 is known, and it is left alone as before.
touch "$P1/go"
wait_for stopped "$K1" ends
watch
chk known-exit-left "^0;ends${T}left${T}by self exit 0 .*;killed${T}left${T}" "$got"
chk known-exit-not-started '^stopped;2$' "$(row "$K1" ends status);$(wc -l <"$P1/runs")"
finish
