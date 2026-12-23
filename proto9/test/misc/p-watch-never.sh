#!/usr/bin/env bash
# p-watch-never.sh checks aos-watch's "restart": "never": a down or unresponsive proc is told of by letter and never started or killed.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init watch-never "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r; K1=$R/kernel/procs/k1
door=
T=$'\t'

on_root() {   # on_root PID DIR
  [[ $1 =~ ^[1-9][0-9]*$ ]] &&
    tr '\0' '\n' 2>/dev/null <"/proc/$1/environ" | grep -Fxq -- "AOS_PROC_SELF=$2"
}
cleanup() {   # every script run records its pid in runs
  local f pid
  for f in "$R"/kernel/procs/*/runs "$K1"/kernel/procs/*/runs; do
    for pid in $(cat "$f" 2>/dev/null); do on_root "$pid" "${f%/runs}" && kill -9 "$pid" 2>/dev/null; done
  done
  [[ $door ]] && kill "$door" 2>/dev/null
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
  finish; exit 1
}
wait_for() {
  local end=$((SECONDS + 10))
  until "$@"; do (( SECONDS < end )) || return 1; sleep 0.1; done
}

# A mail door that takes letters and keeps one JSON object per line in ROOT/letters.
cat >"$W/door" <<'PY'
import os, socket, sys
root = sys.argv[1]
sys.path.insert(0, os.environ['AOS_HOME'] + '/lib/base/req')
import aos_wire
s = socket.socket(socket.AF_UNIX)
os.chdir(root + '/agent/mail/door')
s.bind('.sock')
s.listen(16)
while True:
    c = s.accept()[0]
    got = b''
    while b := c.recv(65536):
        got += b
    if b'"' in got:
        with open(root + '/letters', 'ab') as f:
            f.write(got.split(b'\n', 1)[1].strip() + b'\n')
    try:
        c.sendall(aos_wire.trailer(0))
    except OSError:
        pass
    c.close()
PY
box=$W/box
mkdir -p "$box/agent/mail/door/spool"
: >"$box/letters"
python3 "$W/door" "$box" >"$W/setup" 2>&1 & door=$!
wait_for test -S "$box/agent/mail/door/.sock" || bad_setup door

# Every target appends its pid to runs, so a start nobody asked for shows.
cat >"$W/crash" <<'SH'
#!/bin/sh
echo $$ >>"$AOS_PROC_SELF/runs"
[ -e "$AOS_PROC_SELF/fixed" ] && exec sleep 300
exit 3
SH
cat >"$W/clean" <<'SH'
#!/bin/sh
echo $$ >>"$AOS_PROC_SELF/runs"
exit 0
SH
cat >"$W/long" <<'SH'
#!/bin/sh
echo $$ >>"$AOS_PROC_SELF/runs"
exec sleep 300
SH
chmod +x "$W/crash" "$W/clean" "$W/long"

