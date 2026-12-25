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
table=$(AOS_WATCH_NOW=$began act 2>&1)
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
chk recovered-not-sent '^! gone recovered: not told:' "$(act 2>&1)"
mv "$box/agent/away" "$box/agent/mail"
act >/dev/null
chk recovered-sent-later '^1$' "$(letters 'gone recovered')"
act >/dev/null
chk recovered-once '^1$' "$(letters 'gone recovered')"

# A damaged state file does not stop the watch: it is moved aside, told of once, and said on stderr until a person removes it.
aos req "$R" kernel exec --name lv "$W/long" >"$W/setup" 2>&1 || bad_setup exec-lv
aos req "$R" kernel exec --stopped --name dn "$W/dies" >"$W/setup" 2>&1 || bad_setup exec-dn
aos req "$R" kernel start dn >"$W/setup" 2>&1
runs() { awk 'END {print NR}' "$R/kernel/procs/dn/runs"; }
ended() { for i in {1..50}; do [[ $(fact dn status) = stopped ]] && break; sleep 0.1; done; }
damaged() {   # damaged CASE: the policy for lv and dn, with its own state file
  S=$W/dmg-$1.state
  python3 -I -c '
import json, sys
json.dump({"format": "watch.policy/1", "procs": {"dn": {}, "lv": {}}, "notify": {"mail": sys.argv[1], "from": "aos-watch"},
           "budget": {"tries": 3, "window_sec": 600, "wait_sec": [0, 0, 0]}, "timing": {"grace_sec": 100000}}, sys.stdout)
' "$box" >"$W/act.json"
}
same() { cmp -s "$1" "$2" && echo same || echo differs; }
parsed() { python3 -I -c 'import json, sys; d = json.load(open(sys.argv[1])); print(d["format"], "damaged" in d)' "$S" 2>&1; }
said() { printf '%s\n' "$1" | grep -c '^! state-file damaged:'; }

for c in empty cut format; do
  damaged "$c"
  case $c in
    empty) : >"$S" ;;
    cut) printf '{"format":' >"$S" ;;
    format) printf '{"format":"watch.state/0","procs":{}}\n' >"$S" ;;
  esac
  cp "$S" "$W/dmg-$c.before"
  ended
  err=$(aos-watch "$R" "$W/act.json" --state "$S" 2>&1 >/dev/null)
  chk "damaged-look-said-$c" '^1$' "$(said "$err")"
  chk "damaged-look-untouched-$c" '^same$' "$(same "$S" "$W/dmg-$c.before")"
  chk "damaged-look-not-moved-$c" '^absent$' "$([[ -e $S.bad ]] && echo present || echo absent)"
  chk "damaged-look-no-letter-$c" '^0$' "$(letters "$S")"
  was=$(runs)
  table=$(act 2>"$W/dmg.err"); rc=$?
  ended
  chk "damaged-exit-$c" '^[01]$' "$rc"
  chk "damaged-row-$c" $'^lv\tok\t' "$table"
  chk "damaged-said-$c" '^1$' "$(said "$(cat "$W/dmg.err")")"
  chk "damaged-kept-$c" '^same$' "$(same "$S.bad" "$W/dmg-$c.before")"
  chk "damaged-new-state-$c" '^watch.state/1 True$' "$(parsed)"
  chk "damaged-started-$c" "^$((was + 1))$" "$(runs)"
  for n in 2 3; do
    err=$(act 2>&1 >/dev/null)
    chk "damaged-said-again-$c-$n" '^1$' "$(said "$err")"
    chk "damaged-one-letter-$c-$n" '^1$' "$(letters "$S")"
  done
  rm "$S.bad"
  err=$(act 2>&1 >/dev/null)
  chk "damaged-cleared-quiet-$c" '^0$' "$(said "$err")"
  chk "damaged-cleared-state-$c" '^watch.state/1 False$' "$(parsed)"
done

