#!/usr/bin/env bash
# p-watch.sh checks aos-watch verdicts, JSON lines, and bad policy handling on a scratch tree.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init watch "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

FINDINGS=1; BAD_ARGS=2
WATCH=$H/bin/aos-watch
POLICY=$W/p.json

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
  exit "$FINDINGS"
}

verdict() {   # verdict NAME ID EXPECTED TABLE
  chk "$1" "^$2"$'\t'"$3"$'\t' "$4"
}

cat >"$W/crash" <<'SH'
#!/bin/sh
sleep 1.5
exit 3
SH
cat >"$W/clean" <<'SH'
#!/bin/sh
sleep 1.5
exit 0
SH
cat >"$W/long" <<'SH'
#!/bin/sh
exec sleep 300
SH
chmod +x "$W/crash" "$W/clean" "$W/long" >"$W/setup" 2>&1 || bad_setup targets

cat >"$POLICY" <<'JSON'
{
  "format": "watch.policy/1",
  "notify": {},
  "budget": {},
  "timing": {},
  "procs": {"c1": {}, "c2": {}, "c3": {"restart": "always"}, "k1": {}, "r1": {}, "nope": {}}
}
JSON

aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot
for pair in c1:crash c2:clean c3:clean k1:long r1:long u1:crash; do
  id=${pair%:*}
  aos req "$R" kernel exec --name "$id" "$W/${pair#*:}" >"$W/setup" 2>&1 || bad_setup "exec-$id"
done
aos req "$R" kernel kill k1 >"$W/setup" 2>&1 || bad_setup kill-k1

python3 -I - "$R" >"$W/setup" 2>&1 <<'PY' || bad_setup wait-for-exits
import json
import subprocess
import sys
import time

cmd = ['aos', 'req', sys.argv[1], 'kernel', 'ls', '-j']
end = time.monotonic() + 5
last = {}
while (remaining := end - time.monotonic()) > 0:
    try:
        reply = subprocess.run(cmd, capture_output=True, text=True, timeout=remaining, check=True)
        rows = [json.loads(line) for line in reply.stdout.splitlines() if line.strip()]
    except subprocess.TimeoutExpired:
        break
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.stderr or exc.stdout or f'kernel ls -j exited {exc.returncode}')
    last = {row['id']: row['status'] for row in rows}
    if all(last.get(proc) == 'stopped' for proc in ('c1', 'c2', 'c3')):
        sys.exit(0)
    time.sleep(min(0.1, max(0, end - time.monotonic())))
sys.exit(f'c1 through c3 did not all stop within 5 s: {last}')
PY

table=$("$WATCH" "$R" "$POLICY")
chk table-exit "^$FINDINGS$" "$?"
verdict crash c1 down "$table"
verdict clean-on-failure c2 left "$table"
verdict clean-always c3 down "$table"
verdict killed k1 left "$table"
verdict running r1 ok "$table"
verdict missing nope missing "$table"
chk unlisted-ignored '^0$' "$(printf '%s\n' "$table" | grep -c $'^u1\t')"

"$WATCH" "$R" "$POLICY" -j >"$W/watch.jsonl"
chk json-exit "^$FINDINGS$" "$?"
json_check=$(python3 -I - "$W/watch.jsonl" 2>&1 <<'PY'
import json
import sys

with open(sys.argv[1], encoding='utf-8') as stream:
    rows = [json.loads(line) for line in stream]
if not all(isinstance(row, dict) for row in rows):
    sys.exit('expected one JSON object per line')
want = [('c1', 'down'), ('c2', 'left'), ('c3', 'down'), ('k1', 'left'), ('nope', 'missing'), ('r1', 'ok')]
got = [(row.get('id'), row.get('verdict')) for row in rows]
if got != want:
    sys.exit(f'expected {want!r}, got {got!r}')
print('ok')
PY
)
chk json-rows '^ok$' "$json_check"

AGENT=$R/kernel/procs/r1/agent
mkdir -p "$AGENT" >"$W/setup" 2>&1 || bad_setup status-folder
STATUS=$AGENT/status
MIDNIGHT=1767225600  # 2026-01-01T00:00:00Z
at() {
  AOS_WATCH_NOW=$((MIDNIGHT + $1)) "$WATCH" "$R" "$POLICY"
}

printf '%s\n' busy 'round: m1 llm since 2026-01-01T00:00:00Z step 1 deadline 2026-01-01T00:10:00Z' >"$STATUS"
verdict round-in-grace r1 ok "$(at $((600 + 30)))"
verdict round-overdue r1 overdue "$(at $((600 + 90)))"

printf '%s\n' busy 'compacting: before_llm hooks since 2026-01-01T00:00:00Z, asked 2026-01-01T00:00:00Z, gives up at 2026-01-01T00:05:00Z' >"$STATUS"
verdict compact-overdue r1 overdue "$(at 420)"

printf '%s\n' idle 'waiting: m2 (fixture)' >"$STATUS"
verdict waiting r1 stalled "$(at 420)"
printf '%s\n' idle 'parked: m3 (fixture)' >"$STATUS"
verdict parked r1 parked "$(at 420)"

