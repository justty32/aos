#!/usr/bin/env bash
# mail.sh: harness mail-v2: a letter needs only id/from/to/title; any other key (status too) passes and round-trips; send has no --status.
# Boots a root of its own at <work>/r with two plain agents, a and b (src/human, no model configured), and mails between them.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init mail "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
for x in a b; do
  out=$(aos req "$R" kernel exec --name $x --log $x.log "$H/src/human" 2>&1) || die exec-$x "$out"
  for i in $(seq 100); do aos req "$R/kernel/procs/$x" agent status >/dev/null 2>&1 && break; sleep 0.1; done
done
A=$R/kernel/procs/a; B=$R/kernel/procs/b
mail() { local p=$1; shift; aos req "$p" agent mail "$@"; }
count() { mail "$1" ls -a 2>&1 | grep -c .; }
waitn() {   # waitn AGENT N: poll up to 15 s until the mailbox lists N letters
  for i in $(seq 150); do [ "$(count "$1")" -ge "$2" ] && return 0; sleep 0.1; done; return 1; }
put() { printf '%s' "$2" | mail "$1" put 2>&1; }

# (a) put: id/from/to/title only
put "$B" '{"id":1,"from":"/x/y","to":"'"$B"'","title":"plain"}' >/dev/null; rc=$?
chk put-min-rc '^0$' "$rc"
chk ls-no-at $'^1\tin\tnew\t/x/y\t-\tplain$' "$(mail "$B" ls)"
chk show-no-at '^title: plain' "$(mail "$B" show --keep 1)"
chk show-no-at-no-local '^0$' "$(mail "$B" show --keep 1 | grep -c '^at local:')"
chk show-letter-keys-first '^id: 1$' "$(mail "$B" show --keep 1 | head -1)"
# help one level up has the flags of send
chk help-send-flags '^send .*--topic T.*--keep.*-j' "$(aos help "$B" agent mail 2>&1)"
# (b) put: a letter carrying "status"
put "$B" '{"id":2,"from":"/x/y","to":"'"$B"'","title":"st","status":"DONE"}' >/dev/null; rc=$?
chk put-status-rc '^0$' "$rc"
chk show-status-kept '"status": "DONE"' "$(mail "$B" show --keep -j 2)"
# (g) put refuses a missing title or to
out=$(put "$B" '{"id":3,"from":"/x/y","to":"'"$B"'"}'); rc=$?
chk put-no-title '^[^0]' "$rc"
out=$(put "$B" '{"id":3,"from":"/x/y","title":"t"}'); rc=$?
chk put-no-to '^[^0]' "$rc"
chk put-refused-count '^2$' "$(count "$B")"
# (c) send without --status
out=$(echo body | mail "$A" send --to "$B" hello 2>&1); rc=$?
chk send-nostatus-rc '^0$' "$rc"
waitn "$B" 3 || die send-arrived "$(mail "$B" ls -a)"
chk send-title 'hello' "$(mail "$B" show --keep 3)"
# (d) --status is an unknown flag
out=$(mail "$A" send --status DONE --to "$B" x 2>&1 </dev/null); rc=$?
chk send-status-rc '^2$' "$rc"
# (e) arbitrary keys round-trip
J='{"title":"rich","text":"t","obj":{"k":[1,{"z":null}],"s":"é"},"arr":[1,"two",[3]],"zz":"unk","status":"X"}'
out=$(printf '%s' "$J" | mail "$A" send --to "$B" -j 2>&1); rc=$?
chk send-j-rc '^0$' "$rc"
waitn "$B" 4 || die rich-arrived "$(mail "$B" ls -a)"
got=$(mail "$B" show --keep -j 4)
ok=$(printf '%s' "$got" | python3 -c 'import json,sys; g=json.load(sys.stdin); w=json.loads(sys.argv[1]); print(all(g.get(k)==v for k,v in w.items()) and g["from"]==sys.argv[2])' "$J" "$A")
chk roundtrip '^True$' "$ok"
chk show-plain-keys 'zz: unk' "$(mail "$B" show --keep 4)"
# (f) refused: id/from/at; to twice; to in JSON alone
n=$(count "$B")
for k in id from at; do
  out=$(echo '{"title":"t","'$k'":"1"}' | mail "$A" send --to "$B" -j 2>&1); rc=$?
  chk "send-j-$k-refused" '^1$' "$rc"
