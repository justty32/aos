# Takes attention off and back on, forwards fixture letters, and calls the two asker tools.
. "${BASH_SOURCE[0]%/*}/check.sh"
begin 1
hooks() { x agent hook ls -a; }
reply_titles() { a ls -j | rows_test 'len(d) == 3' 2>/dev/null; }
send() { m "$AT2_PEER" send --to "$AT2_U" "$1" <<< 'Fixture letter body.'; }
tool() {
  local name=$1; shift
  AOS_HOME=$AT2_HOME AOS_USER_KERNEL=$AT2_U AOS_AGENT_SELF=$AT2_PEER "$AT2_HOME/tool/base/$name/.exec" "$@"
}
item 3 put '{"title":"Queue survives detach"}' ask; saved=$id
expect 0 a get -j "$saved"; saved_row=$out
expect 0 hooks; before=$out
[[ $before == *$'new_mail\tmail_to_user\tnotify\t'* && $before == *$'parked\ttalk_to_user\tnotify\t'* ]] || fail 'initial hooks missing'

start_listen 8 "$saved"
wait_listen || fail 'listen ended before detach'
expect 0 x ext rm attention
[[ -d $dir && ! -e $dir/.sock && ! -L $dir/.sock ]] || fail 'detach lost the folder or kept the socket'
expect 2 a status; [[ ${out%%$'\n'*} == "$AT2_UNKNOWN"* ]] || fail 'wrong refusal when not carried'
expect 0 hooks
[[ $out != *$'new_mail\tmail_to_user\t'* && $out != *$'parked\ttalk_to_user\t'* ]] || fail 'detach left an attention hook'
wait "$client"; rc=$?; client=
[[ $rc != 0 && $rc != 2 && $rc != 3 ]] || fail 'detach did not end a waiting listen'
expect 0 send 'Before attaching'
expect 0 x ext add attention
expect 0 a get -j "$saved"; [[ $out == "$saved_row" ]] || fail 'reattach changed the saved item'
expect 0 hooks; [[ $out == "$before" ]] || fail 'reattach did not restore the hooks'
expect 0 a rm "$saved"

expect 0 send 'Fixture question'; original=${out##*$'\n'}
expect 0 send 'Fixture step'
expect 0 send 'Fixture note'
for ((i=0; i<16; i++)); do reply_titles && break; sleep .05; done
expect 0 a ls -j
rows_test 'sorted((r["type"],r["kind"] or "-",r["doc"]["title"]) for r in d) == sorted([("ask","open","Fixture question"),
("ask","open","Fixture step"),("ask","open","Fixture note")])' <<< "$out" || fail 'a letter did not become an open ask, or old mail differs'
q=$(python3 -c 'import json,sys; q,=(r for r in map(json.loads,sys.stdin) if r["doc"]["title"]=="Fixture question"); print(q["id"],q["src"]["n"])' <<< "$out") || fail 'item has no letter number'
read -r ask n <<< "$q"
expect 0 m "$AT2_U" ls --in --new -a -j
expr='len(d)==4 and any(str(r["n"])==sys.argv[2] and str(r["id"])==sys.argv[3] and r["text"].strip()=="Fixture letter body." for r in d)'
rows_test "$expr" "$n" "$original" <<< "$out" || fail 'original not unread'
expect 0 a answer "$ask" 'Fixture reply to letter.'
expect 0 m "$AT2_U" ls --in -a -j
rows_test 'any(str(r["n"])==sys.argv[2] and r["seen"] is True for r in d)' "$n" <<< "$out" || fail 'original letter did not become read'
expect 0 m "$AT2_PEER" ls --in --topic attention -a -j
expr='len(d)==1 and str(d[0]["re"])==sys.argv[2] and d[0]["item"]==sys.argv[3] and d[0]["attention"]=="answer"'
rows_test "$expr" "$original" "$ask" <<< "$out" || fail 'answer was not a reply'

answer_n=$(python3 -c 'import json,sys; print(json.loads(sys.stdin.readline())["n"])' <<< "$out") || fail 'answer has no number'
expect 0 m "$AT2_PEER" send --re "$answer_n" 'Fixture: and what about b?' <<< 'Fixture follow-up.'
expr='[(r["type"],r["level"]) for r in d if r["doc"]["title"]=="Fixture: and what about b?"] == [("notify","normal")]'
for ((i=0; i<16; i++)); do a ls -j | rows_test "$expr" 2>/dev/null && break; sleep .05; done
expect 0 a ls -j
rows_test "$expr" <<< "$out" || fail 'a reply to the answer did not become a notice'
reply_n=$(python3 -c 'import json,sys
print(next(r["src"]["n"] for r in map(json.loads,sys.stdin) if r["type"]=="notify"))' <<< "$out") || fail 'notice has no letter number'
expect 0 m "$AT2_U" ls --in --new -a -j
rows_test 'any(str(r["n"])==sys.argv[2] for r in d)' "$reply_n" <<< "$out" || fail 'the reply was read before its notice was shown'
expect 0 a next --via "$tag" -j
expect 0 m "$AT2_U" ls --in -a -j
rows_test 'any(str(r["n"])==sys.argv[2] and r["seen"] is True for r in d)' "$reply_n" <<< "$out" || fail 'shown notice left its letter unread'

expect 0 a ls --state all -j; before=$out
expect 0 tool user_ask <<< '{"item":{"title":"Tool fixture question"},"check":true}'; first=${out%%$'\n'*}
expect 0 a ls --state all -j; [[ $out == "$before" ]] || fail 'tool check queued an item'
item 0 tool user_ask <<< '{"item":{"title":"Tool fixture question"}}'
[[ ${out%%$'\n'*} == "$first" && $first == 'cost '* ]] || fail 'tool did not print cost'
expect 0 a get -j "$id"
expr='d["type"]==sys.argv[2] and d["from"]==sys.argv[3] and d["doc"]["title"]==sys.argv[4]'
jtest "$expr" ask "$AT2_PEER" 'Tool fixture question' <<< "$out" || fail 'user_ask did not queue from the asker'
item 0 tool user_notify <<< '{"item":{"title":"Tool fixture note"},"replace":"at2-progress"}'
expect 0 a get -j "$id"
jtest "$expr" notify "$AT2_PEER" 'Tool fixture note' <<< "$out" || fail 'user_notify did not queue from the asker'
expect 2 tool user_ask <<< '{"kind":"do","item":{"title":"Missing tool steps"}}'
[[ $out == 'bad format steps: '* ]] || fail 'user_ask changed words or code of rejection'
