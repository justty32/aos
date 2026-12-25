#!/usr/bin/env bash
# p-top.sh checks aos-top's table, JSON rows, and failure replies on a scratch tree.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init top "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r
export AOS_WATCH_DIR=$W/no-watch      # never the user's own state files
unset AOS_TOP_ECA_KERNEL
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

# usage: calls whose usage nobody said are not 0 tokens; an eca outside the slots is marked with -q only
for x in seen:12 mute:0; do
  mkdir -p "$W/fk/kernel/procs/${x%:*}/agent"; echo idle >"$W/fk/kernel/procs/${x%:*}/agent/status"
  echo "{\"llm\": [\"/h/eca-llm\", \"claude\"$([ "${x%:*}" = seen ] && echo ', "--eca-kernel", "/k"')], \"usage\": {\"calls\": 1, \"known\": $((${x#*:} > 0)), \"in\": ${x#*:}, \"out\": ${x#*:}}}" \
    >"$W/fk/kernel/procs/${x%:*}/agent/save.json"
done
table=$("$H/bin/aos-top" "$W/fk" 2>/dev/null)
chk usage-known '^seen .* 12 +12$' "$table"
chk usage-unknown '^mute .* - +-$' "$table"
chk no-slots-only-with-q '^0$' "$(grep -c 'no slots' <<<"$table")"
table=$("$H/bin/aos-top" -q "$W/fk" 2>/dev/null)
chk no-slots '^mute +[^ ]+ +idle \(no slots\) ' "$table"
chk slots-unmarked '^seen +[^ ]+ +idle +-' "$table"
chk no-slots-json '"eca_slots": false' "$("$H/bin/aos-top" -q -j "$W/fk" 2>/dev/null | grep '"id": "mute"')"

NOW=$(date +%s)
cat >"$W/state.json" <<JSON
{"format": "watch.state/1", "procs": {"a1": {"since": "x", "fails": 0, "tries": {"used": 1, "max": 3}, "checked": $((NOW - 10))},
 "b1": {"gave_up": true}, "c1": {"gave_up": true}, "k2": {"fails": 0, "checked": $((NOW - 7200))}}}
JSON
table=$("$H/bin/aos-top" --watch "$W/state.json" "$R")
chk watch-header 'WATCH$' "$(head -1 <<<"$table")"
chk watch-tries-and-age '^a1 .* 1/3 tries \([0-9]+[sm] ago\)$' "$table"
chk watch-gave-up '^b1 .* gave_up$' "$table"
chk watch-ok-and-age '^k2 .* ok \(2h ago\)$' "$table"
chk watch-own-procs-only '^  c1 .* -$' "$table"
chk watch-json '"watch": \{"gave_up": true\}' "$("$H/bin/aos-top" -j --watch "$W/state.json" "$R" | grep '"id": "b1"')"
bad=$("$H/bin/aos-top" --watch "$W/nope.json" "$R" 2>"$W/watch.err")
chk watch-bad-file-exit "^$OK$" "$?"
chk watch-bad-file '^! .*nope.json: ' "$(cat "$W/watch.err")"

# A folder: one state file per kernel, each about its own procs; b1 is in none.
mkdir -p "$W/wd" "$W/empty" "$W/other" "$W/pass"
cat >"$W/wd/root.state.json" <<JSON
{"format": "watch.state/1", "kernel": "$R", "procs": {"a1": {}, "c1": {"gave_up": true}}}
JSON
cat >"$W/wd/k2.state.json" <<JSON
{"format": "watch.state/1", "kernel": "$K", "procs": {"c1": {"checked": $NOW}}}
JSON
echo nope >"$W/wd/broken.state.json"
table=$("$H/bin/aos-top" --watch "$W/wd" "$R" 2>"$W/watch.err")
chk watch-folder-exit "^$OK$" "$?"
chk watch-folder-top '^a1 .* ok$' "$table"
chk watch-folder-nested '^  c1 .* ok \([0-9]+[sm] ago\)$' "$table"
chk watch-folder-unwatched '^b1 .* -$' "$table"
chk watch-folder-json-null '"watch": null' "$("$H/bin/aos-top" -j --watch "$W/wd" "$R" 2>/dev/null | grep '"id": "b1"')"
chk watch-folder-broken-one-line '^1$' "$(grep -c '' "$W/watch.err")"
chk watch-folder-broken '^! .*broken.state.json: ' "$(cat "$W/watch.err")"
table=$("$H/bin/aos-top" --watch "$W/empty" "$R" 2>"$W/watch.err")
chk watch-empty-folder '^! .*empty: ' "$(cat "$W/watch.err")"
chk watch-empty-table '^a1 ' "$table"
chk watch-empty-no-column '^0$' "$(grep -c 'WATCH' <<<"$table")"

