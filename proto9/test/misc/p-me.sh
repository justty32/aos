#!/usr/bin/env bash
# p-me.sh: me, attention and the desk of a human node: delivery first, one answer a round, cancels told apart.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init me "$1" "$2"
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
desk() {   # answer <mid> <text> | cancel <mid>: at the desk itself, past attention (what me does for a round without an item)
  timeout 30 python3 -I - "$H/lib/llm" "$HP" "$@" 2>&1 <<'PY'
import sys
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import humandesk
root, what, mid, *text = sys.argv[2:]
rc, why = humandesk.answer_at(root, mid, text[0]) if what == 'answer' else humandesk.cancel_at(root, mid)
print(why)
sys.exit(bool(rc))
PY
}
me() { timeout 30 "$H/lib/agent/attention/me" -x "$HP" "$@" </dev/null 2>&1; }
field() {   # ITEM EXPRESSION-of-d
  h attention get -j "$1" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(eval(sys.argv[1]))' "$2" 2>&1
}
item_of() {   # MID -> its item's id
  h attention ls -j --state all | python3 -c '
import json, sys
for l in sys.stdin:
    d = json.loads(l)
    if sys.argv[1] in ((d.get("src") or {}).get("ids") or []): print(d["id"])' "$1" | tail -1
}
await_item() { for i in $(seq 100); do U=$(item_of "$1"); [ -n "$U" ] && return; sleep 0.1; done; die await-item "no item for $1"; }
await_parked() { for i in $(seq 100); do h agent status | grep -q "^parked: .*\b$1\b" && return; sleep 0.1; done; }
park() {   # a parked round: M message, U item
  M=$(h agent ask -t 10 --from "$BP" "question $1" | tail -1); await_parked "$M"; await_item "$M"
}
clean() { h agent ctl resume >/dev/null; h agent ctl cancel >/dev/null; }
ask() {   # FROM TITLE -> id
  printf '{"title":"%s","options":[{"key":"a","text":"A"},{"key":"b","text":"B"}],"recommend":"a","why":"w"}' "$2" |
    timeout 30 aos req "$HP" attention ask --from "$1" 2>&1 | tail -1
}
listen() { timeout 10 aos req "$HP" agent listen "$1" </dev/null 2>&1; }
open='^(queued|shown) None$'
st() { field "$1" 'd["state"]+" "+str((d.get("answer") or {}).get("text"))'; }

me mode park >/dev/null || die mode-park x
M=$(h agent ask -t 10 --from "$BP" "asked before attention" | tail -1); await_parked "$M"
out=$(h ext add attention) || die ext-add "$out"
out=$(me ls); U=$(item_of "$M")
chk I-import-ls "^${U:-none} .*asked before attention" "$out"
h ext rm attention >/dev/null; h ext add attention >/dev/null
chk I-import-once '^1$' "$(h attention ls | grep -c 'asked before attention')"
h attention rm "$U"; out=$(me ls)
chk I-outside "^Waiting, but not in the queue: 1 spoken question.*$M" "$out"
out=$(me answer "$M" 40); rc=$?
chk I-outside-answer "^0 answered $M\.;40\$" "$rc $out;$(listen "$M")"
clean

