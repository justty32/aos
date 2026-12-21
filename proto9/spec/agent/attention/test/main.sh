# Exercises taking, deduplicating, recording, replacing and withdrawing items without a user.
. "${BASH_SOURCE[0]%/*}/check.sh"
begin
body='{"title":"Fixture question","text":"Keep this body.","figures":[{"type":"ascii","text":"a -> b"}]}'
expect 0 a readings; base=$out
expect 3 put "$body" check ask --kind open --level high --topic "$tag"; first=${out%%$'\n'*}
[[ $first == 'cost '* ]] || fail 'check ask did not report cost'
expect 0 a ls --state all -j; [[ -z $out ]] || fail 'check queued an item'
expect 0 a readings; [[ $out == "$base" ]] || fail 'check changed readings'

item 3 put "$body" ask --kind open --level high --topic "$tag"; ask=$id
[[ ${out%%$'\n'*} == "$first" && $out == *'user-state '* ]] || fail 'real ask did not report the checked cost and state'
expect 0 a get -j "$ask"
jtest 'd["doc"] == json.loads(sys.argv[2]) and d["state"] == "queued" and d["kind"] == "open"' "$body" <<< "$out" || fail 'stored ask changed'
jtest '(d["level"], d["topic"], d["from"]) == tuple(sys.argv[2:])' high "$tag" "$AT2_PEER" <<< "$out" || fail 'lost ask flags'
item 3 put "$body" ask --kind open --level high --topic "$tag"
[[ $id == "$ask" ]] || fail 'a duplicate ask got a new id'
expect 0 a ls --state queued --from "$AT2_PEER" -j
rows_test '[r["id"] for r in d] == [sys.argv[2]]' "$ask" <<< "$out" || fail 'duplicate or missing queued ask'
expect 0 a ls --from "$AT2_U" -j; [[ -z $out ]] || fail '--from matched another sender'
state_is "$ask" queued
expect 3 a listen -t .12 "$ask"

# Start a second listen, then withdraw the ask while it waits.
start_listen 8 "$ask"
wait_listen || fail 'listen ended before withdrawal'
expect 0 a rm "$ask"
wait "$client"; rc=$?; client=
[[ $rc == 1 && $(head -n 1 "$tmp/listen") == "$AT2_WITHDRAWN" ]] || fail 'waiting listen was not withdrawn'
expect 1 a listen -t .12 "$ask"
[[ ${out%%$'\n'*} == "$AT2_WITHDRAWN" ]] || fail 'later listen lost withdrawal'
state_is "$ask" withdrawn
expect 0 a ls -j; [[ -z $out ]] || fail 'withdrawn item still listed as open'

body='{"title":"Fixture record","text":"Stand-in for an already displayed item"}'
expect 0 a ls --state all -j; saved=$out
expect 0 a readings; base=$out
expect 0 put "$body" record ask --kind review
expect 0 put "$body" record notify
expect 0 a ls --state all -j; [[ $out == "$saved" ]] || fail 'record queued an item'
expect 0 a readings
expr='d["asks"] == json.loads(sys.argv[2])["asks"]+1 and d["notes"] == json.loads(sys.argv[2])["notes"]+1'
jtest "$expr" "$base" <<< "$out" || fail 'record was not counted'

body='{"title":"Progress one"}'
expect 0 put "$body" check notify --replace "$tag"; first=${out%%$'\n'*}
item 0 put "$body" notify --replace "$tag"; old=$id
[[ ${out%%$'\n'*} == "$first" && $first == 'cost '* ]] || fail 'real notify cost differed from check'
item 0 put '{"title":"Progress two"}' notify --replace "$tag"; new=$id
[[ $old != "$new" ]] || fail 'replacement reused the old id'
state_is "$old" replaced
expect 0 a ls -j
rows_test '[r["id"] for r in d] == [sys.argv[2]]' "$new" <<< "$out" || fail 'replacement did not leave one open note'
