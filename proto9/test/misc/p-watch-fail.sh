#!/usr/bin/env bash
# p-watch-fail.sh checks aos-watch when a start or a letter fails: the budget, a restart cut short, and what is sent again.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init watch-fail "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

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
  exit 1
}

fact() {   # fact ID KEY: one value of the proc's row in kernel ls -j
  timeout 5 aos req "$R" kernel ls -j | python3 -I -c '
import json, sys
for line in sys.stdin:
    row = json.loads(line)
    if row["id"] == sys.argv[1]:
        print(row.get(sys.argv[2], "-"))
' "$1" "$2"
}

state() {   # state ID EXPRESSION: a Python expression over e, the proc's entry in the state file
  python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1]))["procs"][sys.argv[2]]; print(eval(sys.argv[3]))' "$S" "$1" "$2"
}

policy() {   # policy ID [MAIL-ROOT]: the policy for one proc, no waits between starts
  S=$W/$1.state
  python3 -I -c '
import json, sys
proc, mail = sys.argv[1:]
json.dump({"format": "watch.policy/1", "procs": {proc: {}}, "notify": {"mail": mail, "from": "aos-watch"} if mail else {},
           "budget": {"tries": 3, "window_sec": 600, "wait_sec": [0, 0, 0]},
           "timing": {"grace_sec": 0, "probe_gap_sec": 0, "probe_fails": 1, "overdue_grace_sec": 0}}, sys.stdout)
' "$1" "${2:-}" >"$W/act.json"
}
act() { aos-watch "$R" "$W/act.json" --state "$S" --act; }

cat >"$W/dies" <<'SH'
#!/bin/sh
echo run >>"$AOS_PROC_SELF/runs"
exit 3
SH
cat >"$W/long" <<'SH'
#!/bin/sh
exec sleep 300
SH
chmod +x "$W/dies" "$W/long"
aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot

# A proc that ends as soon as it starts uses up the budget like any other, instead of being started for ever.
aos req "$R" kernel exec --stopped --name d1 "$W/dies" >"$W/setup" 2>&1 || bad_setup exec-d1
aos req "$R" kernel start d1 >"$W/setup" 2>&1
[[ $(fact d1 by)/$(fact d1 exit) = self/3 ]] || bad_setup d1
policy d1
for n in 1 2 3; do
  chk "dies-at-once-$n" $'^d1\tdown\t' "$(act)"
  chk "dies-at-once-counted-$n" "^$n$" "$(state d1 'len(e.get("starts", []))')"
done
chk dies-at-once-gave-up $'^d1\tgave_up\t' "$(act)"
chk dies-at-once-told-of '^gave_up$' "$(state d1 '(e.get("incident") or {}).get("what")')"
act >/dev/null
chk dies-at-once-runs '^4$' "$(awk 'END {print NR}' "$R/kernel/procs/d1/runs")"

# A restart whose start is refused after the kill is tried again, not taken for a stop someone asked for.
cp "$W/long" "$W/stuck"
aos req "$R" kernel exec --name s1 "$W/stuck" >"$W/setup" 2>&1 || bad_setup exec-s1
policy s1
sleep 0.1
chmod -x "$W/stuck"
table=$(act)
chk refused-start $'^s1\tunresponsive\tthe guarded start did not succeed' "$table"
[[ $(fact s1 status)/$(fact s1 by) = stopped/kill ]] || bad_setup s1-killed
chk refused-start-again $'^s1\tunresponsive\t' "$(act)"
chk refused-start-pending '^True$' "$(state s1 '"pending" in e')"
chmod +x "$W/stuck"
chk refused-start-restarted $'^s1\tunresponsive\trestarted after 1 failed' "$(act)"
chk refused-start-runs '^running$' "$(fact s1 status)"
chk refused-start-done '^False$' "$(state s1 '"pending" in e')"

# The same, never startable again: the budget ends it and says so.
aos req "$R" kernel exec --name s2 "$W/stuck" >"$W/setup" 2>&1 || bad_setup exec-s2
policy s2
sleep 0.1
chmod -x "$W/stuck"
for n in 1 2 3; do act >/dev/null; done
chk refused-start-gave-up $'^s2\tgave_up\t' "$(act)"
chk refused-start-told-of '^gave_up$' "$(state s2 '(e.get("incident") or {}).get("what")')"
finish