# D1 letters: the asker is gone
u=$(ask "$NOBODY" gone1)
out=$(me answer "$u" yes); rc=$?
chk D1-answer-rc '^1$' "$rc"
chk D1-answer-says "$u.*(did not arrive|not delivered)" "$out"
chk D1-answer-open "$open" "$(st "$u")"
chk D1-answer-ways "^$u did not arrive: nothing is at .*nowhere any more\. It is still waiting\..*me mail send --to .*me drop $u\$" "$out"
out=$(h attention answer "$u" yes)
chk D1-answer-raw "$u not delivered: .*; it is still waiting; nothing is at .*nowhere now: .*agent mail send --to <new root>; to end the ask: aos req .* attention drop $u\$" "$out"
chk D1-answer-raw-open "$open" "$(st "$u")"
out=$(h attention drop "$u"); rc=$?
chk D1-drop-rc '^0$' "$rc"
chk D1-drop-says "dropped $u: nobody was told: nothing is at .*nowhere now; if the asker was moved, tell it at its new root: aos req .* agent mail send --to <new root>\$" "$out"
chk D1-drop-state '^dropped None$' "$(st "$u")"
u=$(ask "$NOBODY" gone3); chk D1-drop-me "^dropped $u\. Nobody was told: nothing is at .*nowhere any more\. If it only moved.*me mail send --to " "$(me drop "$u")"
mkdir -p "$W/noagent"; u=$(ask "$W/noagent" gone2)
out=$(me answer "$u" yes)
chk D1-answer-there "^$u did not arrive: .*It is still waiting; try again\.\$" "$out"
out=$(me drop "$u"); rc=$?
chk D1-drop-kept-rc '^1$' "$rc"
chk D1-drop-kept-says "$u.*(did not arrive|not delivered).*attention rm $u" "$(printf '%s' "$out" | tr '\n' ' ')"
chk D1-drop-open "$open" "$(st "$u")"
g=$(ask "$BP" batch-good); u=$(ask "$NOBODY" batch-bad)
out=$(me answer --recommended "$g" "$u"); rc=$?
chk D1-batch-rc '^1$' "$rc"
chk D1-batch-good '^answered a$' "$(st "$g")"
chk D1-batch-bad-open "$open" "$(st "$u")"
chk D1-batch-bad-ways "$u did not arrive: nothing is at .*me drop $u" "$out"
# D1 moved: the asker got another root, the way aos-mv does it (nothing stays at the old one)
up() { for i in $(seq 100); do aos req "$R/kernel/procs/$1" agent status >/dev/null 2>&1 </dev/null && break; sleep 0.1; done; }
out=$(aos req "$R" kernel exec --name c --log c.log "$H/src/human" 2>&1 </dev/null) || die exec-c "$out"
up c; u=$(ask "$R/kernel/procs/c" moved)
out=$(aos req "$R" kernel kill c 2>&1 </dev/null && aos req "$R" kernel rename c d 2>&1 </dev/null) || die move-c "$out"
out=$(me drop "$u"); rc=$?
chk D1-moved "^0 dropped $u\..*nothing is at .*/kernel/procs/c any more.*me mail send --to " "$rc $out"
out=$(aos req "$R" kernel start d 2>&1 </dev/null) || die start-d "$out"
up d; out=$(printf 'dropped your ask\n' | timeout 30 aos req "$HP" agent mail send --to "$R/kernel/procs/d" 2>&1); rc=$?
chk D1-moved-told '^0 ' "$rc $out"
# D1 rounds: the entry is on another desk
park d1; mv "$DESK/pending/$M.json" "$W/elsewhere.json"
out=$(me answer "$U" yes); rc=$?
chk D1-desk-rc '^1$' "$rc"
chk D1-desk-open "$open" "$(st "$U")"
mv "$W/elsewhere.json" "$DESK/pending/$M.json" 2>/dev/null; clean

# D2: the first answer wins
for first in desk me; do
  park d2-$first; h agent ctl pause -t 10 >/dev/null
  if [ $first = desk ]; then desk answer "$M" 41 >/dev/null; out=$(me answer "$U" 42); rc=$?
  else me answer "$U" 41 >/dev/null; out=$(desk answer "$M" 42); rc=$?; fi
  chk D2-$first-first-rc '^1$' "$rc"
  chk D2-$first-first-says 'already answered' "$out"
  chk D2-$first-first-no-retry '^0$' "$(printf '%s' "$out" | grep -Ec 'still waiting|did not arrive')"
  h agent ctl resume >/dev/null
  chk D2-$first-first-wins '^41$' "$(listen "$M")"
  out=$(desk answer "$M" 43); rc=$?
  chk D2-$first-again '^1 .*already answered' "$rc $out"
  clean
done