table=$(AOS_WATCH_DIR=$W/wd "$H/bin/aos-top" "$R" 2>"$W/watch.err")
chk watch-default '^  c1 .* ok \([0-9]+[sm] ago\)$' "$table"
chk watch-default-quiet '^$' "$(cat "$W/watch.err")"
cat >"$W/other/x.state.json" <<JSON
{"format": "watch.state/1", "kernel": "$W/nowhere", "procs": {"a1": {}}}
JSON
table=$(AOS_WATCH_DIR=$W/other "$H/bin/aos-top" "$R" 2>"$W/watch.err")
chk watch-default-no-match-table '^a1 ' "$table"
chk watch-default-no-match '^0$' "$(grep -c 'WATCH' <<<"$table")"
chk watch-default-no-match-quiet '^$' "$(cat "$W/watch.err")"

# What a real acting pass writes over a state file from before these keys is read back; gone is no longer in the policy.
echo '{"format": "watch.state/1", "procs": {"c1": {"fails": 0}, "gone": {"gave_up": true}}}' >"$W/pass/watch.json.state.json"
aos req "$K" kernel exec --stopped --name gone --cwd "$W/work" "$H/src/fsm-text" >"$W/setup" 2>&1 || bad_setup exec-gone
aos req "$K" kernel exec --stopped --name halted --cwd "$W/work" "$H/src/fsm-text" >"$W/setup" 2>&1 || bad_setup exec-halted
echo '{"format": "watch.policy/1", "procs": {"c1": {}, "halted": {}}, "notify": {}, "timing": {"grace_sec": 60}}' >"$W/pass/watch.json"
"$H/bin/aos-watch" "$K" "$W/pass/watch.json" --act >"$W/setup" 2>&1 || bad_setup watch-pass
table=$("$H/bin/aos-top" --watch "$W/pass" "$R")
chk watch-real-pass '^  c1 .* ok \([0-9]+[sm] ago\)$' "$table"
chk watch-stopped-not-ok '^  halted .* left \([0-9]+[sm] ago\)$' "$table"
chk watch-no-longer-listed '^  gone .* -$' "$table"

silent=$(timeout 10 "$H/bin/aos-top" "$W/nope" 2>&1)
chk silent-exit "^$NO_KERNEL$" "$?"
chk silent-one-error '^1$' "$(printf '%s\n' "$silent" | grep -c '^! ')"

"$H/bin/aos-top" -x >"$W/bad.out" 2>"$W/bad.err"
chk bad-args-exit "^$BAD_ARGS$" "$?"
chk bad-args-error '^error:' "$(cat "$W/bad.err")"

# -q: the eca kernel is the one behind the fixed link kernel/srv/eca-kernel. These start new procs: keep them last.
link=$R/kernel/srv/eca-kernel
note="^! $R: -q found no eca-kernel at $link: give --eca-kernel\$"
none() {   # none NAME: aos-top -q says in one line that there is no link, and exits 0
  "$H/bin/aos-top" -q "$R" >/dev/null 2>"$W/q.err"
  chk "$1-exit" "^$OK$" "$?"
  chk "$1-one-line" '^1$' "$(grep -c '' "$W/q.err")"
  chk "$1-note" "$note" "$(cat "$W/q.err")"
}
none queue-no-link

queued() {   # queued EK REGEX: wait until the first line of that eca kernel's queue matches
  local until=$((SECONDS + 10))
  while (( SECONDS < until )); do
    timeout 1 aos req "$1" eca-kernel queue 2>&1 | tee "$W/setup" | head -1 | grep -q "$2" && return "$OK"
    sleep 0.1
  done
  return "$NO_KERNEL"
}
# One slot: a sleep holds it, then a second caller, named as a1 (or CALLER), waits. "pi" is only the slot's label; no CLI is run.
hold() {   # hold EK [CALLER]
  echo '[{"cost": "running", "cli": "pi", "who": "all", "per": "now", "max": 1, "then": "wait"}]' >"$1/eca-kernel/limits.json"
  AOS_AGENT_SELF= aos-eca-run --eca-kernel "$1" pi -- sleep 60 >/dev/null 2>&1 & BG=$!
  queued "$1" '^running 1' || bad_setup slot-held
  AOS_AGENT_SELF=${2:-$A} aos-eca-run --eca-kernel "$1" pi -- true >/dev/null 2>&1 & BG="$! $BG"
  queued "$1" 'waiting 1' || bad_setup slot-waiting
}
release() {   # release EK
  kill $BG 2>/dev/null; wait $BG 2>/dev/null; BG=
  queued "$1" '^running 0.* waiting 0' || bad_setup slot-released
}
slot='\{"on": "slot", "src": "queue"\}'
top_q() {   # top_q ARG...: aos-top -q -j; rows to q.jsonl, stderr to q.err
  "$H/bin/aos-top" -q -j "$@" >"$W/q.jsonl" 2>"$W/q.err"
}
a1_row() { grep '"id": "a1"' "$W/q.jsonl"; }