printf '%s\n' '{"format":"watch.policy/0","procs":{}}' >"$W/bad.json"
bad=$("$WATCH" "$R" "$W/bad.json" 2>&1)
chk bad-policy-exit "^$BAD_ARGS$" "$?"
chk bad-policy-error '^error:' "$bad"

win=$R/kernel/procs/win
mkdir -p "$W/work" >"$W/setup" 2>&1 || bad_setup window-cwd
aos req "$R" kernel exec --name win --cwd "$W/work" "$H/src/fsm-text" >"$W/setup" 2>&1 || bad_setup exec-win
for i in {1..50}; do
  timeout 1 aos req "$win" agent status >"$W/setup" 2>&1 && break
  if [[ $i = 50 ]]; then bad_setup win-status; fi
  sleep 0.1
done

act_policy() {
  python3 -I -c '
import json, sys
proc, recipient = sys.argv[1:]
json.dump({"format": "watch.policy/1", "procs": {proc: {"restart": "on-failure"}},
           "notify": {"mail": recipient, "from": "aos-watch"},
           "budget": {"tries": 3, "window_sec": 600, "wait_sec": [0, 0, 0]}}, sys.stdout)
' "$1" "$2" >"$W/act.json"
}
act() { "$WATCH" "$R" "$W/act.json" --state "$S" --act; }
mail_count() {
  local letters
  letters=$(aos req "$win" agent mail ls --in --topic "watch:$1" -a -j) || { echo 'mail listing failed'; return 1; }
  printf '%s' "$letters" | awk 'END { print NR }'
}
proc_status() {
  timeout 1 aos req "$R" kernel ls -j | python3 -I -c '
import json, sys
for line in sys.stdin:
    row = json.loads(line)
    if row["id"] == sys.argv[1]:
        print(row["status"])
' "$1"
}
state_value() {
  python3 -I -c '
import json, sys
entry = json.load(sys.stdin)["procs"][sys.argv[1]]
key = sys.argv[2]
print(len(entry["starts"]) if key == "starts" else entry["incident"][key])
' "$1" "$2" <"$S"
}

S=$W/loop.state
act_policy c1 "$win"
for n in 1 2 3; do
  table=$(act)
  verdict "loop-down-$n" c1 down "$table"
  chk "loop-start-$n" "^$n$" "$(state_value c1 starts)"
  for i in {1..50}; do
    status=$(proc_status c1)
    [[ $status = stopped ]] && break
    sleep 0.1
  done
  chk "loop-stopped-$n" '^stopped$' "$status"
done
table=$(act)
chk gave-up-exit "^$FINDINGS$" "$?"
verdict gave-up c1 gave_up "$table"
chk gave-up-letter '^1$' "$(mail_count c1)"
table=$(act)
verdict gave-up-stays c1 gave_up "$table"
chk gave-up-no-extra-letter '^1$' "$(mail_count c1)"

# The manual-start case needs the latch left by the crash loop; the run started by hand must still be there when the watch looks.
cp "$W/long" "$W/crash" >"$W/setup" 2>&1 || bad_setup manual-target
aos req "$R" kernel start c1 >"$W/setup" 2>&1 || bad_setup manual-start
table=$(act)
chk manual-start-clears-latch $'^c1\tok\t' "$table"

S=$W/sleep.state
act_policy r1 "$win"
aos req "$R" kernel sleep r1 >"$W/setup" 2>&1 || bad_setup sleep-r1
table=$(act)
verdict sleeping-left r1 left "$table"
chk sleeping-not-started '^sleeping$' "$(proc_status r1)"

S=$W/locked.state
printf '%s\n' '{"format":"watch.state/1","procs":{}}' >"$S"
cp "$S" "$W/before-lock"
flock -n -F "$S.lock" sh -c 'touch "$1"; exec sleep 5' sh "$W/lock-ready" & lock_pid=$!
for i in {1..50}; do
  [[ -e "$W/lock-ready" ]] && break
  sleep 0.05
done
chk lock-ready '^yes$' "$(test -e "$W/lock-ready" && echo yes)"
locked=$(act 2>&1)
chk locked-exit '^0$' "$?"
chk locked-silent '^$' "$locked"
cmp -s "$S" "$W/before-lock"
chk locked-unchanged '^0$' "$?"
kill "$lock_pid" 2>/dev/null; wait "$lock_pid" 2>/dev/null

