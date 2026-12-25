#!/usr/bin/env bash
# p-human.sh: src/human in ack mode answers with the fixed acknowledgement (not an answer, no mail, nothing on the desk); in park mode ask ends with 3 and a human answer comes back;
# a round id that is no plain file name is refused.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init human "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
nchk() {   # nchk NAME UNWANTED-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then fail=$((fail+1)); echo "FAIL $1"; printf '  unwanted /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'
  else pass=$((pass+1)); echo "PASS $1"; fi
}
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
for x in h b; do
  out=$(aos req "$R" kernel exec --name $x --log $x.log "$H/src/human" 2>&1) || die exec-$x "$out"
  for i in $(seq 100); do aos req "$R/kernel/procs/$x" agent status >/dev/null 2>&1 && break; sleep 0.1; done
done
HP=$R/kernel/procs/h; BP=$R/kernel/procs/b
mail() { local p=$1; shift; aos req "$p" agent mail "$@" </dev/null; }
me() { "$H/lib/agent/attention/me" -x "$HP" "$@" </dev/null; }

# ack (the shipped default): one fixed line that is not an answer; no mail comes back; nothing waits on the desk
out=$(aos req "$HP" agent ask -t 10 --from "$BP" hi 2>&1); rc=$?
chk ack-rc '^0$' "$rc"
chk ack-not-an-answer 'not an answer' "$out"
chk ack-call-complete 'call is complete' "$out"
sleep 1
nchk ack-no-mail-b '.' "$(mail "$BP" ls -a 2>&1)"
nchk ack-no-mail-h '.' "$(mail "$HP" ls -a 2>&1)"
chk ack-no-pending '^0$' "$(ls "$HP/human-desk/pending" 2>/dev/null | wc -l)"

# park: ask ends with 3 and says it waits; one round on the desk; the person's answer comes back, not the fixed line
me mode park >/dev/null 2>&1 || die mode-park "me mode park failed"
out=$(aos req "$HP" agent ask -t 10 --from "$BP" question 2>&1); rc=$?
chk park-rc '^3$' "$rc"
chk park-waiting 'waiting' "$out"
nchk park-not-ack 'not an answer' "$out"
chk park-one-pending '^1$' "$(ls "$HP/human-desk/pending" 2>/dev/null | wc -l)"
id=$(printf '%s\n' "$out" | tail -1)
chk park-id '^[a-z]*[0-9]+$' "$id"
me answer "$id" 42 >/dev/null 2>&1; rc=$?
chk answer-rc '^0$' "$rc"
got=$(timeout 15 aos req "$HP" agent listen "$id" 2>&1)
chk answer-comes-back '^42$' "$got"
nchk answer-not-ack 'not an answer' "$got"

# a round parked before the switch to ack: a bare retry keeps it parked, and its answer still arrives
out=$(aos req "$HP" agent ask -t 10 --from "$BP" later 2>&1); rc=$?
chk kept-rc '^3$' "$rc"
id=$(printf '%s\n' "$out" | tail -1)
me mode ack >/dev/null 2>&1 || die mode-ack-parked "me mode ack failed"
out=$(aos req "$HP" agent ctl retry "$id" 2>&1) || die retry "$out"
sleep 1
for i in $(seq 100); do st=$(aos req "$HP" agent status 2>&1); printf '%s' "$st" | grep -Eq "^parked: .*$id" && break; sleep 0.1; done
chk kept-parked "^parked: .*$id" "$st"
got=$(timeout 3 aos req "$HP" agent listen "$id" 2>&1)
nchk kept-listen-nothing '.' "$got"
me answer "$id" 43 >/dev/null 2>&1; rc=$?
chk kept-answer-rc '^0$' "$rc"
got=$(timeout 15 aos req "$HP" agent listen "$id" 2>&1)
chk kept-answer-comes-back '^43$' "$got"
nchk kept-answer-not-ack 'not an answer' "$got"

# ids are file names on the desk: one that is not a plain name is refused before anything is touched
D=$W/desk/in; mkdir -p "$D/answer"
echo 'SECRET-OUTSIDE' > "$W/desk/victim"
hl() { printf '%s' "$2" | env -u AOS_AGENT_SELF timeout 10 "$H/lib/llm/human-llm" --mode "$1" --desk "$D" 2>&1; }
files() { find "$W/desk" -type f | sed "s|^$W/desk/||" | sort | tr '\n' ' '; }
for m in park ack; do
  out=$(hl $m '{"round": [{"id": "../../victim", "text": "x"}]}'); rc=$?
  chk "$m-up-id-rc" '^2$' "$rc"
  chk "$m-up-id-line" '^human-llm: stdin "round" item 1: "id" must be a name of 1 to 64 .*nothing was written$' "$out"
  nchk "$m-up-id-not-read" 'SECRET-OUTSIDE' "$out"
  chk "$m-up-id-victim-stays" '^victim $' "$(files)"
done
out=$(hl park '{"round": [{"id": "m1", "text": "x"}, {"id": "a/b", "text": "x"}]}'); rc=$?
chk slash-id-rc '^2$' "$rc"
chk slash-id-item '"round" item 2: "id"' "$out"
out=$(hl park '{"round": [{"text": "x"}]}'); rc=$?
chk missing-id-rc '^2$' "$rc"
chk missing-id-line '"round" item 1: "id"' "$out"
chk bad-id-nothing-written '^victim $' "$(files)"
out=$(hl park "$(python3 -c 'import json; print(json.dumps({"round": [{"id": "m" * 60 + str(i), "text": "x"} for i in range(5)]}))')"); rc=$?
chk long-key-rc '^1$' "$rc"
chk long-key-line '^human-llm: .*file name of 309 bytes.*nothing was written$' "$out"
chk long-key-nothing-written '^victim $' "$(files)"
out=$(hl park '{"round": [{"id": "m1", "text": "x"}]}'); rc=$?
chk good-id-parks '^3$' "$rc"
echo 'fine' > "$D/answer/m1"
out=$(hl park '{"round": [{"id": "m1", "text": "x"}]}'); rc=$?
chk good-id-answered '^0 \{"text": "fine"\}$' "$rc $out"

# the desk itself: an answer of an id with a dot is found in done/, an entry there is no answer; forget stays on the desk
D=$W/desk2/in; mkdir -p "$D/done" "$D/answer"
touch "$D/done/a.b+c" "$D/done/e.json" "$D/done/x.json.cancelled" "$D/answer/m1" "$W/desk2/victim"
got=$(python3 -B -I - "$H/lib/llm" "$D" <<'PY' 2>&1
import sys
sys.path.insert(0, sys.argv[1])
import humandesk as d
desk = sys.argv[2]
print(*(d.find(desk, 'done', '', i) for i in ('a.b', 'c', 'e', 'e.json', 'x')))
for key in ('m1', '../../victim', 'm' * 60 + '+m' * 100, 'gone'):
    d.forget(desk, key)
PY
)
chk done-dotted '^a\.b\+c a\.b\+c None None None$' "$got"
chk forget-only-the-desk '^victim $' "$(cd "$W/desk2" && find in/answer victim -type f | tr '\n' ' ')"

# back to ack: the fixed line again
me mode ack >/dev/null 2>&1 || die mode-ack "me mode ack failed"
out=$(aos req "$HP" agent ask -t 10 --from "$BP" again 2>&1); rc=$?
chk ack-again-rc '^0$' "$rc"
chk ack-again 'not an answer' "$out"
finish