# cut off in its rerun: parked again with done/ written
for by in me desk me-moved desk-moved; do
  park cut-$by; mkdir -p "$DESK/done"; echo old > "$DESK/done/$M"
  case $by in *-moved) mv "$DESK/pending/$M.json" "$DESK/done/$M.json";; esac
  case $by in me*) me answer "$U" new-$by >/dev/null; rc=$?;; *) desk answer "$M" new-$by >/dev/null; rc=$?;; esac
  chk D2-cut-$by '^0 new-'"$by"'$' "$rc $(listen "$M")"
  clean
done

# D3: a cancel is not an answer
park d3; desk cancel "$M" >/dev/null; sleep 11; h attention sweep >/dev/null
chk D3-dropped '^dropped None$' "$(st "$U")"
chk D3-ledger "\"ev\": ?\"dropped\".*\"$U\"|\"$U\".*\"ev\": ?\"dropped\"" "$(cat "$HP"/attention/ledger/*.jsonl)"
out=$(h attention listen -t 2 "$U"); rc=$?
chk D3-listen '^1 dropped' "$rc $out"
clean

# D4: a round put back by retry and not yet run stays in the queue
park d4; sleep 11; h agent ctl pause -t 10 >/dev/null; h agent ctl retry "$M" >/dev/null; h attention sweep >/dev/null
chk D4-open-while-paused "$open" "$(st "$U")"
h agent ctl resume >/dev/null; await_parked "$M"; sleep 1
chk D4-still-listed "(^|[[:space:]])$U[[:space:]]" "$(h attention ls)"
out=$(me answer "$U" 44); rc=$?
chk D4-answerable '^0 44$' "$rc $(listen "$M")"
clean

# accepted, but the node ended before the rerun: delivered again
park d4r; h agent ctl pause -t 10 >/dev/null; me answer "$U" 45 >/dev/null
timeout 30 aos req "$R" kernel kill h </dev/null >/dev/null 2>&1
out=$(timeout 30 aos req "$R" kernel start h 2>&1 </dev/null) || die restart "$out"
for i in $(seq 100); do h agent status >/dev/null && break; sleep 0.1; done
h agent ctl resume >/dev/null; h attention sweep >/dev/null
out=$(listen "$M"); rc=$?
chk D4-restart '^0 45$' "$rc $out"
clean

