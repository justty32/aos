# Checks agent-specific hook gates, delivery, payloads and the initial started event.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/branch-check.sh"
setup_branch
started=$(one_event started "$AB_WORK") || exit 1
python3 - "$started" "$AOS_OBJ" <<'PY' || fail 'invalid first started event or unavailable callback'
import json, sys
with open(sys.argv[1]) as f:
    d = json.load(f)
assert d['env'] == 'started' and d['event']['agent'] == sys.argv[2] and d['event']['init'] is True
assert d['status'].splitlines()[0] == 'idle'
PY
bash "$AOS_SPEC/../proc/hook/test/hook.sh" --part reg "$tag-reg" agent || fail 'generic agent hook registration'
a emit "$tag-unhandled" </dev/null || fail 'emit without hooks'
out=$(a emit parked </dev/null); rc=$?
[[ $rc != 0 && $out =~ [[:alpha:]] ]] || fail 'emit accepted the reserved parked event'
add_hook "$tag-raw" emitted wait
printf 'literal bytes\n\000{}\n\n' > "$tmp/input"
a emit "$tag-raw" < "$tmp/input" || fail 'emit raw file'
raw_file=$(one_event emitted) || exit 1
cmp -s "$tmp/input" "$raw_file" || fail 'emit changed stdin bytes'
[[ ! -e $tmp/emit-done ]] || fail 'emit waited for notify hook'
: > "$tmp/emit-release"
wait_file "$tmp/emit-done"

add_hook before_received receipt block -b
dirty=1
out=$(a say declined); rc=$?
[[ $rc != 0 && $out == *'fixture blocked this action'* ]] || fail 'say did not give before_received reason'
out=$(a ask -t 2 declined); rc=$?
[[ $rc != 0 && $out == *'fixture blocked this action'* ]] || fail 'ask did not give before_received reason'
eq "$(a history ls -a -j)" '' 'refused input did not enter history'
rm_hook before_received receipt
# Register an existing executable, then make it unavailable before accepting the next message.
cp -- "$AB_HELP" "$tmp/gone" || fail 'copy temporary hook'
chmod +x "$tmp/gone" || fail chmod
hooks+=("before_received:$tag-gone")
a hook before_received add --name "$tag-gone" -b -- "$tmp/gone" >/dev/null || fail 'add hook to be removed from disk'
rm -f -- "$tmp/gone" || fail 'remove temporary hook'
add_hook before_received pass replace -b
add_hook before_llm lm-pass replace -b
add_hook received accepted record
add_hook done answer record
add_hook status transitions record
add_hook llm_failed failure record
add_hook cancelled cancelled record
add_hook "$tag-fence" fence record

id=$(a say unchanged) || fail 'noncallable hook should let say pass'
id=$(mid "$id") || exit 1
reply=$(a listen "$id") || fail 'listen after accept'
eq "$reply" 'echo: unchanged' 'gate stdout did not rewrite message or model input'
one_event answer >/dev/null || exit 1
rm_hook before_llm lm-pass
add_hook before_llm lm-block block -b
out=$(a ask -t 2 model-blocked); rc=$?
[[ $rc == 3 && $out == *blocked*'fixture blocked this action'* ]] || fail "before_llm ask exit $rc: $out"
blocked=$(mid "$out") || exit 1
a ctl cancel "$blocked" >/dev/null || fail 'cancel blocked round'
rm_hook before_llm lm-block
out=$(a ask -t 2 badjson); rc=$?
[[ $rc == 3 ]] || fail "malformed model reply exit $rc: $out"
failed=$(mid "$out") || exit 1
a ctl cancel "$failed" >/dev/null || fail 'cancel failed round'
a emit "$tag-fence" </dev/null || fail 'emit hook fence'
one_event fence >/dev/null || exit 1
python3 - "$tmp" "$AOS_OBJ" "$id" "$blocked" "$failed" "$reply" <<'PY' || fail 'wrong received, done, status, failure or cancellation records'
import json, pathlib, sys
folder, agent, mid, blocked, failed, reply = sys.argv[1:]

def events(label):
    rows = [json.loads(p.read_bytes()) for p in pathlib.Path(folder).glob(label + '.*')]
    assert all(r['agent'] == agent for r in rows)
    return rows

assert {e['id']: e['text'] for e in events('accepted')} == {mid: 'unchanged', blocked: 'model-blocked', failed: 'badjson'}
done, = events('answer')
assert done['ids'] == [mid] and done['answer'] == reply and done['tools'] == 0 and done['pending'] == 0
assert {e['to'] for e in events('transitions')} >= {'busy', 'idle'}
assert {tuple(e['ids']) for e in events('cancelled')} == {(blocked,), (failed,)}
assert any(e['exit'] == 0 for e in events('failure'))
PY
