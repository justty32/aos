# Looks at batches and plays the user's answers and drop into a private fixture mailbox.
. "${BASH_SOURCE[0]%/*}/check.sh"
begin 1
[[ ! -e $AT2_U/user-state.json && ! -L $AT2_U/user-state.json ]] || fail 'fixture user-state was already set'
expect 0 a status; [[ ${out%%$'\n'*} == "$AT2_NEVER" ]] || fail 'absent user-state is not afk'
restore_userstate=1
printf '%s\n' '{"state":"afk","since":"2020-01-01T00:00:00Z","note":"back in 5 min","by":"user"}' > "$AT2_U/user-state.json" || fail 'set fixture user-state'
expect 0 a status
[[ ${out%%$'\n'*} == "$AT2_AFK" ]] || fail 'old note changed or timed out'
expect 0 x agent status; grep -Fx "$AT2_AFK" <<< "$out" >/dev/null || fail 'agent status omitted user-state'

item 3 put '{"title":"Answer this"}' ask; ask=$id
[[ $out == *'user-state afk '*'back in 5 min'* ]] || fail 'accepted ask omitted away state'
item 0 put '{"title":"Count this"}' notify --level low; low=$id
[[ $out == *'user-state afk '*'back in 5 min'* ]] || fail 'accepted notify omitted away state'
expect 2 a next -j
state_is "$ask" queued
state_is "$low" queued
expect 0 a next --via "$tag" -j
expr='[r["id"] for r in d["items"]] == [sys.argv[2]] and d["low"] == [sys.argv[3]] and d["seen"] == []'
jtest "$expr" "$ask" "$low" <<< "$out" || fail 'first batch differs'
jtest 'isinstance(d["waiting"],dict) and d["waiting"]["asks"] == 1 and d["missed"] == 0' <<< "$out" || fail 'next omitted counts'
expect 0 a get -j "$ask"
jtest 'd["state"] == "shown" and d["shown"]["via"] == sys.argv[2]' "$tag" <<< "$out" || fail 'next did not record the way'
state_is "$low" shown
expect 0 a next --via "$tag" -j
jtest 'd["items"] == d["low"] == [] and d["seen"] == [sys.argv[2]]' "$ask" <<< "$out" || fail 'shown ask was not in seen'
expect 0 a later "$ask"
state_is "$ask" queued
expect 0 a next --via "$tag" -j
jtest '[r["id"] for r in d["items"]] == [sys.argv[2]]' "$ask" <<< "$out" || fail 'later did not put the ask back'
until=$(date -u -d '+1 hour' +%Y-%m-%dT%H:%M:%SZ) || fail 'fixture deferral time'
expect 0 a later "$ask" --until "$until"
expect 0 a next --via "$tag" -j
jtest 'd["items"] == [] and d["seen"] == []' <<< "$out" || fail 'a deferred ask was shown before its time'

words='Fixture answer from stdin.'
start_listen 8 "$ask"
wait_listen || fail 'listener ended before answer'
expect 0 a answer --via "$tag" "$ask" <<< "$words"
wait "$client"; rc=$?; client=
[[ $rc == 0 && $(cat "$tmp/listen") == "$words" ]] || fail 'waiting listen did not get the answer unchanged'
expect 0 a answer "$ask" 'Fixture correction.'
expect 0 a listen -t .12 "$ask"; [[ $out == 'Fixture correction.' ]] || fail 'later listen did not get the correction'
expect 0 m "$AT2_PEER" ls --in --topic attention -a -j
expr='[(r["from"],r["attention"],r["item"]) for r in d] == [(sys.argv[2],"answer",sys.argv[3])]*2'
rows_test "$expr" "$AT2_U" "$ask" <<< "$out" || fail 'missing answer and correction letters'
python3 -c 'import json,pathlib,sys
head,tail=map(str.strip,pathlib.Path(sys.argv[1]).read_text().split("\n---\n"))
rows=list(map(json.loads,sys.stdin))
assert head and tail
for r,s in zip(rows,sys.argv[2:]):
    text,_,more=r["text"].strip().rpartition("\n\n")
    assert text.startswith(head) and text.endswith(tail) and text[len(head):-len(tail)].strip()==s, r
    assert "attention ask" in more and "user_ask" in more, r
' "$AT2_HOME/lib/agent/butler/confirm.txt" "$words" 'Fixture correction.' <<< "$out" || fail 'answer words missing between fixed confirm text'

rec='"options":[{"key":"a","text":"Pick a","then":"First"},{"key":"b","text":"Pick b","then":"Second"}],"recommend":"b"'
item 3 put '{"title":"Recommend one",'"$rec"'}' ask --kind decide; yes=$id
expect 0 a answer --recommended "$yes"
expect 0 a listen -t .12 "$yes"; [[ $out == b ]] || fail '--recommended did not use the key'
item 3 put '{"title":"Recommend two",'"$rec"'}' ask --kind decide; shown=$id
expect 0 a next --via "$tag" -j
item 3 put '{"title":"Not shown",'"$rec"'}' ask --kind decide; unseen=$id
expect 0 a answer --all
expect 0 a listen -t .12 "$shown"; [[ $out == b ]] || fail '--all did not use the shown recommendation'
state_is "$unseen" queued
expect 0 a drop "$unseen" 'Not this time.'
expect 1 a listen -t .12 "$unseen"; [[ ${out%%$'\n'*} == "$AT2_DROPPED: Not this time." ]] || fail 'listen lost drop reason'
expect 0 m "$AT2_PEER" ls --in --topic attention -a -j
expr='sum(r["attention"]=="dropped" and r["item"]==sys.argv[2] and "Not this time." in r["text"] and "user_ask" not in r["text"] for r in d)==1'
rows_test "$expr" "$unseen" <<< "$out" || fail 'drop notice missing'