row() {   # row K ID KEY...: those values of the proc's row in kernel ls -j, "-" for an absent key
  timeout 5 aos req "$1" kernel ls -j | python3 -I -c '
import json, sys
for line in sys.stdin:
    row = json.loads(line)
    if row["id"] == sys.argv[1]:
        print(*(row.get(k, "-") for k in sys.argv[2:]))
' "${@:2}"
}
is() { [[ $(row "$1" "$2" status) = "$3" ]]; }
runs() { awk 'END {print NR}' "${2:-$R}/kernel/procs/$1/runs" 2>/dev/null; }
ran_once() { [[ -s $2/kernel/procs/$1/runs ]]; }
facts() { echo "$(row "$R" "$1" status since pid ran by) runs=$(runs "$1")"; }   # the kernel's record and the target's own
add() {   # add ID TARGET [K]: run it and wait for its first run
  local k=${3:-$R}
  aos req "$k" kernel exec --name "$1" "$W/$2" >"$W/setup" 2>&1 || bad_setup "exec-$1"
  wait_for ran_once "$1" "$k" || bad_setup "run-$1"
}
ended() {   # ended ID TARGET: a run that ends at once, which makes exec or start answer with an error
  aos req "$R" kernel exec --stopped --name "$1" "$W/$2" >"$W/setup" 2>&1 || bad_setup "exec-$1"
  aos req "$R" kernel start "$1" >"$W/setup" 2>&1
  wait_for ran_once "$1" "$R" && wait_for is "$R" "$1" stopped || bad_setup "end-$1"
}
policy() {   # policy NAME PROCS-JSON [TIMING-JSON]: the policy and state file the next passes use
  P=$W/$1.json; S=$W/$1.state
  python3 -I -c '
import json, sys
mail, procs, timing = sys.argv[1:]
json.dump({"format": "watch.policy/1", "procs": json.loads(procs), "notify": {"mail": mail, "from": "aos-watch"},
           "budget": {"tries": 3, "window_sec": 600, "wait_sec": [0, 0, 0]},
           "timing": json.loads(timing)}, sys.stdout)
' "$box" "$2" "${3:-{\"grace_sec\": 100000\}}" >"$P"
  : >"$box/letters"
}
look() { timeout 60 aos-watch "$R" "$P" --state "$S" --act 2>&1; }
dry() { timeout 60 aos-watch "$R" "$P" --state "$S" 2>&1; }
letters() { grep -c "aos-watch: $1\"" "$box/letters"; }   # letters "ID WHAT"
all_letters() { awk 'END {print NR}' "$box/letters"; }
text() {   # text "ID WHAT": the text of the last such letter
  grep "aos-watch: $1\"" "$box/letters" | tail -n 1 | python3 -I -c 'import json, sys; print(json.loads(sys.stdin.read())["text"])'
}
state() {   # state ID EXPRESSION: a Python expression over e, the proc's entry in the state file
  python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1]))["procs"][sys.argv[2]]; print(eval(sys.argv[3]))' "$S" "$1" "$2"
}
NEVER='{"restart": "never"}'

aos-boot "$R" >"$W/setup" 2>&1 || bad_setup boot

