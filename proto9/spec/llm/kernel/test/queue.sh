#!/usr/bin/env bash
# Checks hold and release, the live queue envelope, waiting moves, drops, and disconnects on a fake-only kernel.
. "$AOS_SPEC/test/check.sh"
begin "${TL_KERNEL:-}"
save_ledger
get_model
stamp='[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z'
undo_hold=1
out=$(l hold 'Fixture hold.' --from "$tag") || fail hold
[[ $out == *go* ]] || fail 'hold did not say until when'
queue_get || fail queue
[[ $head =~ \;\ held\ by\ $tag\ since\ ($stamp)\ until\ go:\ Fixture\ hold\.$ ]] || fail 'hold header'
since=${BASH_REMATCH[1]}
l hold 'Replacement reason.' --from "$tag-new" >/dev/null || fail 'replace hold'
queue_get && [[ $head == *"; held by $tag-new since $since until go: Replacement reason." ]] || fail 'hold replacement changed since'
body='{"history":[]}'
call >/dev/null 2>&1; [[ $? == 2 ]] || fail 'hold changed invalid call admission'
body='{"history":[{"role":"user","text":"Fixture queue text."}]}'
row() { queue_get && line=$(awk -F '\t' -v n="$1" '$5 == n { print; exit }' <<< "$queue") && [[ -n $line ]]; }
enqueue() {
  local key=$1
  spawn "$key" --model "$model" --from "$tag-$key"
  poll 12 row "$tag-$key" || fail "call $key did not wait"
  IFS=$'\t' read -r num state sec m from bytes msgs rest <<< "$line"
  [[ $num =~ ^[1-9][0-9]*$ && $state == waiting && $sec =~ ^[0-9]+([.][0-9]+)?$ ]] || fail 'invalid number, state or seconds'
  [[ $m == "$model" && $from == "$tag-$key" && $bytes == "${#body}" && $msgs == 1 && -z $rest ]] || fail 'wrong envelope fields'
  [[ $queue != *'Fixture queue text.'* ]] || fail 'queue leaked conversation'
}
enqueue a; a=$num
enqueue b; b=$num
enqueue c; c=$num
(( b == a+1 && c == b+1 )) || fail 'call numbers did not count up'
status_is busy || fail 'waiting calls do not show busy'
order() {
  queue_get && [[ $(awk -F '\t' '$2 == "waiting" {print $1}' <<< "$queue" | paste -sd, -) == "$1" ]]
}
order "$a,$b,$c" && [[ $head == 'running 0/1 waiting 3;'* ]] || fail 'held queue is not FIFO'
move() { local out; out=$(l move_to "$@" --from "$tag") && [[ $out =~ [A-Za-z] ]]; }
move "$c" && order "$c,$a,$b" || fail 'default move is not first'
move "$c" -1 && order "$a,$b,$c" || fail 'negative position is not last'
move "$b" -99 && order "$b,$a,$c" || fail 'out-of-range position did not clamp'
l drop "$a" 'Fixture drop.' --from "$tag" >/dev/null || fail 'drop waiting call'
reap a
[[ $got_rc == 5 && $(head -n 1 "$tmp/a.out") == "llm kernel $AOS_OBJ: dropped by $tag: Fixture drop." ]] || fail 'drop reply'
kill "${clients[b]}" || fail 'disconnect waiting caller'
reap b
poll 12 order "$c" || fail 'disconnected caller stayed queued'
out=$(l go --from "$tag") || fail go
[[ $out =~ [A-Za-z] ]] || fail 'go did not explain release'
undo_hold=0
reap c
[[ $got_rc == 0 ]] || fail 'go did not send the waiting call'
poll 12 empty_queue && status_is idle || fail 'queue did not return to idle'
python3 - "$ledger_dir" "$tag" <<'PY' || fail 'wrong ledger records for drop, disconnect or release'
from pathlib import Path
import json, sys
rows = [json.loads(line) for p in Path(sys.argv[1]).iterdir() for line in p.read_text().splitlines()]
for suffix, rc in (('a', 5), ('b', None), ('c', 0)):
    row, = [d for d in rows if d['from'] == f'{sys.argv[2]}-{suffix}']
    assert row['rc'] == rc, row
    if rc != 0:
        assert row['in'] is None and row['out'] is None, row
PY
undo_hold=1
out=$(l hold 1s --from "$tag") || fail 'timed hold'
queue_get && [[ $head =~ \;\ held\ by\ $tag\ since\ $stamp\ until\ ($stamp)$ ]] || fail 'missing timed hold'
[[ $out == *"${BASH_REMATCH[1]}"* ]] || fail 'timed hold did not say until when'
unheld() { queue_get && [[ $head != *'; held by '* ]]; }
poll 32 unheld || fail 'timed hold did not end by itself'
undo_hold=0
