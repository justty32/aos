#!/usr/bin/env bash
# p-me-hu.sh: me, hu and attention on one human node: nothing not delivered counts as answered, one answer a parked round, cancels are told apart.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init me-hu "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$R" 2>&1 </dev/null) || die boot "$out"
R=$(realpath "$R")
for x in h b; do
  out=$(aos req "$R" kernel exec --name $x --log $x.log "$H/src/human" 2>&1 </dev/null) || die exec-$x "$out"
  for i in $(seq 100); do aos req "$R/kernel/procs/$x" agent status >/dev/null 2>&1 </dev/null && break; sleep 0.1; done
done
HP=$R/kernel/procs/h; BP=$R/kernel/procs/b; DESK=$HP/human-desk; NOBODY=$W/nowhere
h() { timeout 30 aos req "$HP" "$@" </dev/null 2>&1; }
hu() { timeout 30 "$H/lib/llm/hu" -x "$HP" "$@" </dev/null 2>&1; }
me() { timeout 30 "$H/lib/agent/attention/me" -x "$HP" "$@" </dev/null 2>&1; }
field() {   # field ITEM PYTHON-EXPRESSION-OF-d
  h attention get -j "$1" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(eval(sys.argv[1]))' "$2" 2>&1
}
item_of() {   # item_of MID -> the id of the item of the spoken round with that message
  h attention ls -j --state all | python3 -c '
import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if sys.argv[1] in ((d.get("src") or {}).get("ids") or []): print(d["id"])' "$1" | tail -1
}
await_item() { for i in $(seq 100); do U=$(item_of "$1"); [ -n "$U" ] && return; sleep 0.1; done; die await-item "no item for $1"; }
await_parked() { for i in $(seq 100); do h agent status | grep -q "^parked: .*\b$1\b" && return; sleep 0.1; done; }
park() {   # a fresh parked round: M its message, U its item
  M=$(h agent ask -t 10 --from "$BP" "question $1" | tail -1); await_parked "$M"; await_item "$M"
}
clean() { h agent ctl resume >/dev/null; h agent ctl cancel >/dev/null; }
ask() {   # ask FROM TITLE -> the id
  printf '{"title":"%s","text":"pick","options":[{"key":"a","text":"A"},{"key":"b","text":"B"}],"recommend":"a","why":"w"}' "$2" |
    timeout 30 aos req "$HP" attention ask --from "$1" 2>&1 | tail -1
}
listen() { timeout 10 aos req "$HP" agent listen "$1" </dev/null 2>&1; }
open='^(queued|shown) None$'
st() { field "$1" 'd["state"]+" "+str((d.get("answer") or {}).get("text"))'; }

hu mode park >/dev/null || die mode-park x
out=$(h ext add attention) || die ext-add "$out"

# D1 letters: the asker is gone
u=$(ask "$NOBODY" gone1)
out=$(me answer "$u" yes); rc=$?
chk D1-answer-rc '^1$' "$rc"
chk D1-answer-says "$u.*(did not arrive|not delivered)" "$out"
chk D1-answer-open "$open" "$(st "$u")"
out=$(me drop "$u"); rc=$?
chk D1-drop-rc '^1$' "$rc"
chk D1-drop-says "$u.*(did not arrive|not delivered).*attention rm $u" "$(printf '%s' "$out" | tr '\n' ' ')"
chk D1-drop-open "$open" "$(st "$u")"
g=$(ask "$BP" batch-good); u=$(ask "$NOBODY" batch-bad)
out=$(me answer --recommended "$g" "$u"); rc=$?
chk D1-batch-rc '^1$' "$rc"
chk D1-batch-good '^answered a$' "$(st "$g")"
chk D1-batch-bad-open "$open" "$(st "$u")"
# D1 rounds: the desk entry is elsewhere (human-llm --desk)
park d1; mv "$DESK/pending/$M.json" "$W/elsewhere.json"
out=$(me answer "$U" yes); rc=$?
chk D1-desk-rc '^1$' "$rc"
chk D1-desk-open "$open" "$(st "$U")"
mv "$W/elsewhere.json" "$DESK/pending/$M.json" 2>/dev/null; clean

# D2: the first answer wins
for first in hu me; do
  park d2-$first; h agent ctl pause -t 10 >/dev/null
  if [ $first = hu ]; then hu answer "$M" 41 >/dev/null; out=$(me answer "$U" 42); rc=$?
  else me answer "$U" 41 >/dev/null; out=$(hu answer "$M" 42); rc=$?; fi
  chk D2-$first-first-rc '^1$' "$rc"
  chk D2-$first-first-says 'already answered' "$out"
  chk D2-$first-first-no-retry '^0$' "$(printf '%s' "$out" | grep -Ec 'still waiting|did not arrive')"
  h agent ctl resume >/dev/null
  chk D2-$first-first-wins '^41$' "$(listen "$M")"
  out=$(hu answer "$M" 43); rc=$?
  chk D2-$first-again '^1 .*already answered' "$rc $out"
  clean
done

# cut off during its rerun, a round comes back parked with done/ written: it can still be answered
for by in me hu me-moved hu-moved; do
  park cut-$by; mkdir -p "$DESK/done"; echo old > "$DESK/done/$M"
  case $by in *-moved) mv "$DESK/pending/$M.json" "$DESK/done/$M.json";; esac
  case $by in me*) me answer "$U" new-$by >/dev/null; rc=$?;; *) hu answer "$M" new-$by >/dev/null; rc=$?;; esac
  chk D2-cut-$by '^0 new-'"$by"'$' "$rc $(listen "$M")"
  clean
done

finish
