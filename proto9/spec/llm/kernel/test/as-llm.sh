#!/usr/bin/env bash
# Checks live removal and re-add on the carrier, retained llm state, and the generic extension round trip.
. "$AOS_SPEC/test/check.sh" || exit 1
begin "${TL_CARRIER:-}"
save_ledger
get_model
not_served() { [[ ! -e $AOS_OBJ/llm/.sock && ! -e $AOS_OBJ/llm/status ]]; }
restore() {
  local rc=$?
  cp -p -- "$tmp/conf" "$conf" || rc=1
  x ext add llm >/dev/null || rc=1
  cleanup || rc=1
  exit "$rc"
}
conf=$AOS_OBJ/llm/conf.json
cp -p -- "$conf" "$tmp/conf" || fail 'back up list'
trap restore EXIT
before_state=$(x state) || fail 'carrier state'
before_model=$(x agent llm) || fail 'carrier model'
before_mail=$(x agent mail ls) || fail 'carrier mailbox'
add_hook "$tag-hook" -- /bin/true
undo_hold=1
l hold 'Fixture carrier hold.' --from "$tag" >/dev/null || fail 'hold carrier'
queue_get && [[ $head == *'; held by '* ]] || fail 'carrier hold missing'
before_hold=${head#*'; held by '}
body='{"history":[{"role":"user","text":"Fixture carrier message."}]}'
spawn waiting --model "$model" --from "$tag"
waiting() { queue_get && [[ $head == 'running 0/'*' waiting 1;'* && $queue == *$'\t'"$tag"$'\t'* ]]; }
poll 16 waiting || fail 'carrier call did not queue'
x ext rm llm >/dev/null || fail 'remove llm'
reap waiting
[[ $got_rc == 1 && $(cat "$tmp/waiting.out") == *stopping* ]] || fail 'queued call did not get stopping with exit 1'
poll 16 not_served || fail 'removed llm still has a socket or status'
[[ $(x state) == "$before_state" && $(x agent llm) == "$before_model" && $(x agent mail ls) == "$before_mail" ]] || fail 'carrier changed on removal'
out=$(l status 2> "$tmp/err"); rc=$?
[[ $rc == 2 && $out == *'does not carry llm'* && $out == *'ext add llm'* && ! -s $tmp/err ]] || fail 'missing domain did not say how to add it'
cmp -s "$conf" "$tmp/conf" || fail 'removal lost the list'
cp -a -- "$ledger_dir" "$tmp/stopped-ledger" || fail 'removal lost the ledger'
printf 'not JSON\n' > "$conf" || fail 'make unreadable list'
out=$(x ext add llm); rc=$?
[[ $rc != 0 && $out =~ [A-Za-z] ]] && not_served || fail 'add with a bad list did not fail cleanly'
list=$(x ext ls) || fail 'ext ls without llm'
! grep -qx llm <<< "$list" || fail 'bad-list add registered llm'
# Change just the description to prove a fresh read without changing the fake target.
python3 - "$tmp/conf" "$conf" "$tag" <<'PY' || fail 'change model description'
from pathlib import Path
import json, sys
source, target, tag = sys.argv[1:]
d = json.loads(Path(source).read_text())
d['models'][0]['about'] = f'Fixture model {tag}.'
Path(target).write_text(json.dumps(d))
PY
x ext add llm >/dev/null || fail 'add llm back'
queue_get && [[ $head == *"; held by $before_hold" ]] || fail 'hold not retained'
list=$(l models) || fail 'models after re-add'
[[ $list == *$'\t'"Fixture model $tag." && -S $AOS_OBJ/llm/.sock && ! -e $AOS_OBJ/llm/.exec ]] || fail 'list not re-read or wrong aspect'
l hook before_call ls | cut -f1 | grep -qx "$tag-hook" || fail 'hook not retained'
spawn again --model "$model" --from "$tag"
poll 16 waiting || fail 'held call after add did not wait'
[[ $(awk -F '\t' 'NR == 2 {print $1}' <<< "$queue") == 1 ]] || fail 'call numbers did not reset to one'
l go --from "$tag" >/dev/null || fail 'release restored hold'
undo_hold=0
reap again
[[ $got_rc == 0 ]] || fail 'call after re-add'
python3 - "$tmp/stopped-ledger" "$ledger_dir" <<'PY' || fail 'ledger did not continue after re-add'
from pathlib import Path
import sys
old, new = map(Path, sys.argv[1:])
assert sum(len(p.read_bytes().splitlines()) for p in new.iterdir()) == sum(len(p.read_bytes().splitlines()) for p in old.iterdir()) + 1
assert all((new / p.name).read_bytes().startswith(p.read_bytes()) for p in old.iterdir())
PY
l hook before_call rm "$tag-hook" >/dev/null || fail 'remove carrier test hook'
hook_names=()
x ext rm llm >/dev/null && poll 16 not_served || fail 'clear extension for generic checks'
cp -p -- "$tmp/conf" "$conf" || fail 'put original list back'
sh "$1" llm || fail 'generic extension round trip'
poll 16 not_served || fail 'generic ext round trip did not finish removal'
sh "$2" llm || fail 'generic extension record'
poll 16 not_served || fail 'generic record check did not finish removal'