# D5: dropping a round drops all of its messages
two() {   # round of A and B, item U
  rm -f "$DESK"/pending/*.json      # left by a bare cancel
  h agent ctl pause -t 10 >/dev/null
  A=$(h agent say "first $1" | tail -1); B=$(h agent say "second $1" | tail -1)
  h agent ctl resume >/dev/null; await_parked "$B"; await_item "$B"
  chk D5-$1-one-round "^$A\+$B\.json$" "$(ls "$DESK/pending")"
}
for by in me desk; do
  two $by
  if [ $by = me ]; then out=$(me drop "$U"); rc=$?; else out=$(desk cancel "$B"); rc=$?; fi
  chk D5-$by-rc '^0$' "$rc"
  chk D5-$by-first 'cancelled' "$(listen "$A")"
  chk D5-$by-second 'cancelled' "$(listen "$B")"
  chk D5-$by-desk-empty '^0$' "$(ls "$DESK/pending" | wc -l)"
  clean; rm -f "$DESK"/pending/*.json
done

# one message cancelled bare: me ls moves nothing; cancel
two wait; h agent ctl cancel "$A" >/dev/null; out=$(me ls)
chk D5-ls-keeps "^$A\+$B\.json$" "$(ls "$DESK/pending")"
clean; two retry; h agent ctl cancel "$A" >/dev/null
h agent ctl pause -t 10 >/dev/null; h agent ctl retry "$B" >/dev/null; out=$(desk cancel "$B"); rc=$?
chk D5-retried-cancel '^0 0$' "$rc $(ls "$DESK/pending" | wc -l)"
h agent ctl resume >/dev/null; chk D5-retried-gone 'cancelled' "$(listen "$B")"
clean

# D6: a finished round cannot be answered again
park d6; me answer "$U" 42 >/dev/null; chk D6-delivered '^42$' "$(listen "$M")"
out=$(me answer "$U" 43); rc=$?
chk D6-rc '^1$' "$rc"
chk D6-says 'cannot be answered again.*letter' "$out"
chk D6-kept '^answered 42$' "$(st "$U")"

# D7: no silent exits; many writers of user-state
chk D7-answer-gone '^m9: no spoken question with that number is waiting' "$("$H/lib/agent/attention/me" -x "$BP" answer m9 x </dev/null 2>&1)"
chk D7-no-item '^u99: nothing with that number' "$(me answer u99 x)"
chk D7-no-item-drop '^u99: nothing with that number' "$(me drop u99)"
for w in "answer m9 x" "drop m9"; do
  out=$(timeout 30 "$H/lib/agent/attention/me" -x "$BP" $w </dev/null 2>&1); rc=$?
  chk "D7-${w%% *}-says" '^1 .+' "$rc $out"
done
mkdir -p "$W/us"
out=$(timeout 60 python3 -I - "$H/lib/llm" "$W/us" 2>&1 <<'PY'
import os, sys
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import userstate
root, kids = sys.argv[2], []
for n in range(8):
    pid = os.fork()
    if not pid:
        for i in range(100):
            userstate.write(root, 'afk', f'w{n} {i}')
            assert userstate.read(root)['since'], 'the file was read broken'
        os._exit(0)
    kids.append(pid)
print('bad', sum(1 for p in kids if os.waitpid(p, 0)[1]))
PY
)
chk D7-userstate '^bad 0$' "$out"

# me takes m<n> (a message of a spoken round) on a node with attention
park m-answer; out=$(me answer "$M" 51); rc=$?
chk M-answer "^0 answered $M\.\$" "$rc $out"
chk M-answer-arrives '^51$' "$(listen "$M")"
out=$(me answer "$M" 52); rc=$?
chk M-answer-again '^1 .*already answered.*cannot be answered again.*letter' "$rc $out"
clean
park m-show; chk M-show "^$U " "$(me ls "$M")"
chk M-later "^$M is back in the queue" "$(me later "$M")"
chk M-later-until "^$M is back in the queue" "$(me later --until 2020-01-01T00:00:00Z "$M")"
out=$(me drop "$M" not now); rc=$?
chk M-drop "^0 dropped $M\..*Your words were not passed on" "$rc $(printf '%s' "$out" | tr '\n' ' ')"
chk M-drop-state '^dropped None$' "$(st "$U")"
chk M-drop-arrives 'cancelled' "$(listen "$M")"
clean
two cut; h agent ctl cancel "$A" >/dev/null
out=$(me drop "$A"); rc=$?
chk M-cancelled-drop "^1 $A was not dropped" "$rc $out"
chk M-cancelled-other-kept "^parked: .*\b$B\b" "$(h agent status)"
chk M-cancelled-item-open "$open" "$(st "$U")"
clean; rm -f "$DESK"/pending/*.json

# node b carries no attention: me works on its desk
b() { timeout 30 aos req "$BP" "$@" </dev/null 2>&1; }
meb() { timeout 30 "$H/lib/agent/attention/me" -x "$BP" "$@" </dev/null 2>&1; }
bwait() { for i in $(seq 100); do b agent status | grep -q "^parked: .*\b$1\b" && return; sleep 0.1; done; }
bpark() { A=$(timeout 30 aos req "$BP" agent ask -t 10 --from "$HP" "$1" </dev/null 2>&1 | tail -1); bwait "$A"; }
blisten() { timeout 10 aos req "$BP" agent listen "$1" </dev/null 2>&1; }
chk N-mode-park '^park: a spoken question' "$(meb mode park)"
chk N-mode-shown '^park:' "$(meb mode)"
bpark 'plain question'; out=$(meb ls)
chk N-ls "^$A .*plain question" "$out"
chk N-ls-how "me answer $A <words>" "$out"
chk N-ls-one "^$A .*plain question" "$(meb ls "$A")"
chk N-later "$A is not in the queue" "$(meb later "$A")"
out=$(meb answer "$A" 53); rc=$?
chk N-answer "^0 answered $A\.\$" "$rc $out"
chk N-answer-arrives '^53$' "$(blisten "$A")"
out=$(meb answer "$A" 54); rc=$?
chk N-answer-again '^1 .*already answered' "$rc $out"
bpark 'a number'; meb answer "$A" --once -- -5 >/dev/null; chk N-answer-dash '^-5$' "$(blisten "$A")"
bpark 'dropped first'; b agent ctl cancel "$A" >/dev/null
chk N-answer-gone "^$A: no spoken question with that number is waiting" "$(meb answer "$A" 1)"
bpark $'\nafter a blank line'; chk N-title "^$A \[ask\] after a blank line" "$(meb ls)"; meb drop "$A" >/dev/null
bpark 'to drop'; out=$(meb drop "$A" because); rc=$?
chk N-drop "^0 dropped $A\..*Your words were not passed on" "$rc $(printf '%s' "$out" | tr '\n' ' ')"
chk N-drop-arrives 'cancelled' "$(blisten "$A")"
chk N-ls-none 'No spoken question is waiting' "$(meb ls)"
b agent ctl pause -t 10 >/dev/null
A=$(b agent say first | tail -1); B=$(b agent say second | tail -1)
b agent ctl resume >/dev/null; bwait "$B"
b agent ctl cancel "$A" >/dev/null
out=$(meb drop "$A"); rc=$?
chk N-cancelled-drop "^1 $A was not dropped" "$rc $out"
chk N-cancelled-other-kept "^parked: .*\b$B\b" "$(b agent status)"
chk N-other-drop "^dropped $B\." "$(meb drop "$B")"

# me mode keeps the rest of the line; only human-llm is changed
b agent llm set "$H/lib/llm/human-llm" --desk "$W/my desk" --mode park >/dev/null
chk N-mode-set '^ack:' "$(meb mode ack)"
chk N-mode-kept 'human-llm --mode ack --desk ".*/my desk"$' "$(b agent llm)"
chk N-mode-now '^ack:' "$(meb mode)"
b agent llm set "$H/lib/llm/human-llm" --mode >/dev/null; chk N-mode-bare 'does not exist' "$(meb mode)"
b agent llm set /bin/true x >/dev/null
out=$(meb mode park); rc=$?
chk N-mode-model '^1 a model answers this node' "$rc $out"
chk N-mode-unchanged '^/bin/true x$' "$(b agent llm)"

# options are boxes to tick; rounds outside the queue are one line, never with "nothing is waiting"
g=$(ask "$BP" boxes); chk B-boxes '^    \[ \] a A   \(recommended: w\)$' "$(me ls "$g")"
out=$(timeout 30 python3 -I - "$H/lib/agent/attention" 2>&1 <<'PY'
import sys
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import attention_show as show, attention_std
std = attention_std.shipped()
ask = {'id': 'u2', 'type': 'ask', 'doc': {'title': 't', 'options': [{'key': k, 'text': k} for k in 'abc']}}
print(show.batch({'items': [ask]}, std))
ask['doc']['options'] = [{'text': 'A'}, {'text': 'B'}]
print(show.batch({'items': [ask]}, std))
print(show.batch({'outside': [['m4', 'm5'], ['m7']]}, std))
PY
)
chk B-how-pick 'pick one: me answer u2 a \(or b, c; your own words work too\)' "$out"
chk B-no-key '^    \[ \] A$' "$out"; chk B-no-none '^0$' "$(printf '%s' "$out" | grep -c None)"
chk B-outside 'not in the queue: 2 spoken question\(s\), m4 m7 ' "$out"
chk B-outside-not-empty '^0$' "$(printf '%s' "$out" | grep -c 'Nothing is waiting')"

timeout 30 aos req "$R" kernel kill b </dev/null >/dev/null 2>&1
out=$(meb ls); rc=$?
chk N-stopped-rc '^[1-9]' "$rc"
chk N-stopped-says '^0$' "$(printf '%s' "$out" | grep -Ec 'No spoken question|Nothing is waiting')"
finish