# A crash: one letter, nothing started, no budget used, and the letter's command starts it.
ended c1 crash
was=$(facts c1)
chk crash-setup '^stopped .* self runs=1$' "$was"
policy crash "{\"c1\": $NEVER}"
table=$(dry)
chk dry-down "^c1${T}down${T}by self exit 3 " "$table"
chk dry-no-letter '^0$' "$(all_letters)"
chk dry-no-state '^absent$' "$([[ -e $S ]] && echo present || echo absent)"
table=$(look); rc=$?
chk crash-down "^c1${T}down${T}by self exit 3 " "$table"
chk crash-exit '^1$' "$rc"
for n in 2 3 4 5; do chk "crash-still-down-$n" "^c1${T}down${T}" "$(look)"; done
chk crash-one-letter '^1/1$' "$(letters 'c1 down')/$(all_letters)"
chk crash-not-started '^same$' "$([[ $(facts c1) = "$was" ]] && echo same || echo "was $was, now $(facts c1)")"
chk crash-state '^down 0 0 False$' "$(state c1 '"%s %d %d %s" % (e["incident"]["what"], len(e.get("starts", [])), e["tries"]["used"], e.get("gave_up", False))')"
said=$(text 'c1 down')
chk letter-reason "^Kernel $R, proc c1: down\\. Detail: by self exit 3 ran .*Watch: not started: the policy says never\\." "$said"
chk letter-command "because its policy says \"restart\": \"never\"\\. To start it: aos req $R kernel start c1\$" "$said"
echo "LETTER $said"
command=${said##*To start it: }
touch "$R/kernel/procs/c1/fixed"
timeout 20 $command >"$W/setup" 2>&1
chk letter-command-starts '^0$' "$?"
wait_for is "$R" c1 running
chk started-by-letter "^c1${T}ok${T}" "$(look)"
chk recovered-one '^1$' "$(letters 'c1 recovered')"
chk recovered-says 'down has ended' "$(text 'c1 recovered')"
look >/dev/null
chk recovered-once '^1/1$' "$(letters 'c1 down')/$(letters 'c1 recovered')"

# Killed by a signal from outside.
add s1 long
pid=$(row "$R" s1 pid)
on_root "$pid" "$R/kernel/procs/s1" && kill -9 "$pid" >"$W/setup" 2>&1 || bad_setup kill-s1
wait_for is "$R" s1 stopped || bad_setup s1-stopped
was=$(facts s1)
policy signal "{\"s1\": $NEVER}"
chk signal-down "^s1${T}down${T}by self exit " "$(look)"
chk signal-letter '^1$' "$(letters 's1 down')"
chk signal-not-started '^same$' "$([[ $(facts s1) = "$was" ]] && echo same || echo "was $was, now $(facts s1)")"

# Exit 0, and a stop by command, are left.
ended e0 clean
add kc long
aos req "$R" kernel kill kc >"$W/setup" 2>&1 || bad_setup kill-kc
was="$(facts e0); $(facts kc)"
policy left "{\"e0\": $NEVER, \"kc\": $NEVER}"
table=$(look); rc=$?
chk exit0-left "e0${T}left${T}by self exit 0 " "$table"
chk killed-left "kc${T}left${T}by kill " "$table"
chk left-quiet '^0 0$' "$rc $(all_letters)"
chk left-not-started '^same$' "$([[ "$(facts e0); $(facts kc)" = "$was" ]] && echo same || echo "was $was")"

# Unresponsive: told once, the same run goes on.
HUNG='{"grace_sec": 0, "probe_gap_sec": 0, "probe_fails": 2, "overdue_grace_sec": 0}'
for mode in alone notify; do
  id=h-$mode
  add "$id" long
  was=$(facts "$id")
  if [[ $mode = alone ]]; then policy "$id" "{\"$id\": $NEVER}" "$HUNG"
  else policy "$id" "{\"$id\": {\"restart\": \"never\", \"unresponsive\": \"notify\"}}" "$HUNG"; fi
  look >/dev/null
  chk "hung-$mode" "^$id${T}unresponsive${T}" "$(look)"
  chk "hung-$mode-again" "^$id${T}unresponsive${T}" "$(look)"
  chk "hung-$mode-one-letter" '^1/1$' "$(letters "$id unresponsive")/$(all_letters)"
  chk "hung-$mode-action" 'Watch: not restarted: the policy says never\.' "$(text "$id unresponsive")"
  chk "hung-$mode-same-run" '^same$' "$([[ $(facts "$id") = "$was" ]] && echo same || echo "was $was, now $(facts "$id")")"
done

# Refused policies: nothing is run.
ended x1 crash
was=$(facts x1)
policy refused '{"x1": {"restart": "never", "unresponsive": "restart"}}'
for how in dry look; do
  said=$($how); rc=$?
  chk "refused-$how" "^2 error: aos-watch: .*unresponsive for proc 'x1' cannot be restart when its restart is never\$" "$rc $said"
done
policy bad '{"x1": {"restart": "no"}}'
said=$(look); rc=$?
chk bad-value "^2 error: aos-watch: .*restart for proc 'x1' must be on-failure, always or never\$" "$rc $said"
chk refused-nothing-started '^same$' "$([[ $(facts x1) = "$was" ]] && echo same || echo "was $was, now $(facts x1)")"

# A restart left unfinished from before the policy said never: the watch killed the run, so it is down, not left.
add p1 long
since=$(row "$R" p1 since)
policy pending "{\"p1\": $NEVER}"
printf '{"format":"watch.state/1","procs":{"p1":{"pending":{"do":"restart","since":"%s","at":%s},"incident":{"what":"unresponsive","at":%s,"told":true}}}}\n' \
  "$since" "$(date +%s)" "$(date +%s)" >"$S"
aos req "$R" kernel kill p1 >"$W/setup" 2>&1 || bad_setup kill-p1
was=$(facts p1)
chk pending-matches-kill "^stopped .* $since kill runs=1\$" "$was"
cp "$S" "$W/pending.before"
chk pending-dry "^p1${T}down${T}killed by this watch" "$(dry)"
chk pending-dry-untouched '^same$' "$(cmp -s "$S" "$W/pending.before" && echo same || echo differs)"
chk pending-down "^p1${T}down${T}killed by this watch for a restart that was not finished\$" "$(look)"
chk pending-gone '^False down$' "$(state p1 '"%s %s" % ("pending" in e, e["incident"]["what"])')"
chk pending-down-again "^p1${T}down${T}killed by this watch" "$(look)"
chk pending-letters '^1/0$' "$(letters 'p1 down')/$(letters 'p1 recovered')"
chk pending-not-started '^same$' "$([[ $(facts p1) = "$was" ]] && echo same || echo "was $was, now $(facts p1)")"
python3 -I -c 'import json, sys; p = json.load(open(sys.argv[1])); p["procs"]["p1"] = {}; json.dump(p, open(sys.argv[1], "w"))' "$P"
chk pending-back-down "^p1${T}down${T}killed by this watch" "$(look)"
wait_for is "$R" p1 running      # the checks below say what went wrong
chk pending-back-started '^2$' "$(runs p1)"
chk pending-back-ok "^p1${T}ok${T}" "$(look)"
chk pending-back-done '^False 1$' "$(state p1 '"killed" in e') $(letters 'p1 recovered')"

# A latch from before stays: nothing is started.
ended g1 crash
was=$(facts g1)
policy latch "{\"g1\": $NEVER}"
printf '{"format":"watch.state/1","procs":{"g1":{"gave_up":true,"incident":{"what":"gave_up","at":%s,"told":true}}}}\n' "$(date +%s)" >"$S"
chk latch-gave-up "^g1${T}gave_up${T}" "$(look)"
chk latch-quiet '^0$' "$(all_letters)"
chk latch-not-started '^same$' "$([[ $(facts g1) = "$was" ]] && echo same || echo "was $was, now $(facts g1)")"

# In the same file a proc without never is started as before, and its being down is not told of.
ended n1 crash
ended d1 crash
was=$(facts n1)
policy mixed "{\"d1\": {}, \"n1\": $NEVER}"
table=$(look)
chk mixed-default-down "^d1${T}down${T}" "$table"
chk mixed-never-down "^n1${T}down${T}" "$table"
wait_for is "$R" d1 stopped || bad_setup d1-stopped
chk mixed-default-started '^2 1$' "$(runs d1) $(state d1 'len(e.get("starts", []))')"
chk mixed-default-no-incident '^False 0$' "$(state d1 '"incident" in e') $(letters 'd1 down')"
chk mixed-never-not-started '^same$' "$([[ $(facts n1) = "$was" ]] && echo same || echo "was $was, now $(facts n1)")"
chk mixed-never-told '^1$' "$(letters 'n1 down')"

# A letter that cannot be sent is sent by a later pass.
ended m1 crash
policy late "{\"m1\": $NEVER}"
mv "$box/agent/mail" "$box/agent/away"
chk mail-not-told '^! m1 down: not told:' "$(look)"
mv "$box/agent/away" "$box/agent/mail"
look >/dev/null
look >/dev/null
chk mail-sent-later '^1 1$' "$(letters 'm1 down') $(runs m1)"

# A second crash before the watch looked again is a new outage, told of by its own letter.
ended c2 crash
policy twice "{\"c2\": $NEVER}"
look >/dev/null
aos req "$R" kernel start c2 >"$W/setup" 2>&1      # it ends at once again, so the answer is an error
ran_twice() { [[ $(runs c2) = 2 ]] && is "$R" c2 stopped; }
wait_for ran_twice || bad_setup c2-second-crash
chk twice-down "^c2${T}down${T}" "$(look)"
chk twice-two-letters '^2 0$' "$(letters 'c2 down') $(letters 'c2 recovered')"
look >/dev/null
chk twice-still-two '^2 2 0$' "$(letters 'c2 down') $(runs c2) $(state c2 'len(e.get("starts", []))')"

# A down letter never sent is dropped when the policy starts the proc again: it would say that it is never started.
ended m2 crash
policy unsent "{\"m2\": $NEVER}"
mv "$box/agent/mail" "$box/agent/away"
chk unsent-not-told '^! m2 down: not told:' "$(look)"
python3 -I -c 'import json, sys; p = json.load(open(sys.argv[1])); p["procs"]["m2"] = {}; json.dump(p, open(sys.argv[1], "w"))' "$P"
mv "$box/agent/away" "$box/agent/mail"
touch "$R/kernel/procs/m2/fixed"
chk unsent-started "^m2${T}down${T}" "$(look)"
wait_for is "$R" m2 running
chk unsent-ok "^m2${T}ok${T}" "$(look)"
chk unsent-no-letter '^2 0 False$' "$(runs m2) $(all_letters) $(state m2 '"incident" in e')"

# <kernel> and <proc> are filled in the down letter only.
policy other "{\"gone\": $NEVER}"
python3 -I -c 'import json, sys; p = json.load(open(sys.argv[1])); p["advice"] = {"missing": "Keep <kernel> <proc>"}; json.dump(p, open(sys.argv[1], "w"))' "$P"
look >/dev/null
chk other-advice-unchanged 'Keep <kernel> <proc>$' "$(text 'gone missing')"

# Unknown exit: a run its kernel took back after a restart, then ended.
aos req "$R" kernel exec --name k1 "$H/src/kernel" >"$W/setup" 2>&1 || bad_setup exec-k1
wait_for test -S "$K1/.sock" || bad_setup k1-socket
add u1 long "$K1"
kpid=$(cat "$K1/kernel/pid" 2>"$W/setup") && on_root "$kpid" "$K1" || bad_setup k1-pid
kill -9 "$kpid" >"$W/setup" 2>&1 || bad_setup cut-k1
wait_for is "$R" k1 stopped || bad_setup k1-stopped
aos req "$R" kernel start k1 >"$W/setup" 2>&1 || bad_setup start-k1
wait_for is "$K1" u1 running || bad_setup u1-taken-back
pid=$(row "$K1" u1 pid)
on_root "$pid" "$K1/kernel/procs/u1" && kill -9 "$pid" >"$W/setup" 2>&1 || bad_setup kill-u1
wait_for is "$K1" u1 stopped || bad_setup u1-stopped
chk unknown-exit-setup '^self -$' "$(row "$K1" u1 by exit)"
policy unknown "{\"u1\": $NEVER}"
chk unknown-exit-down "^u1${T}down${T}by self exit - " "$(timeout 60 aos-watch "$K1" "$P" --state "$S" --act 2>&1)"
chk unknown-exit-letter "To start it: aos req $K1 kernel start u1\$" "$(text 'u1 down')"
chk unknown-exit-not-started '^stopped 1$' "$(row "$K1" u1 status) $(runs u1 "$K1")"
# Its kernel is cut and started again with the proc staying down: the same outage, no second letter.
since=$(row "$K1" u1 since)
kpid=$(cat "$K1/kernel/pid" 2>"$W/setup") && on_root "$kpid" "$K1" || bad_setup k1-pid-again
kill -9 "$kpid" >"$W/setup" 2>&1 || bad_setup cut-k1-again
wait_for is "$R" k1 stopped || bad_setup k1-stopped-again
aos req "$R" kernel start k1 >"$W/setup" 2>&1 || bad_setup start-k1-again
wait_for is "$K1" u1 stopped || bad_setup u1-after-restart
chk restart-since-kept '^same$' "$([[ $(row "$K1" u1 since) = "$since" ]] && echo same || echo "was $since, now $(row "$K1" u1 since)")"
chk restart-still-down "^u1${T}down${T}" "$(timeout 60 aos-watch "$K1" "$P" --state "$S" --act 2>&1)"
chk restart-one-letter '^1 1$' "$(letters 'u1 down') $(runs u1 "$K1")"

# A healthy agent listed this way.
aos req "$R" kernel exec --name ag --cwd "$W/work" "$H/src/fsm-text" >"$W/setup" 2>&1 || bad_setup exec-ag
agent_ready() { timeout 5 aos req "$R/kernel/procs/ag" agent status >"$W/setup" 2>&1; }
wait_for agent_ready || bad_setup ag-ready
policy agent '{"ag": {"restart": "never", "unresponsive": "notify"}}' '{}'
said=$(dry); rc=$?
chk agent-dry "^0 ag${T}ok${T}-\$" "$rc $said"
echo "DRY rc=$rc $said"
said=$(look); rc=$?
chk agent-act "^0 ag${T}ok${T}-\$" "$rc $said"
echo "ACT rc=$rc $said"
chk agent-quiet '^0$' "$(all_letters)"
finish
