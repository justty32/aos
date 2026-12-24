#!/usr/bin/env bash
# p-ping.sh checks aos-ping on a scratch tree: the count, one letter when a proc stops answering and one when it answers again, stops on purpose, bad lists.
# Tree: r / snd (the agent that sends), rcv and rcv2 (agents that receive; no notify hook, so no model), sub (kernel under r) and plain programs.
# A fake proc serves PROC/.sock and answers only while <work>/up/<id> is there.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init ping "$1" "$2"
W=$(realpath -m -- "$W") || exit 1
rm -rf "$W"; mkdir -p "$W/work" "$W/up"
R=$W/r; SND=$R/kernel/procs/snd; RCV=$R/kernel/procs/rcv; RCV2=$R/kernel/procs/rcv2; SUB=$R/kernel/procs/sub
PING=$H/bin/aos-ping
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
die() { fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; finish; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
eq() { if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want %s\n  got  %s\n' "$2" "$3" | sed 's/^/  | /'; fi; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
row() {   # row KERNEL ID KEY: a value of the proc's row in ls -j ("-": no such key)
  timeout 10 aos req "$1" kernel ls -j | python3 -I -c 'import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if d["id"] == sys.argv[1]: print(d.get(sys.argv[2], "-"))' "$2" "$3"; }
is() { [ "$(row "$1" "$2" status)" = "$3" ]; }
start_one() {   # start_one KERNEL ID TARGET: exec it, and for an agent or a fake wait for its sock
  out=$(timeout 30 aos req "$1" kernel exec --name "$2" --cwd "$W/work" "$3" 2>&1) || die "exec-$2" "$out"
}
letters() { timeout 10 aos req "$1" agent mail ls --in -a -j; }
letter() {   # letter AGENT TITLE KEY: that key of every received letter with that title; KEY "count": how many there are
  letters "$1" | python3 -I -c 'import json, sys
title, key = sys.argv[1:]
got = [d for d in map(json.loads, sys.stdin) if d.get("title") == title]
print(len(got) if key == "count" else "\n".join(str(d.get(key)) for d in got))' "$2" "$3"; }
total() { letters "$1" | wc -l; }
state() { python3 -I -c 'import json, sys; print(json.dumps(json.load(open(sys.argv[1])), sort_keys=True))' "$W/$1.json.state.json" 2>&1; }
list() { printf '%s\n' "$2" >"$W/$1.json"; }      # list NAME JSON
ping() {   # ping NAME: one pass over $W/NAME.json, sent by snd -> out, rc, err
  out=$(timeout 90 "$PING" "$R" "$W/$1.json" --from "$SND" 2>"$W/err"); rc=$?; err=$(cat "$W/err")
}
said() { printf '%s\n' "$out" | awk -F'\t' -v n="$1" '$1 == n {print $2}'; }

cat >"$W/long" <<'SH'
#!/bin/sh
exec sleep 300
SH
cat >"$W/crash" <<'SH'
#!/bin/sh
sleep 1.5
exit 3
SH
cat >"$W/fake" <<PY
#!/usr/bin/env python3
# fake: a proc that takes requests and answers them only while its file in up/ is there.
import os, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, '$H/lib/base')
import aos_path
import aos_serve
proc = os.environ['AOS_PROC_SELF']
up = os.path.join('$W/up', os.path.basename(proc))
def answer(argv, stdin, out):
    end = time.monotonic() + 20
    while not os.path.exists(up) and time.monotonic() < end:
        time.sleep(0.05)
    return 0 if os.path.exists(up) else 1
aos_serve.serve(os.path.join(proc, '.sock'), answer, 'fake')
while True:
    time.sleep(60)
PY
chmod +x "$W/long" "$W/crash" "$W/fake"

out=$(aos-boot "$R" 2>&1) || die boot "$out"
for n in snd rcv rcv2; do
  start_one "$R" "$n" "$H/src/fsm-text"
  upto 20 timeout 5 aos req "$R/kernel/procs/$n" agent status || die "up-$n" "$(aos req "$R" kernel ls -l)"
done
for x in "$RCV" "$RCV2"; do
  out=$(aos req "$x" agent llm set "$H/lib/llm/fake-llm" 2>&1) || die llm "$out"
  out=$(aos req "$x" agent hook new_mail rm mail_notify 2>&1) || die hook "$out"
done
for n in fk th; do start_one "$R" "$n" "$W/fake"; upto 10 test -S "$R/kernel/procs/$n/.sock" || die "sock-$n" "$(row "$R" "$n" status)"; done

# two passes without a letter, the third sends one, the fourth none; then it answers again
list main "{\"tell\": \"$RCV\", \"procs\": [\"snd\", \"fk\"], \"fails\": 3, \"wait\": 1}"
T='aos-ping: fk does not answer'; B='aos-ping: fk answers again'
ping main
eq first-pass "0 [] ok no answer (1 of 3)" "$rc [$err] $(said snd) $(said fk)"
eq first-no-letter 0 "$(total "$RCV")"
eq first-state '{"fk": {"fails": 1}}' "$(state main)"
ping main
eq second-pass "0 no answer (2 of 3)" "$rc $(said fk)"
eq second-no-letter 0 "$(total "$RCV")"
ping main
eq third-pass "0 [] told" "$rc [$err] $(said fk)"
eq third-one-letter '1 1' "$(total "$RCV") $(letter "$RCV" "$T" count)"
eq letter-from "$SND" "$(letter "$RCV" "$T" from)"
body=$(letter "$RCV" "$T" text)
chk letter-asked "^Asked: $R/kernel/procs/fk\$" "$body"
chk letter-count 'No answer 3 time\(s\) in a row\. The last ask said: timed out after 1 s' "$body"
chk letter-kernel '^its kernel says: status running$' "$body"
chk letter-look "^To look: aos req $R kernel ls -l\$" "$body"
chk letter-start "aos req $R kernel start fk\$" "$body"
eq told-state '{"fk": {"fails": 3, "told": true}}' "$(state main)"
ping main
eq fourth-pass "0 told" "$rc $(said fk)"
eq fourth-no-letter 1 "$(total "$RCV")"
touch "$W/up/fk"
ping main
eq back-pass "0 [] ok" "$rc [$err] $(said fk)"
eq back-one-letter '2 1' "$(total "$RCV") $(letter "$RCV" "$B" count)"
eq back-state '{}' "$(state main)"
inode=$(stat -c %i "$W/main.json.state.json")
ping main
eq quiet-after 2 "$(total "$RCV")"
eq unchanged-state-not-written "$inode" "$(stat -c %i "$W/main.json.state.json")"

# stopped on purpose: killed, asleep, never run
for n in kl sl; do start_one "$R" "$n" "$W/long"; done
out=$(aos req "$R" kernel kill kl 2>&1) || die kill-kl "$out"
out=$(aos req "$R" kernel sleep sl 2>&1) || die sleep-sl "$out"
out=$(aos req "$R" kernel exec --stopped --name nr "$W/long" 2>&1) || die exec-nr "$out"
list purpose "{\"tell\": \"$RCV\", \"procs\": [\"kl\", \"sl\", \"nr\"], \"wait\": 1}"
for n in 1 2 3; do
  ping purpose
  eq "purpose-$n" '0 stopped on purpose,stopped on purpose,stopped on purpose' "$rc $(said kl),$(said sl),$(said nr)"
done
eq purpose-no-letter 2 "$(total "$RCV")"
eq purpose-no-state absent "$([ -e "$W/purpose.json.state.json" ] && echo present || echo absent)"

# told, then stopped by hand: the mark stays, and "answers again" still comes
list told "{\"tell\": \"$RCV\", \"procs\": [\"th\"], \"fails\": 1, \"wait\": 1}"
ping told
eq told-first "0 told 1" "$rc $(said th) $(letter "$RCV" 'aos-ping: th does not answer' count)"
out=$(aos req "$R" kernel kill th 2>&1) || die kill-th "$out"
ping told
eq told-killed "0 stopped on purpose" "$rc $(said th)"
eq told-killed-state '{"th": {"fails": 0, "told": true}}' "$(state told)"
eq told-killed-no-letter 3 "$(total "$RCV")"
touch "$W/up/th"
out=$(aos req "$R" kernel start th 2>&1) || die start-th "$out"
upto 10 test -S "$R/kernel/procs/th/.sock" || die th-sock "$(row "$R" th status)"
ping told
eq told-back "0 ok 1" "$rc $(said th) $(letter "$RCV" 'aos-ping: th answers again' count)"
eq told-back-state '{}' "$(state told)"

# a proc that crashed and stays down
start_one "$R" cr "$W/crash"
upto 20 is "$R" cr stopped || die crash-ends "$(row "$R" cr status)"
list crash "{\"tell\": \"$RCV\", \"procs\": [\"cr\"], \"wait\": 1}"
ping crash; ping crash
eq crash-quiet "no answer (2 of 3) 0" "$(said cr) $(letter "$RCV" 'aos-ping: cr does not answer' count)"
ping crash
eq crash-told "0 told 1" "$rc $(said cr) $(letter "$RCV" 'aos-ping: cr does not answer' count)"
chk crash-kernel-word '^its kernel says: status stopped, by self, exit 3' "$(letter "$RCV" 'aos-ping: cr does not answer' text)"

# another receiver for one name; a proc the kernel does not have, and a kernel that is not there
was=$(total "$RCV")
list other "{\"tell\": \"$RCV\", \"procs\": [{\"nosuch\": \"$RCV2\"}, {\"nokern/x\": \"$RCV2\"}], \"fails\": 1, \"wait\": 1}"
ping other
eq other-pass "0 [] told told" "$rc [$err] $(said nosuch) $(said nokern/x)"
eq other-receiver "2 $was" "$(total "$RCV2") $(total "$RCV")"
chk other-no-proc "^its kernel $R has no proc nosuch\$" "$(letter "$RCV2" 'aos-ping: nosuch does not answer' text)"
chk other-no-kernel "^its kernel $R/kernel/procs/nokern does not answer: " "$(letter "$RCV2" 'aos-ping: nokern/x does not answer' text)"

# the sender from AOS_AGENT_SELF alone
list env "{\"tell\": \"$RCV2\", \"procs\": [\"envone\"], \"fails\": 1, \"wait\": 1}"
out=$(AOS_AGENT_SELF=$SND timeout 90 "$PING" "$R" "$W/env.json" 2>"$W/err"); rc=$?
eq env-sender "0 told $SND" "$rc $(said envone) $(letter "$RCV2" 'aos-ping: envone does not answer' from)"

# a letter that cannot be sent: exit 1, not marked, tried again
list lost "{\"tell\": \"$W/nobody\", \"procs\": [\"lost\"], \"fails\": 1, \"wait\": 1}"
ping lost
eq unsent-exit "1 no answer (1 of 1)" "$rc $(said lost)"
chk unsent-said '^error: aos-ping: .*the letter was not sent: ' "$err"
eq unsent-state '{"lost": {"fails": 1}}' "$(state lost)"
ping lost
eq unsent-again "1 no answer (2 of 1)" "$rc $(said lost)"
list lost "{\"tell\": \"$RCV2\", \"procs\": [\"lost\"], \"fails\": 1, \"wait\": 1}"
ping lost
eq unsent-then-sent "0 told 1" "$rc $(said lost) $(letter "$RCV2" 'aos-ping: lost does not answer' count)"

# the state file: a damaged one is said once and written anew; a name no longer listed is dropped
list st "{\"tell\": \"$RCV\", \"procs\": [\"snd\"], \"wait\": 1}"
printf '{' >"$W/st.json.state.json"
ping st
eq damaged-state '0 ok 1 {}' "$rc $(said snd) $(grep -c 'starting from an empty state' "$W/err") $(state st)"
printf '{"zz": {"fails": 2}}\n' >"$W/st.json.state.json"
ping st
eq unlisted-dropped '0 [] {}' "$rc [$err] $(state st)"

# bad arguments and lists: 2, one error line, nothing on stdout
bad() {   # bad NAME CMD...
  local name=$1; shift
  out=$("$@" 2>"$W/err"); rc=$?
  eq "$name" "2 [] 1" "$rc [$out] $(grep -c '^error: aos-ping: ' "$W/err")"
}
i=0
for j in '{' '[]' '{"procs": ["snd"]}' "{\"tell\": \"rel\", \"procs\": []}" "{\"tell\": \"$RCV\", \"procs\": \"snd\"}" \
         "{\"tell\": \"$RCV\", \"procs\": [\"a//b\"]}" "{\"tell\": \"$RCV\", \"procs\": [\"a/..\"]}" "{\"tell\": \"$RCV\", \"procs\": [\".\"]}" \
         "{\"tell\": \"$RCV\", \"procs\": [7]}" "{\"tell\": \"$RCV\", \"procs\": [], \"fails\": 0}" "{\"tell\": \"$RCV\", \"procs\": [], \"wait\": 0}" \
         "{\"tell\": \"$RCV\", \"procs\": [], \"fail\": 1}"; do
  i=$((i+1)); list "bad$i" "$j"
  bad "bad-list-$i" "$PING" "$R" "$W/bad$i.json" --from "$SND"
done
bad bad-no-list-file "$PING" "$R" "$W/none.json" --from "$SND"
bad bad-relative-root "$PING" r "$W/st.json" --from "$SND"
bad bad-no-sender env -u AOS_AGENT_SELF "$PING" "$R" "$W/st.json"

# a kernel under a kernel: the name a/b, its row read from a
start_one "$R" sub "$H/src/kernel"
upto 20 test -S "$SUB/.sock" || die sub-up "$(aos req "$R" kernel ls -l)"
start_one "$SUB" nf "$W/fake"
upto 10 test -S "$SUB/kernel/procs/nf/.sock" || die nf-sock "$(row "$SUB" nf status)"
list nest "{\"tell\": \"$RCV\", \"procs\": [\"sub\", \"sub/nf\"], \"fails\": 1, \"wait\": 1}"
ping nest
eq nested-pass "0 [] ok told" "$rc [$err] $(said sub) $(said sub/nf)"
body=$(letter "$RCV" 'aos-ping: sub/nf does not answer' text)
chk nested-kernel-word '^its kernel says: status running$' "$body"
chk nested-look "^To look: aos req $SUB kernel ls -l\$" "$body"
chk nested-start "aos req $SUB kernel start nf\$" "$body"
touch "$W/up/nf"
ping nest
eq nested-back "0 ok 1" "$rc $(said sub/nf) $(letter "$RCV" 'aos-ping: sub/nf answers again' count)"

# on a real timer of the sender: no --from, the state file is written and the letter is the sender's
list timer "{\"tell\": \"$RCV2\", \"procs\": [\"tm\"], \"fails\": 2, \"wait\": 1}"
out=$(timeout 30 aos req "$SND" agent timer add --name ping --every 1s -t 30 -- "$PING" "$R" "$W/timer.json" 2>&1) || die timer-add "$out"
upto 30 test -s "$W/timer.json.state.json"; eq timer-state-written 0 $?
told() { [ "$(letter "$RCV2" 'aos-ping: tm does not answer' count)" = 1 ]; }
upto 40 told; eq timer-letter 0 $?
eq timer-letter-from "$SND" "$(letter "$RCV2" 'aos-ping: tm does not answer' from)"
sleep 3
eq timer-one-letter 1 "$(letter "$RCV2" 'aos-ping: tm does not answer' count)"
chk timer-state-told '"told": true' "$(state timer)"
aos req "$SND" agent timer rm ping >/dev/null 2>&1
finish
