#!/usr/bin/env bash
# p-top.sh checks aos-top's table, JSON rows, and failure replies on a scratch tree.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init top "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r
BG=
trap '[ -n "$BG" ] && kill $BG 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

OK=0; NO_KERNEL=1; BAD_ARGS=2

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
  finish
  exit "$NO_KERNEL"
}

ready() {
  local until=$((SECONDS + 10))
  while (( SECONDS < until )); do
    timeout 1 aos req "$@" >"$W/setup" 2>&1 && return "$OK"
    sleep 0.1
  done
  return "$NO_KERNEL"
}

aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot
aos req "$R" kernel exec --name a1 --cwd "$W/work" "$H/src/fsm-text" >"$W/setup" 2>&1 || bad_setup exec-a1
A=$R/kernel/procs/a1
ready "$A" agent status || bad_setup agent-status
aos req "$A" agent llm set "$H/lib/llm/fake-llm" fake >"$W/setup" 2>&1 || bad_setup llm-set
aos req "$R" kernel exec --name b1 --cwd "$W/work" "$H/src/fsm-text" >"$W/setup" 2>&1 || bad_setup exec-b1
aos req "$R" kernel kill b1 >"$W/setup" 2>&1 || bad_setup kill-b1
aos req "$R" kernel exec --name k2 --cwd "$W/work" "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k2
K=$R/kernel/procs/k2
ready "$K" kernel ls -j || bad_setup nested-kernel-ready
aos req "$K" kernel exec --name c1 --cwd "$W/work" "$H/src/fsm-text" >"$W/setup" 2>&1 || bad_setup exec-c1

table=$("$H/bin/aos-top" "$R")
chk table-exit "^$OK$" "$?"
chk table-a1 '^a1[[:space:]]' "$table"
chk table-b1-stopped '^b1[[:space:]]+stopped([[:space:]]|$)' "$table"
chk table-k2 '^k2[[:space:]]' "$table"
chk table-c1-indented '^  c1[[:space:]]' "$table"

