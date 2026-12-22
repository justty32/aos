# Checks stopped exec, copied setup, and publication of a staged proc.
. "$AOS_SPEC/test/kernel-lib.sh"
# The carrier cell keeps the cell short: this file runs only on the plain kernel.
if [[ -n ${KB_CARRIER:-} && $AOS_OBJ == "$KB_CARRIER" ]]; then exit 0; fi

P=$AOS_OBJ/kernel/procs
for id in s1 s2 s3.forking s3 nope; do
  [[ ! -e $P/$id && ! -L $P/$id ]] || fail "test id already in use: $id"
done
child c1
mkdir "$T/wd" || fail "make working folder"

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
' "$1"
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
if what == "stopped exec":
    since = row.get("since")
    good = (row.get("kind") == "exec" and row.get("status") == "stopped"
            and isinstance(since, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z", since)
            and not {"pid", "exit", "ran", "by"} & row.keys())
elif what == "copied setup":
    good = row.get("status") == "stopped" and all(row[key] == before[0][key] for key in ("target", "cwd", "log", "env"))
elif what == "staged":
    good = row.get("status") == "stopped" and row.get("staging") is True
elif what == "published":
    good = row.get("status") == "stopped" and "staging" not in row
elif what == "started":
    good = row.get("status") == "running"
else:
    sys.exit(f"unknown row check: {what}")
if not good:
    sys.exit(f"{what}: unexpected row {row!r}; previous rows: {before!r}")
PY
}

kc exec --stopped --name s1 --cwd "$T/wd" --log log.txt --env FOO=kept "$T/c1"
[[ $RC == 0 && $OUT == s1 ]] || fail "stopped exec: exit $RC, stdout '$OUT'"
original=$(row s1) || fail "list s1"
check "stopped exec" "$original"
sleep 1
[[ ! -e $T/env-s1 ]] || fail "stopped exec ran s1"

kc exec --stopped --like s1 --name s2
[[ $RC == 0 && $OUT == s2 ]] || fail "exec like s1: exit $RC, stdout '$OUT'"
copied=$(row s2) || fail "list s2"
check "copied setup" "$copied" "$original"

kc exec --stopped --like s1 "$T/c1"; no "like with a target"
want "$RC" 2 "like with a target exit code"
kc exec --stopped --like nope; no "like an unknown proc"
want "$RC" 1 "like an unknown proc exit code"
kc exec --staging "$T/c1"; no "staging without stopped"
want "$RC" 2 "staging without stopped exit code"
kc exec --stopped --like s1 --cwd "$P/s1"; no "cwd inside the original instance"
want "$RC" 1 "cwd inside the original instance exit code"

kc exec --stopped --like s1 --staging --name s3.forking
[[ $RC == 0 && $OUT == s3.forking ]] || fail "staged exec: exit $RC, stdout '$OUT'"
staged=$(row s3.forking) || fail "list s3.forking"
check "staged" "$staged"
kc start s3.forking; no "start before publication"
want "$RC" 1 "start before publication exit code"
[[ $OUT == *staging* ]] || fail "start refusal does not name staging: $OUT"
kids="$kids s3"
kc rename s3.forking s3; ok "publish by rename"
published=$(row s3) || fail "list the published proc"
check "published" "$published"
kc start s3; ok "start the published proc"
started=$(row s3) || fail "list the started proc"
check "started" "$started"
exit 0
