# Checks parked round isolation, retained answers, retry and cancellation on fake-llm.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/branch-check.sh"
setup_branch
add_hook parked parked record
add_hook llm_failed failed record
add_hook cancelled cancelled record
add_hook done answered record
add_hook "$tag-fence" fence record

dirty=1
held="parkuntil $tmp/retry-ready"
out=$(a ask -t 2 "$held"); rc=$?
[[ $rc == 3 && $out == 'fake-llm: taken, no answer until '* && $out == *'round is parked'* && $out == *'will not go along'* && $out == *listen* ]] \
  || fail "parked ask exit $rc: $out"
first=$(mid "$out") || exit 1
one_event parked >/dev/null || exit 1
status_idle || fail 'a parked round did not leave the agent idle'
out=$(a ask -k -t .5 park); rc=$?
[[ $rc == 3 && $out == 'ask timed out after '* ]] || fail "parked ask -k did not wait for its own timeout: $out"
second=$(mid "$out") || exit 1
[[ $first != "$second" ]] || fail 'two rounds reused one id'
next=$(a say show round) || fail 'send a message after parking'
next=$(mid "$next") || exit 1
answer=$(a listen "$next") || fail 'listen to the independent round'
[[ $answer == round=* ]] || fail "no round copy from fake: $answer"
python3 - "${answer#round=}" "$next" <<'PY' || fail 'a parked message merged into a new round'
import json, sys
assert json.loads(sys.argv[1]) == [{'id': sys.argv[2], 'text': 'show round'}]
PY
# Start listen before making this parked round eligible to be retried.
a listen "$first" > "$tmp/first-answer" &
bg=$!
: > "$tmp/retry-ready"
a ctl retry "$first" >/dev/null || fail 'retry first parked round'
wait "$bg" || fail 'listen to retried first round'
bg=
eq "$(cat "$tmp/first-answer")" "echo: $held" 'retry answers original parked round'
a ctl cancel "$second" >/dev/null || fail 'cancel second parked round by id'
out=$(a listen "$second"); rc=$?
[[ $rc == 1 ]] || fail "listen after cancel by id exit $rc: $out"
out=$(printf 'park\nshow round\n' | a chat); rc=$?
[[ $rc == 3 && $out == '(parked: fake-llm: taken, no answer yet (park))'$'\n''round='* ]] || fail "chat park exit $rc: $out"
third=$(mid "$out") || exit 1
a ctl cancel >/dev/null || fail 'cancel remaining parked round'
out=$(a listen "$third"); rc=$?
[[ $rc == 1 ]] || fail "listen after cancel all exit $rc: $out"
a history ls -a -j > "$tmp/history" || fail 'read answer history'
a emit "$tag-fence" </dev/null || fail 'emit event fence'
one_event fence >/dev/null || exit 1
python3 - "$tmp" "$AOS_OBJ" "$first" "$second" "$next" "$third" "$held" <<'PY' || fail 'wrong parked/cancelled events or answer IDs'
import json, pathlib, sys
folder, agent, first, second, nxt, third, held = sys.argv[1:]
p = pathlib.Path(folder)

def events(label):
    rows = [json.loads(f.read_bytes()) for f in p.glob(label + '.*')]
    assert all(r['agent'] == agent for r in rows)
    return rows

assert not events('failed')
parks = {tuple(r['ids']): r['reason'] for r in events('parked')}
assert set(parks) == {(first,), (second,), (third,)}
assert parks[(first,)] == f'fake-llm: taken, no answer until {held.split()[1]} is there (parkuntil)\n'
assert parks[(second,)] == parks[(third,)] == 'fake-llm: taken, no answer yet (park)\n'
assert {tuple(r['ids']) for r in events('cancelled')} == {(second,), (third,)}
assert [first] in [r['ids'] for r in events('answered')]
history = [json.loads(line) for line in (p / 'history').read_text().splitlines()]
assert any(r.get('ids') == [nxt] and r['text'].startswith('round=') for r in history)
assert any(r.get('ids') == [first] and r['text'] == 'echo: ' + held for r in history)
assert not any(r.get('role') == 'user' and r['text'] == 'park' for r in history)
PY