S=$W/retry.state
act_policy nope "$W/no-mail-root"
table=$(act 2>"$W/retry.err")
chk delivery-failure-exit "^$FINDINGS$" "$?"
chk delivery-failure '^! nope missing: not told:' "$(cat "$W/retry.err")"
chk delivery-stdout-clean '^0$' "$(printf '%s\n' "$table" | grep -c '^!')"
chk delivery-not-told '^False$' "$(state_value nope told)"
"$WATCH" "$R" "$W/act.json" --state "$W/retry-json.state" --act -j >"$W/retry.jsonl" 2>"$W/retry-json.err"
chk delivery-json-notice '^! nope missing: not told:' "$(cat "$W/retry-json.err")"
chk delivery-json-stdout '^ok$' "$(python3 -I -c '
import json, sys
rows = [json.loads(line) for line in open(sys.argv[1], encoding="utf-8")]
print("ok" if rows and all(isinstance(row, dict) for row in rows) else rows)
' "$W/retry.jsonl" 2>&1)"
act_policy nope "$win"
table=$(act)
verdict delivery-retry nope missing "$table"
chk delivery-retry-told '^True$' "$(state_value nope told)"
chk delivery-retry-letter '^1$' "$(mail_count nope)"

proc_facts() {
  timeout 2 aos req "$R" kernel ls -j | python3 -I -c '
import json, sys
proc, *keys = sys.argv[1:]
for line in sys.stdin:
    row = json.loads(line)
    if row["id"] == proc:
        print(*(row[key] for key in keys), sep="\t")
        break
else:
    sys.exit(f"{proc}: missing from kernel ls -j")
' "$@"
}

hung() {   # hung ID [notify]: launch the no-socket fixture and record its first since
  S=$W/$1.state
  python3 -I - "$1" "${2:-}" "$win" >"$W/act.json" 2>"$W/setup" <<'PY' || bad_setup hung-policy
import json, sys
proc, mode, recipient = sys.argv[1:]
json.dump({"format": "watch.policy/1", "procs": {proc: {"unresponsive": mode} if mode else {}},
           "notify": {"mail": recipient, "from": "aos-watch"},
           "budget": {"wait_sec": [0, 0, 0]},
           "timing": {"grace_sec": 0, "probe_gap_sec": 0, "probe_fails": 2, "overdue_grace_sec": 0}}, sys.stdout)
PY
  aos req "$R" kernel exec --name "$1" "$W/long" >"$W/setup" 2>&1 || bad_setup "exec-$1"
  since=$(proc_facts "$1" since 2>"$W/setup") || bad_setup "since-$1"
}

same_run() {   # same_run NAME ID EXPECTED-SINCE
  local got
  got=$(proc_facts "$2" status since)
  if [[ $got = running$'\t'"$3" ]]; then
    chk "$1" '^same run$' 'same run'
  else
    chk "$1" '^same run$' "expected running since $3, got $got"
  fi
}

restarted() {   # restarted NAME ID OLD-SINCE
  local got
  got=$(proc_facts "$2" status since)
  if [[ $got = running$'\t'?* && $got != running$'\t'"$3" ]]; then
    chk "$1" '^new run$' 'new run'
  else
    chk "$1" '^new run$' "old since $3, got $got"
  fi
}

no_pending() {
  python3 -I -c 'import json, sys; print("pending" not in json.load(sys.stdin)["procs"][sys.argv[1]])' "$1" <"$S"
}

hung h1
table=$(act)
verdict hung-first-probe h1 ok "$table"
same_run hung-first-not-restarted h1 "$since"
table=$(act)
restarted hung-restarted h1 "$since"
chk hung-starts '^1$' "$(state_value h1 starts)"
chk hung-no-pending '^True$' "$(no_pending h1)"

hung h2 notify
table=$(act)
table=$(act)
verdict hung-notify h2 unresponsive "$table"
same_run hung-notify-not-restarted h2 "$since"
chk hung-notify-letter '^1$' "$(mail_count h2)"

hung h3
agent=$R/kernel/procs/h3/agent
mkdir -p "$agent" >"$W/setup" 2>&1 || bad_setup paid-round-folder
began=$(date -u -d '10 seconds ago' +%FT%TZ)
due=$(date -u -d '600 seconds' +%FT%TZ)
printf '%s\n' busy "round: m1 llm since $began step 1 deadline $due" >"$agent/status"
table=$(act)
table=$(act)
verdict hung-paid-round h3 unresponsive "$table"
same_run hung-paid-round-not-restarted h3 "$since"

hung h4
table=$(act)
aos req "$R" kernel kill h4 >"$W/setup" 2>&1 || bad_setup manual-kill-h4
aos req "$R" kernel start h4 >"$W/setup" 2>&1 || bad_setup manual-start-h4
since=$(proc_facts h4 since 2>"$W/setup") || bad_setup since-manual-h4
table=$(act)
verdict hung-probe-reset h4 ok "$table"
same_run hung-manual-run-kept h4 "$since"

hung h5
printf '{"format":"watch.state/1","procs":{"h5":{"pending":{"do":"restart","since":"%s","at":%s}}}}\n' "$since" "$(date +%s)" >"$S"
aos req "$R" kernel kill h5 >"$W/setup" 2>&1 || bad_setup pending-kill-h5
stopped=$(proc_facts h5 status by ran)
chk pending-matches-kill '^yes$' "$(if [[ $stopped = stopped$'\t'kill$'\t'"$since" ]]; then echo yes; else printf '%s\n' "$stopped"; fi)"
table=$(act)
restarted pending-restarted h5 "$since"
chk pending-cleared '^True$' "$(no_pending h5)"
finish