"$H/bin/aos-top" -j "$R" >"$W/top.jsonl"
chk json-exit "^$OK$" "$?"
json_check=$(python3 -I -c '
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    rows = [json.loads(line) for line in f]
if not all(isinstance(row, dict) for row in rows):
    sys.exit("expected one JSON object per line")
by_id = {row.get("id"): row for row in rows}
for proc, key, want in (("a1", "agent", "idle"), ("b1", "status", "stopped"), ("c1", "depth", 1)):
    got = by_id.get(proc, {}).get(key)
    if got != want:
        sys.exit(f"{proc}: expected {key}={want!r}, got {got!r}")
spent = by_id["a1"].get("spent")
if not isinstance(spent, dict) or spent.get("src") != "agent":
    sys.exit("a1: expected spent to be an object with src=agent")
for proc in ("b1", "c1"):
    if not isinstance(by_id[proc].get("waits"), list):
        sys.exit(f"{proc}: expected waits to be a list")
print("ok")
' "$W/top.jsonl" 2>&1)
chk json-rows '^ok$' "$json_check"

cat >"$W/state.json" <<'JSON'
{"format": "watch.state/1", "procs": {"a1": {"since": "x", "fails": 0, "starts": [1.0, 2.0]}, "b1": {"gave_up": true}, "c1": {"gave_up": true}, "k2": {"fails": 0}}}
JSON
table=$("$H/bin/aos-top" --watch "$W/state.json" "$R")
chk watch-header 'WATCH$' "$(head -1 <<<"$table")"
chk watch-restarts '^a1 .* 2 restarts$' "$table"
chk watch-gave-up '^b1 .* gave_up$' "$table"
chk watch-ok '^k2 .* ok$' "$table"
chk watch-own-procs-only '^  c1 .* -$' "$table"
chk watch-json '"watch": \{"gave_up": true\}' "$("$H/bin/aos-top" -j --watch "$W/state.json" "$R" | grep '"id": "b1"')"
bad=$("$H/bin/aos-top" --watch "$W/nope.json" "$R" 2>"$W/watch.err")
chk watch-bad-file-exit "^$OK$" "$?"
chk watch-bad-file '^! .*nope.json: ' "$(cat "$W/watch.err")"

silent=$(timeout 10 "$H/bin/aos-top" "$W/nope" 2>&1)
chk silent-exit "^$NO_KERNEL$" "$?"
chk silent-one-error '^1$' "$(printf '%s\n' "$silent" | grep -c '^! ')"

"$H/bin/aos-top" -x >"$W/bad.out" 2>"$W/bad.err"
chk bad-args-exit "^$BAD_ARGS$" "$?"
chk bad-args-error '^error:' "$(cat "$W/bad.err")"

# -q: the eca kernel is looked for under llms first, then right under the kernel. These start new procs: keep them last.
note='^! .*: -q found no eca-kernel at kernel/procs/llms/kernel/procs/eca-kernel or kernel/procs/eca-kernel$'
"$H/bin/aos-top" -q "$R" >/dev/null 2>"$W/q.err"
chk queue-none-exit "^$OK$" "$?"
chk queue-none-one-line '^1$' "$(grep -c '' "$W/q.err")"
chk queue-none-note "$note" "$(cat "$W/q.err")"

aos req "$R" kernel exec --name eca-kernel --cwd "$W/work" --log k.log "$H/src/eca-kernel" >"$W/setup" 2>&1 || bad_setup exec-eca-old
ready "$R/kernel/procs/eca-kernel" eca-kernel queue || bad_setup eca-old-ready
"$H/bin/aos-top" -q "$R" >/dev/null 2>"$W/q.err"
chk queue-old-no-note '^$' "$(cat "$W/q.err")"

aos req "$R" kernel exec --name llms --cwd "$W/work" "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-llms
ready "$R/kernel/procs/llms" kernel ls -j || bad_setup llms-ready
aos req "$R/kernel/procs/llms" kernel exec --name eca-kernel --cwd "$W/work" --log k.log "$H/src/eca-kernel" >"$W/setup" 2>&1 || bad_setup exec-eca-new
NK=$R/kernel/procs/llms/kernel/procs/eca-kernel
ready "$NK" eca-kernel queue || bad_setup eca-new-ready
# One slot: a sleep holds it, then a second caller, named as a1, waits. "pi" is only the slot's label; no CLI is run.
echo '[{"cost": "running", "cli": "pi", "who": "all", "per": "now", "max": 1, "then": "wait"}]' >"$NK/eca-kernel/limits.json"
queued() {   # queued REGEX: wait until the first line of the new eca kernel's queue matches
  local until=$((SECONDS + 10))
  while (( SECONDS < until )); do
    timeout 1 aos req "$NK" eca-kernel queue 2>&1 | tee "$W/setup" | head -1 | grep -q "$1" && return "$OK"
    sleep 0.1
  done
  return "$NO_KERNEL"
}
AOS_AGENT_SELF= aos-eca-run --eca-kernel "$NK" pi -- sleep 60 >/dev/null 2>&1 & BG=$!
queued '^running 1' || bad_setup slot-held
AOS_AGENT_SELF=$A aos-eca-run --eca-kernel "$NK" pi -- true >/dev/null 2>&1 & BG="$! $BG"
queued 'waiting 1' || bad_setup slot-waiting
"$H/bin/aos-top" -q -j "$R" >"$W/q.jsonl" 2>"$W/q.err"
chk queue-new-no-note '^$' "$(cat "$W/q.err")"
chk queue-new-slot-wait '\{"on": "slot", "src": "queue"\}' "$(grep '"id": "a1"' "$W/q.jsonl")"
kill $BG 2>/dev/null; wait $BG 2>/dev/null; BG=
finish
