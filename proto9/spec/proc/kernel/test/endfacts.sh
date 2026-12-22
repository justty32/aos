# Checks kernel end facts and conditional start and kill on a test-owned proc.
. "$AOS_SPEC/test/kernel-lib.sh"
# The carrier cell keeps the cell short: this file runs only on the plain kernel.
if [[ -n ${KB_CARRIER:-} && $AOS_OBJ == "$KB_CARRIER" ]]; then exit 0; fi

id=decl-test-$$-endfacts
child c1
mv "$T/c1/.exec" "$T/c1/serve" || fail "keep the child server"
# The first run cannot exit before its running row has been read.
cat > "$T/c1/.exec" <<'SH' || fail "write child target"
#!/bin/sh
# Wait for the first run's release marker, or serve requests on later runs.
dir=${0%/*}
[ ! -e "$dir/end-first" ] || exec "$dir/serve"
while [ ! -e "$dir/end-first" ]; do sleep 0.05; done
exit 3
SH
chmod +x "$T/c1/.exec" || fail "make child target executable"

row() {
  kc ls -j
  [[ $RC == 0 ]] || fail "ls -j: $OUT"
  printf '%s\n' "$OUT" | python3 -I -c '
import json
import sys

rows = [j for j in map(json.loads, sys.stdin) if j["id"] == sys.argv[1]]
if len(rows) != 1:
    sys.exit(f"{sys.argv[1]}: expected one row, found {len(rows)}")
print(json.dumps(rows[0], sort_keys=True))
' "$id"
}

since() {
  python3 -I -c 'import json, sys; print(json.loads(sys.argv[1])["since"])' "$1"
}

check() {
  local what=$1
  shift
  python3 -I - "$what" "$@" <<'PY' || fail "$what"
import json
import re
import sys

what = sys.argv[1]
row, *before = map(json.loads, sys.argv[2:])


def running(row):
    since = row.get("since")
    return (row.get("kind") == "exec" and row.get("status") == "running"
            and isinstance(since, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z", since)
            and type(row.get("pid")) is int and row["pid"] > 0 and not {"exit", "by", "ran"} & row.keys())


if what in ("first run", "restart", "conditional start"):
    good = running(row) and all(row["since"] != prev["since"] for prev in before)
elif what == "self exit":
    since, ran = row.get("since"), row.get("ran")
    good = (row.get("status") == "stopped" and row.get("by") == "self" and row.get("exit") == 3
            and ran == before[0]["since"] and isinstance(since, str) and since > ran and "pid" not in row)
elif what in ("kill", "conditional kill"):
    code = row.get("exit")
    good = (row.get("status") == "stopped" and row.get("by") == "kill"
            and (type(code) is int or isinstance(code, str) and code.startswith("SIG")))
elif what == "sleep":
    good = row.get("status") == "sleeping" and row.get("by") == "sleep"
else:
    sys.exit(f"unknown row check: {what}")
if not good:
    sys.exit(f"{what}: unexpected row {row!r}; previous rows: {before!r}")
PY
}

# The first run has a timestamp and PID but no end facts.
kc exec --name "$id" "$T/c1"
[[ $RC == 0 && $OUT == "$id" ]] || fail "exec: exit $RC, stdout '$OUT'"
first=$(row) || fail "list the first run"
check "first run" "$first"
stale=$(since "$first") || fail "read since from the first run"

# Release the first run and wait for the kernel to record its exit.
touch "$T/c1/end-first" || fail "release the first run"
for ((n=0; n<60; n++)); do
  [[ $(status "$id") != stopped ]] || break
  sleep 0.05
done
ended=$(row) || fail "list the self-ended run"
check "self exit" "$ended" "$first"

kc start "$id"; ok "start after self exit"
restarted=$(row) || fail "list the restarted child"
check "restart" "$restarted" "$first" "$ended"
kc kill "$id"; ok "kill the restarted child"
killed=$(row) || fail "list the killed child"
check "kill" "$killed"
kc start "$id"; ok "start before sleep"
kc sleep "$id"; ok "sleep the child"
sleeping=$(row) || fail "list the sleeping child"
check "sleep" "$sleeping"

# A stale condition fails without changing the row; the current one acts.
kc start --if-since "$stale" "$id"; no "start with stale since"
want "$RC" 1 "stale start exit code"
[[ $OUT == *since* ]] || fail "stale start reason does not name since: $OUT"
unchanged=$(row) || fail "list after stale start"
want "$unchanged" "$sleeping" "row after stale start"
current=$(since "$sleeping") || fail "read since of the sleeping child"
kc start --if-since "$current" "$id"; ok "start with current since"
started=$(row) || fail "list after conditional start"
check "conditional start" "$started"

kc kill --if-since "$stale" "$id"; no "kill with stale since"
want "$RC" 1 "stale kill exit code"
[[ $OUT == *since* ]] || fail "stale kill reason does not name since: $OUT"
unchanged=$(row) || fail "list after stale kill"
want "$unchanged" "$started" "row after stale kill"
current=$(since "$started") || fail "read since of the running child"
kc kill --if-since "$current" "$id"; ok "kill with current since"
killed=$(row) || fail "list after conditional kill"
check "conditional kill" "$killed"
exit 0