done
out=$(echo '{"title":"t","to":"'"$B"'"}' | mail "$A" send --to "$B" -j 2>&1); rc=$?
chk send-to-twice '^1$' "$rc"
sleep 1
chk refused-nothing-sent "^$n\$" "$(count "$B")"
out=$(echo '{"title":"viajson","to":"'"$B"'"}' | mail "$A" send -j 2>&1); rc=$?
chk send-json-to-rc '^0$' "$rc"
waitn "$B" $((n+1)) || die json-to-arrived "$(mail "$B" ls -a)"
chk json-to-arrived 'viajson' "$(mail "$B" ls)"
# (h) re letter: "re" is the other side's id, not a number of this mailbox
num() {   # num AGENT TITLE: the number of the first received letter with that title
  mail "$1" ls -a -j | python3 -c 'import json,sys; print(next((r["n"] for r in map(json.loads, sys.stdin)
if r["dir"] == "in" and r["title"] == sys.argv[1]), ""))' "$2"; }
waitt() {   # waitt AGENT TITLE: poll up to 15 s until a letter with that title is received
  for i in $(seq 150); do [ -n "$(num "$1" "$2")" ] && return 0; sleep 0.1; done; die "arrived-$2" "$(mail "$1" ls -a)"; }
snd() { local p=$1; shift; mail "$p" send "$@" </dev/null | tail -1; }
reline() { mail "$1" show --keep "$2" | grep '^re letter:'; }
recount() { mail "$1" show --keep "$2" | grep -c '^re letter:'; }
bnext=$(mail "$B" ls -a -j | python3 -c 'import json,sys; print(max(json.loads(l)["n"] for l in sys.stdin) + 1)')
id=0; i=0
while [ "$id" -le "$bnext" ] && [ $i -lt 30 ]; do i=$((i+1)); id=$(snd "$A" --to "$A" filler$i); waitt "$A" filler$i; done
qid=$(snd "$A" --to "$B" QUESTION2); waitt "$B" QUESTION2; qn=$(num "$B" QUESTION2)
ans=$(snd "$B" --re "$qn" --keep answer)
u=$ans; i=0
while [ "$u" -lt "$qid" ] && [ $i -lt 40 ]; do i=$((i+1)); u=$(snd "$B" --to "$A" --keep UNRELATED); done
chk re-setup "^$qid\$" "$u"
chk re-sent "^re letter: #$qn QUESTION2\$" "$(reline "$B" "$ans")"
chk re-sent-not-unrelated '^0$' "$(mail "$B" show --keep "$ans" | grep -c UNRELATED)"
got=$(snd "$B" --re "$qn" --to "$B" --keep answer2)
chk re-sent-elsewhere "^re letter: #$qn QUESTION2\$" "$(reline "$B" "$got")"
got=$(echo '{"title":"hand","re":'"$qid"'}' | mail "$B" send --to "$A" --keep -j | tail -1)
chk re-hand "^re letter: #$qn QUESTION2\$" "$(reline "$B" "$got")"
got=$(echo '{"title":"handb","re":'"$qid"'}' | mail "$B" send --to "$B" --keep -j | tail -1)
chk re-hand-wrong-to '^0$' "$(recount "$B" "$got")"
kept=$(snd "$A" --to "$B" --keep KEPT); waitt "$B" KEPT
snd "$B" --re "$(num "$B" KEPT)" reply-kept >/dev/null; waitt "$A" reply-kept
chk re-received "^re letter: #$kept KEPT\$" "$(reline "$A" "$(num "$A" reply-kept)")"
put "$A" '{"id":1,"from":"/x/y","to":"'"$A"'","title":"stray","re":'"$kept"'}' >/dev/null
chk re-received-other-from '^0$' "$(recount "$A" "$(num "$A" stray)")"
put "$A" '{"id":2,"from":"/x/y","to":"'"$A"'","title":"bounced","re":'"$kept"',"peer_note":"bounce"}' >/dev/null
chk re-received-peer-note "^re letter: #$kept KEPT\$" "$(reline "$A" "$(num "$A" bounced)")"
mail "$B" rm "$qn" >/dev/null
chk re-gone '^0$' "$(recount "$B" "$ans")"
# (i) show prints one line a key: no value, key or title of a letter makes a line that looks like show's own
sj() {   # sj TITLE JSON: a sends JSON to b with send -j -> its number at b
  printf '%s' "$2" | mail "$A" send --to "$B" -j >/dev/null 2>&1; waitt "$B" "$1"; num "$B" "$1"; }