damaged held
: >"$S"
mv "$box/agent/mail" "$box/agent/away"
chk damaged-not-told '^! state-file damaged: not told:' "$(act 2>&1)"
mv "$box/agent/away" "$box/agent/mail"
act >/dev/null 2>&1
chk damaged-sent-later '^1$' "$(letters "$S")"
act >/dev/null 2>&1
chk damaged-sent-once '^1$' "$(letters "$S")"

# A proc its kernel could not wake after a restart is told of once, after grace; the watch never starts it.
R=$W/r2
trap 'kill "$door" 2>/dev/null; aos-shutdown "$W/r" >/dev/null 2>&1; aos-shutdown "$W/r2" >/dev/null 2>&1; true' EXIT
cat >"$W/noted" <<'SH'
#!/bin/sh
echo run >>"$AOS_PROC_SELF/runs"
exec sleep 300
SH
chmod +x "$W/noted"
up() {   # up ID STATUS: wait until the kernel answers with that status
  for i in {1..50}; do [[ $(fact "$1" status 2>/dev/null) = "$2" ]] && return 0; sleep 0.1; done
  echo "$1 did not become $2" >>"$W/setup"; return 1
}
tried() {   # tried ID: wait until a wake of it has failed
  for i in {1..50}; do [[ $(fact "$1" unwoken 2>/dev/null) != - ]] && return 0; sleep 0.1; done
  echo "$1: no failed wake" >>"$W/setup"; return 1
}
ran() { awk 'END {print NR}' "$R/kernel/procs/$1/runs"; }
noted() {   # noted ID: run a proc with its own copy of the target, and wait for its first run
  cp "$W/noted" "$W/t-$1"
  aos req "$R" kernel exec --name "$1" "$W/t-$1" >"$W/setup" 2>&1 || bad_setup "exec-$1"
  for i in {1..50}; do [[ -s $R/kernel/procs/$1/runs ]] && return; sleep 0.1; done
  bad_setup "run-$1"
}
unwoken() {   # unwoken NAME ID...: the policy for these procs, with its own state file
  S=$W/$1.state; shift
  python3 -I -c '
import json, sys
mail, *procs = sys.argv[1:]
json.dump({"format": "watch.policy/1", "procs": {p: {} for p in procs}, "notify": {"mail": mail, "from": "aos-watch"},
           "timing": {"grace_sec": 60}}, sys.stdout)
' "$box" "$@" >"$W/act.json"
}
look() { AOS_WATCH_NOW=$((T + $1)) act; }
aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot-r2
for p in wk1 wk2 sl kl; do noted "$p"; done
aos req "$R" kernel kill kl >"$W/setup" 2>&1 || bad_setup kill-kl
aos-shutdown "$R" >"$W/setup" 2>&1 || bad_setup shutdown-r2
chmod -x "$W/t-wk1" "$W/t-wk2"
aos-boot "$R" >"$W/setup" 2>&1 || bad_setup reboot-r2
tried wk1 && tried wk2 && up sl running || bad_setup not-woken
aos req "$R" kernel sleep sl >"$W/setup" 2>&1 && up sl sleeping || bad_setup sleep-sl

unwoken unwoken wk1 wk2 sl kl
T=$(date +%s)
for n in 0 30; do
  chk "unwoken-grace-$n" $'^wk1\tleft\t' "$(look "$n")"
  chk "unwoken-grace-quiet-$n" '^0$' "$(letters 'aos-watch: wk1 ')"
done
chk unwoken-told $'^wk1\tnot_woken\t' "$(look 90)"
chk unwoken-one-letter '^1$' "$(letters 'wk1 not_woken')"
table=$(look 150)
chk unwoken-stays $'^wk1\tnot_woken\t' "$table"
chk unwoken-still-one-letter '^1$' "$(letters 'wk1 not_woken')"
chk unwoken-not-run '^1$' "$(ran wk1)"
chk unwoken-not-started '^0$' "$(state wk1 'len(e.get("starts", []))')"
chk unwoken-still-asleep '^sleeping$' "$(fact wk1 status)"
chk unwoken-asleep-left $'^sl\tleft\t' "$table"
chk unwoken-killed-left $'^kl\tleft\t' "$table"
chk unwoken-asleep-quiet '^0$' "$(letters 'aos-watch: sl ')"
chk unwoken-killed-quiet '^0$' "$(letters 'aos-watch: kl ')"

