#!/usr/bin/env bash
# p-watch-fail.sh checks aos-watch when a start or a letter fails: the budget, a restart cut short, and what is sent again.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init watch-fail "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'chmod u+w "$W/ro" 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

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

# A try that cannot be recorded is not made: with the state file's folder read-only, nothing is started.
aos req "$R" kernel exec --stopped --name u1 "$W/dies" >"$W/setup" 2>&1 || bad_setup exec-u1
aos req "$R" kernel start u1 >"$W/setup" 2>&1
policy u1
mkdir "$W/ro"; S=$W/ro/state
echo '{}' >"$S"; : >"$S.lock"
chmod a-w "$W/ro"
act >/dev/null 2>&1; rc=$?
chmod u+w "$W/ro"
sleep 0.5
chk unwritable-state-exit '^2$' "$rc"
chk unwritable-state-no-start '^1$' "$(awk 'END {print NR}' "$R/kernel/procs/u1/runs")"

# A hung proc is not killed when the budget allows no start after it.
aos req "$R" kernel exec --name b1 "$W/long" >"$W/setup" 2>&1 || bad_setup exec-b1
policy b1
sed -i 's/"tries": 3/"tries": 0/' "$W/act.json"
sleep 0.1
was=$(fact b1 since)/$(fact b1 pid)
chk spent-budget-said $'^b1\tunresponsive\tnot restarted: start budget exhausted' "$(act)"
chk spent-budget-running '^running$' "$(fact b1 status)"
chk spent-budget-same-run '^same$' "$([[ $(fact b1 since)/$(fact b1 pid) = "$was" ]] && echo same || echo "was $was")"

# A clock stepped back: a start or a failed probe recorded in the future does not hold anything up.
aos req "$R" kernel exec --stopped --name c1 "$W/dies" >"$W/setup" 2>&1 || bad_setup exec-c1
aos req "$R" kernel start c1 >"$W/setup" 2>&1
policy c1
sed -i 's/"wait_sec": \[0, 0, 0\]/"wait_sec": [0, 600, 600]/' "$W/act.json"
began=$(date +%s)
AOS_WATCH_NOW=$began act >/dev/null
sleep 0.5
AOS_WATCH_NOW=$((began - 3600)) act >/dev/null
sleep 0.5
chk clock-back-start '^3$' "$(awk 'END {print NR}' "$R/kernel/procs/c1/runs")"
aos req "$R" kernel exec --name c2 "$W/long" >"$W/setup" 2>&1 || bad_setup exec-c2
policy c2
sed -i 's/"probe_gap_sec": 0/"probe_gap_sec": 30/; s/"probe_fails": 1/"probe_fails": 2/' "$W/act.json"
began=$(date +%s)
AOS_WATCH_NOW=$began act >/dev/null
AOS_WATCH_NOW=$((began - 3600)) act >/dev/null
chk clock-back-probe '^2$' "$(state c2 'e.get("fails")')"

# A recipient that hangs for some passes gets one letter, not one a pass; its letters are counted in the file the fake door writes.
cat >"$W/door" <<'PY'
#!/usr/bin/env python3
# door ROOT: a mail door at ROOT that takes letters, saves them in ROOT/letters and answers only while ROOT/hang is absent.
import os, socket, sys, threading, time
root = sys.argv[1]
sys.path.insert(0, os.environ['AOS_HOME'] + '/lib/base/req')
import aos_wire
s = socket.socket(socket.AF_UNIX)
os.chdir(root + '/agent/mail/door')
s.bind('.sock')
s.listen(16)
def serve(c):
    got = b''
    while b := c.recv(65536):
        got += b
    if b'"' in got:
        with open(root + '/letters', 'ab') as f:
            f.write(got.split(b'\n', 1)[1].strip() + b'\n')
    while os.path.exists(root + '/hang'):
        time.sleep(0.05)
    try:
        c.sendall(aos_wire.trailer(0))
    except OSError:
        pass
    c.close()
while True:
    threading.Thread(target=serve, args=(s.accept()[0],), daemon=True).start()
PY
box=$W/box
mkdir -p "$box/agent/mail/door/spool"
touch "$box/hang"
python3 "$W/door" "$box" >"$W/door.log" 2>&1 & door=$!
trap 'kill "$door" 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
for i in {1..50}; do [[ -S $box/agent/mail/door/.sock ]] && break; sleep 0.1; done
letters() { grep -c "$1" "$box/letters"; }
began=$(date +%s)
policy gone "$box"
table=$(AOS_WATCH_NOW=$began act)
chk hang-not-told '^! gone missing: not told:' "$table"
for n in 60 120; do AOS_WATCH_NOW=$((began + n)) act >/dev/null; done
chk hang-one-letter '^1$' "$(letters 'gone missing')"
rm "$box/hang"
chk hang-sent-again '^gone'$'\t''missing' "$(AOS_WATCH_NOW=$((began + 700)) act)"
chk hang-two-letters '^2$' "$(letters 'gone missing')"
AOS_WATCH_NOW=$((began + 1400)) act >/dev/null
chk told-once '^2$' "$(letters 'gone missing')"

# "recovered" that could not be sent is sent by a later pass.
aos req "$R" kernel exec --name gone "$W/long" >"$W/setup" 2>&1 || bad_setup exec-gone
mkdir -p "$R/kernel/procs/gone/agent"
sed -i 's/"grace_sec": 0/"grace_sec": 100000/' "$W/act.json"
mv "$box/agent/mail" "$box/agent/away"
chk recovered-not-sent '^! gone recovered: not told:' "$(act)"
mv "$box/agent/away" "$box/agent/mail"
act >/dev/null
chk recovered-sent-later '^1$' "$(letters 'gone recovered')"
act >/dev/null
chk recovered-once '^1$' "$(letters 'gone recovered')"
finish