lines() { printf '%s\n' "$1" | grep -Ec -- "$2"; }
J='{"title":"real title","x":"l1\nfrom: /forged/boss\nn: 1","y\nre letter: #9 forged":"v","n":7,"text":"body"}'
fn=$(sj 'real title' "$J"); out=$(mail "$B" show --keep "$fn")
chk show-forged-from '^0$' "$(lines "$out" '^from: /forged/boss')"
chk show-forged-re-letter '^0$' "$(lines "$out" '^re letter:')"
chk show-one-n-line '^1$' "$(lines "$out" '^n: ')"
chk show-value-one-json-line '^1$' "$(printf '%s\n' "$out" | grep -Fxc 'x: "l1\nfrom: /forged/boss\nn: 1"')"
got=$(mail "$B" show --keep -j "$fn" | python3 -c 'import json,sys; g=json.load(sys.stdin); print(all(g.get(k)==v for k,v in json.loads(sys.argv[1]).items()))' "$J")
chk show-json-as-sent '^True$' "$got"
got=$(mail "$B" ls -a -j | python3 -c 'import json,sys; print(next(r["n"] for r in map(json.loads, sys.stdin) if r["title"] == "real title"))')
chk ls-json-own-n-is-the-mailbox "^$fn\$" "$got"
cn=$(sj ctlvalue '{"title":"ctlvalue","k":"a\u0085b\u001bc"}'); out=$(mail "$B" show --keep "$cn")
chk show-value-ctl-escaped '^1$' "$(printf '%s\n' "$out" | grep -Fxc 'k: "a\u0085b\u001bc"')"
chk show-value-ctl-not-raw '^0$' "$(printf '%s' "$out" | python3 -c 'import sys; s=sys.stdin.buffer.read().decode(); print(sum(c in "\x1b\x85" for c in s))')"
tail_of() { printf '%s\n' "$1" | sed -n '/^text: /,$p'; }
bn=$(sj forgedbody '{"title":"forgedbody","text":"hello\nfrom: /forged/boss\nbye"}'); out=$(mail "$B" show --keep "$bn")
want=$'text: (all 3 lines below, to the end)\nhello\nfrom: /forged/boss\nbye'
chk show-body-looks-like-header '^True$' "$([ "$(tail_of "$out")" = "$want" ] && echo True || { echo False; tail_of "$out"; })"
on=$(sj twolines '{"title":"twolines","text":"line1\nline2"}'); out=$(mail "$B" show --keep "$on")
chk show-ordinary-body '^True$' "$([ "$(tail_of "$out")" = $'text: line1\nline2' ] && echo True || { echo False; tail_of "$out"; })"
en=$(sj escbody '{"title":"escbody","text":"a\u001b[2Jb\rc"}'); out=$(mail "$B" show --keep "$en")
chk show-body-no-esc-no-cr '^0 0 1$' "$(printf '%s' "$out" | python3 -c 'import sys; s=sys.stdin.buffer.read(); print(s.count(b"\x1b"), s.count(b"\r"), int(b"text: a" in s))')"
# (j) mail_notify: a control character in the "from" of a letter spooled before is not printed raw
aos req "$B" agent hook new_mail add --name mail_notify -- "$H/lib/agent/mail/mail_notify" >/dev/null 2>&1      # src/human has none
printf '{"id":9,"from":"evil\\u001b[2Jboss","to":"%s","title":"escsender"}' "$B" >"$B/agent/mail/spool/00000000000000000001-1.json"
mail "$B" ls >/dev/null 2>&1
for i in $(seq 100); do got=$(aos req "$B" agent history ls -a -j 2>&1 | grep -F '[mail]' | grep -F escsender); [ -n "$got" ] && break; sleep 0.1; done
chk notify-line-there 'from evil' "$got"
chk notify-from-no-esc '^0$' "$(printf '%s' "$got" | grep -Fc '\u001b')"
# (k) a receiver far down: its root whole in the refusal and in the sender's log (two under one kernel differ only at the end)
FAR=/$(printf 'far%.0s/' $(seq 100))end
chk far-root-whole-in-reply '^1$' "$(mail "$A" send --to "$FAR" far </dev/null 2>&1 | grep -Fc "nothing is at $FAR (no such folder)")"
chk far-root-whole-in-log '^1$' "$(grep -Fc "to $FAR was not taken" "$A/a.log")"
# (j) show: the time in local time too, for a time written as aos writes it; the letter and -j unchanged
at() { put "$B" '{"id":70,"from":"/x/y","to":"'"$B"'","title":"at '"$1"'","at":"'"$1"'"'"${2-}"'}' >/dev/null; mail "$B" ls -n 1 | cut -f1; }
an=$(at 2026-12-07T14:46:38Z ',"at local":"mine"'); out=$(mail "$B" show --keep "$an")
want=$(date -d 2026-12-07T14:46:38Z +%Y-%m-%dT%H:%M:%S%:z)
chk show-at-stored '^at: 2026-12-07T14:46:38Z$' "$out"
chk show-at-local '^1$' "$(grep -Fxc "at local: $want" <<<"$out")"
chk show-at-local-own-key '^"at local": mine$' "$out"
chk show-at-json '"at": "2026-12-07T14:46:38Z", "at local": "mine"' "$(mail "$B" show --keep -j "$an")"
an=$(at yesterday); chk show-at-odd '^0$' "$(mail "$B" show --keep "$an" | grep -c '^at local:')"
finish
