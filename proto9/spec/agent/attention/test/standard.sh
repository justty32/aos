# Checks live standards and limits, language and cost, and the next batch's order and cap.
. "${BASH_SOURCE[0]%/*}/check.sh"
begin
set_table() {
  printf '%s\n' "$2" > "$dir/.$1-$tag" && mv -- "$dir/.$1-$tag" "$dir/$1" || fail "write $1"
}
broken() {
  local file=$1 words; shift
  for words; do
    read -ra args <<< "$words"
    expect 1 put '{"title":"Fixture"}' "${args[@]}"
    [[ $out == *"$file"* ]] || fail "broken $file diagnosis missing"
  done
}
set_table standard.json '{"lang":{"need":"zh","share":0.6}}'
# Not `/p` here: the code counts a run like that as a word (see the notes of this test).
body='{"title":"\u984c","text":"\u4e2d\u6587 one `two words` /usr/bin arg_1 42\n\u5b57"}'
expect 0 put "$body" check notify
first=${out%%$'\n'*}
[[ $first == 'cost '* ]] || fail 'cost line missing'
jtest 'all(d[k]==v for k,v in dict(chars=4,lines=2,terms=1,figures=0,options=0).items())' <<< "${first#cost }" || fail "cost counted code, names or numbers: $first"
expect 2 put '{"title":"\u4e00\u500b\u4e2d\u6587\u984c","text":"English body"}' notify
[[ $out == 'bad format lang-zh: '* && ${out##*$'\n'} == 'fix: '* ]] || fail 'Chinese title incorrectly carried an English body'
expect 2 put '{"title":"`name`"}' check notify
[[ $out == 'bad format lang-zh: '* ]] || fail 'a code-only title passed the language rule'
expect 0 a ls --state all -j; [[ -z $out ]] || fail 'a check or rejected item entered the queue'

set_table standard.json '{"at2_unknown":true}'
broken standard.json ask notify 'check ask' 'record notify'
expect 1 a next --via "$tag" -j
[[ $out == *standard.json* ]] || fail 'next did not identify the broken standard'
expect 0 a status
expect 0 a ls -j
expect 0 a limit ls
set_table standard.json '{"batch":{"asks":1},"avoid":["costly"],"terms_share":1}'
set_table limits.json '[{"cost":"waiting","who":"each","per":"now","max":1,"then":"wait"}]'
expect 0 a limit ls
[[ $out != *$'\n'* && $out == 1$'\t'* ]] || fail 'node table did not replace the shipped rows'
item 3 put '{"title":"Held slot"}' ask --origin "$AT2_U"; held=$id
expect 5 put '{"title":"Same account"}' check ask --origin "$AT2_U"
[[ ${out%%$'\n'*} == "$AT2_OVER" ]] || fail 'check did not refuse the full origin account'
expect 5 put '{"title":"Same account"}' ask --origin "$AT2_U"
[[ ${out%%$'\n'*} == "$AT2_OVER" ]] || fail 'then:wait did not refuse with the checked reading'
item 3 put '{"title":"Separate account"}' ask; separate=$id
expect 0 a ls -j
rows_test 'sorted(r["id"] for r in d) == sorted(sys.argv[2:])' "$held" "$separate" <<< "$out" || fail 'blocked call changed the queue'
expect 0 a rm "$held"
item 3 put '{"title":"Same account"}' ask --origin "$AT2_U"; released=$id

set_table limits.json '{}'
broken limits.json ask notify 'check notify' 'record ask'
expect 0 a status
state_is "$released" queued
expect 3 a listen -t .08 "$released"
expect 0 a limit ls
set_table limits.json '[]'
expect 0 a rm "$released"
expect 0 a rm "$separate"

item 3 put '{"title":"costly"}' ask; costly=$id
[[ $out == *$'\nnote words: '* ]] || fail 'well-formed costly item lacked its note'
expect 0 a rm "$costly"
near=$(date -u -d '+1 hour' +%Y-%m-%dT%H:%M:%SZ) || fail 'near deadline'
far=$(date -u -d '+2 hours' +%Y-%m-%dT%H:%M:%SZ) || fail 'far deadline'
item 3 put '{"title":"Far deadline"}' ask --by "$far"; other=$id
item 3 put '{"title":"Topic head"}' ask --by "$near" --topic "$tag"; head=$id
item 3 put '{"title":"No deadline"}' ask; left=$id
item 3 put '{"title":"Topic tail","text":"One two three"}' ask --topic "$tag"; tail=$id
item 3 put '{"title":"Urgent"}' ask --level high; high=$id
expect 0 a next --via "$tag" -j
jtest '[r["id"] for r in d["items"]] == sys.argv[2:]' "$high" <<< "$out" || fail 'level or ordinary batch cap differs'
expect 0 a next --more --via "$tag" -j
jtest '[r["id"] for r in d["items"]] == sys.argv[2:]' "$head" "$tail" "$other" <<< "$out" || fail 'deadline, topic adjacency or --more cap differs'
state_is "$left" queued