OTHER=$R/kernel/procs/eca-kernel
aos req "$R" kernel exec --name eca-kernel --cwd "$W/work" --log k.log "$H/src/eca-kernel" >"$W/setup" 2>&1 || bad_setup exec-eca-other
ready "$OTHER" eca-kernel queue || bad_setup eca-other-ready
aos req "$R" kernel exec --name llms --cwd "$W/work" "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-llms
ready "$R/kernel/procs/llms" kernel ls -j || bad_setup llms-ready
aos req "$R/kernel/procs/llms" kernel exec --name eca-kernel --cwd "$W/work" --log k.log "$H/src/eca-kernel" >"$W/setup" 2>&1 || bad_setup exec-eca-llms
NK=$R/kernel/procs/llms/kernel/procs/eca-kernel
ready "$NK" eca-kernel queue || bad_setup eca-llms-ready

mkdir -p "$R/kernel/srv"
ln -s ../procs/llms/kernel/procs/eca-kernel "$link"
hold "$NK"
top_q "$R"
chk queue-link-no-note '^$' "$(cat "$W/q.err")"
chk queue-link-slot-wait "$slot" "$(a1_row)"
AOS_TOP_ECA_KERNEL=$OTHER top_q "$R"
chk queue-env-wins '^0$' "$(a1_row | grep -c '"src": "queue"')"
chk queue-env-wins-no-note '^$' "$(cat "$W/q.err")"
AOS_TOP_ECA_KERNEL=$OTHER top_q --eca-kernel "$NK" "$R"
chk queue-option-over-env "$slot" "$(a1_row)"
AOS_TOP_ECA_KERNEL= "$H/bin/aos-top" -q "$R" >/dev/null 2>"$W/q.err"
chk queue-env-empty "^$BAD_ARGS$" "$?"
AOS_TOP_ECA_KERNEL= "$H/bin/aos-top" "$R" >/dev/null 2>"$W/q.err"
chk queue-env-empty-without-q "^$OK$" "$?"
ln -s "$R" "$W/link"
top_q "$W/link"
chk queue-symlink-slot-wait "$slot" "$(a1_row)"
release "$NK"

# -q looks only below the kernel given: a sub-kernel without a link of its own gets the note, not the one above.
S=$R/kernel/procs/llms
top_q "$S"
chk queue-sub-kernel-one-line '^1$' "$(grep -c '' "$W/q.err")"
chk queue-sub-kernel-note "^! $S: -q found no eca-kernel at $S/kernel/srv/eca-kernel: give --eca-kernel\$" "$(cat "$W/q.err")"

"$H/bin/aos-top" -q "$W/made-up" >/dev/null 2>"$W/q.err"
chk queue-no-tree-one-line '^1$' "$(grep -c '' "$W/q.err")"
chk queue-no-tree-note "^! $W/made-up: -q found no eca-kernel at $W/made-up/kernel/srv/eca-kernel: give --eca-kernel\$" "$(cat "$W/q.err")"

ln -sfn ../procs/eca-kernel "$link"
hold "$OTHER"
top_q "$R"
chk queue-repointed-no-note '^$' "$(cat "$W/q.err")"
chk queue-repointed-slot-wait "$slot" "$(a1_row)"
AOS_TOP_ECA_KERNEL=$OTHER "$H/bin/aos-top" "$R" >/dev/null 2>"$W/q.err"
chk queue-env-without-q "^$OK$" "$?"
"$H/bin/aos-top" --eca-kernel "$OTHER" "$R" >/dev/null 2>"$W/q.err"
chk queue-given-without-q "^$BAD_ARGS$" "$?"
release "$OTHER"

ln -sfn ../procs/nowhere "$link"
none queue-dangling

# The eca kernel behind the link stopped: the one line every endpoint that does not answer gets.
ln -sfn ../procs/llms/kernel/procs/eca-kernel "$link"
aos req "$R/kernel/procs/llms" kernel kill eca-kernel >"$W/setup" 2>&1 || bad_setup kill-eca-llms
top_q "$R"
chk queue-stopped-exit "^$OK$" "$?"
chk queue-stopped-one-line '^1$' "$(grep -c '' "$W/q.err")"
chk queue-stopped-note "^! $link: eca-kernel queue: " "$(cat "$W/q.err")"
finish