unwoken unwoken-open wk1
printf '{"format":"watch.state/1","procs":{"wk1":{"incident":{"what":"unresponsive","at":%s,"told":true}}}}\n' "$T" >"$S"
chk unwoken-open-left $'^wk1\tleft\t' "$(look 0)"
chk unwoken-open-not-closed '^0$' "$(letters 'wk1 recovered')"
chk unwoken-open-kept '^unresponsive$' "$(state wk1 '(e.get("incident") or {}).get("what")')"

unwoken unwoken wk1 wk2 sl kl
chmod +x "$W/t-wk1"
aos req "$R" kernel start wk1 >"$W/setup" 2>&1 && up wk1 running || bad_setup start-wk1
chk unwoken-runs-again $'^wk1\tok\t' "$(look 210)"
chk unwoken-recovered '^1$' "$(letters 'wk1 recovered')"
chk unwoken-mark-gone '^False$' "$(state wk1 '"unwoken_at" in e')"

# A proc put to sleep by "kernel sleep" whose wake fails is not woken either.
chmod -x "$W/t-sl"
aos req "$R" kernel wake sl >"$W/setup" 2>&1 && bad_setup wake-sl-ran
chk unwoken-slept-by '^sleeping/sleep$' "$(fact sl status)/$(fact sl by)"
unwoken unwoken-slept sl
T=$(date +%s)
chk unwoken-slept-grace $'^sl\tleft\t' "$(look 0)"
chk unwoken-slept-told $'^sl\tnot_woken\t' "$(look 90)"

# The same after a kernel that was cut off: the row says no "by".
noted wk3
# once ended by itself, exit 0, and is to be started at every boot
printf '#!/bin/sh\nexec sleep 2\n' >"$W/t-once"; chmod +x "$W/t-once"
aos req "$R" kernel exec --name once --boot-behavior always "$W/t-once" >"$W/setup" 2>&1 && up once stopped || bad_setup exec-once
chmod -x "$W/t-once"
kpid=$(cat "$R/kernel/pid")
[[ $kpid =~ ^[1-9][0-9]*$ ]] && cat "/proc/$kpid/cmdline" "/proc/$kpid/environ" | tr '\0' '\n' | grep -Fq -- "$R" || bad_setup kernel-pid
pid=$(fact wk3 pid)
[[ $pid =~ ^[1-9][0-9]*$ ]] && tr '\0' '\n' <"/proc/$pid/environ" | grep -Fxq -- "AOS_PROC_SELF=$R/kernel/procs/wk3" || bad_setup wk3-pid
kill -9 "$kpid" "$pid"
chmod -x "$W/t-wk3"
for i in {1..50}; do kill -0 "$kpid" 2>/dev/null || break; sleep 0.1; done
aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot-cut
tried wk3 && up wk3 sleeping && tried once || bad_setup cut-not-woken
chk unwoken-cut-no-by '^-$' "$(fact wk3 by)"
unwoken unwoken-cut wk3
T=$(date +%s)
chk unwoken-cut-grace $'^wk3\tleft\t' "$(look 0)"
chk unwoken-cut-told $'^wk3\tnot_woken\t' "$(look 90)"
chk unwoken-cut-one-letter '^1$' "$(letters 'wk3 not_woken')"
chk unwoken-cut-not-run '^1$' "$(ran wk3)"
# One that ended by itself before and that its kernel could not start at a boot is not woken either.
chk unwoken-self-by '^sleeping/self/0$' "$(fact once status)/$(fact once by)/$(fact once exit)"
unwoken unwoken-self once
chk unwoken-self-grace $'^once\tleft\t' "$(look 0)"
chk unwoken-self-told $'^once\tnot_woken\t' "$(look 90)"
finish
