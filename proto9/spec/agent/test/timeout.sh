# Checks a short model deadline, descendant cleanup, and the reminder sent only to the fake model.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/branch-check.sh"
setup_branch AB2
base=$(a llm timeout) || fail 'read source limit'
[[ $base == '4 s (set'* ]] || fail "source timeout not applied: $base"
time_restore=4
a llm timeout default >/dev/null || fail 'reset timeout'
out=$(a llm timeout) || fail 'read default'
[[ $out =~ ^[0-9]+([.][0-9]+)?\ s\ \(the\ default\)$ ]] || fail "no default limit: $out"
a llm timeout .75 >/dev/null || fail 'set short limit'
out=$(a llm timeout) || fail 'read short limit'
[[ $out == '0.75 s (set'* ]] || fail "command did not override source: $out"
set_recording_model
add_hook llm_failed failure record

dirty=1
out=$(a ask -t 2 decl-timeout); rc=$?
[[ $rc == 3 && $out == 'llm failed: timed out after 0.75 s'* ]] || fail "timed-out model ask exit $rc: $out"
id=$(mid "$out") || exit 1
one_event failure >/dev/null || exit 1
status_idle || fail 'timed-out round is not idle'
[[ -s $tmp/child ]] || fail 'model did not record a child before timeout'
log=$(x log) || fail 'read agent log'
[[ $log == *"llm timed out after 0.75 s (round $id): killed"* ]] || fail 'no model-timeout log line'
python3 - "$tmp" "$AOS_OBJ" <<'PY' || fail 'wrong timeout event, unexpected retry, or live child after timeout'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
event, = map(lambda f: json.loads(f.read_bytes()), p.glob('failure.*'))
assert event['agent'] == sys.argv[2] and event['exit'] == 124 and event['timeout'] == .75
assert len(list(p.glob('model.*'))) == 1
pid, start = (p / 'child').read_text().split()
try:
    stat = pathlib.Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
except FileNotFoundError:
    pass
else:
    assert stat[0] == 'Z' or stat[19] != start
PY
# Leave ample time for the quick replay; the note must still quote the old limit.
a llm timeout 4 >/dev/null || fail 'set retry limit'
a ctl retry "$id" >/dev/null || fail 'retry timed-out id'
a listen "$id" >/dev/null || fail 'answer timed-out id'
a history ls -a -j > "$tmp/history" || fail 'read history after retry'

out=$(a ask -t 2 decl-return-124); rc=$?
[[ $rc == 3 && $out == 'llm failed: fixture returned 124'* ]] || fail "ordinary exit 124: ask exit $rc: $out"
other=$(mid "$out") || exit 1
a ctl retry "$other" >/dev/null || fail 'retry ordinary exit 124'
out=$(a listen "$other") || fail 'answer ordinary exit 124'
eq "$out" 'echo: decl-return-124' 'ordinary failure retry did not receive the reminder'
wait_failures() {
  local files i; for ((i=0; i<60; i++)); do
    files=("$tmp/failure".*)
    ((${#files[@]} >= 2)) && return 0
    sleep .025
  done
  fail 'did not see second failure event'
}
wait_failures
python3 - "$tmp" "$AOS_OBJ" "$id" "$other" <<'PY' || fail 'wrong reminder copies, preserved history, or ordinary failure event'
import json, pathlib, sys
p, agent, mid, other = pathlib.Path(sys.argv[1]), *sys.argv[2:]
calls = [json.loads(f.read_bytes()) for f in p.glob('model.*')]
note = '(the last try at this was cut off after 0.75 s; check what is already done before doing it again)\ndecl-timeout'
initial, retry = sorted((c for c in calls if c['round'][0]['id'] == mid), key=lambda c: len(c['round'][0]['text']))
assert initial['round'] == [{'id': mid, 'text': 'decl-timeout'}]
assert retry['round'] == [{'id': mid, 'text': note}]
assert any(h['role'] == 'user' and h['text'] == note for h in retry['history'])
history = [json.loads(line) for line in (p / 'history').read_text().splitlines()]
assert [h['text'] for h in history if h['role'] == 'user'] == ['decl-timeout']
ordinary = [c for c in calls if c['round'][0]['id'] == other]
assert len(ordinary) == 2 and all(c['round'] == [{'id': other, 'text': 'decl-return-124'}] for c in ordinary)
assert all(not any(note in h['text'] for h in c['history'] if h['role'] == 'user') for c in ordinary)
events = [json.loads(f.read_bytes()) for f in p.glob('failure.*')]
assert len(events) == 2 and all(e['agent'] == agent and e['exit'] == 124 for e in events)
returned, = [e for e in events if 'returned 124' in e['reason']]
assert 'timeout' not in returned
PY
