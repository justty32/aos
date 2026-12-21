# Checks explicit and absent speaker identity in answers, history, hooks, and model requests.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/check.sh"
setup "${AM_BRANCH:-}"
dirty=1
record_model --model fake
add_hook before_received -b -- "$AM_HOOK" "$tmp"
add_hook received -- "$AM_HOOK" "$tmp"
speaker=$tmp/nonexistent-speaker
[[ ! -e $speaker ]] || fail 'speaker path must not exist'
out=$(a say --from "$speaker" says so) || fail say
id=$(line_id "$out") || exit 1
listen_is "$id" 'echo: says so'
out=$(a ask -t 2 --from "$speaker" asks so) || fail ask
equal "$out" 'echo: asks so' 'ask answers caller'
out=$(printf 'chat says so\nchat again\n' | a chat --from "$speaker") || fail chat
equal "$out" $'echo: chat says so\necho: chat again' 'chat answers caller'
out=$(AOS_AGENT_SELF="$speaker" a ask -t 2 no sender) || fail 'ask without --from'
equal "$out" 'echo: no sender' 'absent --from is accepted'
a history ls -a -j > "$tmp/history" || fail 'read JSON history'
a history ls -a > "$tmp/plain" || fail 'read plain history'
have_events() {
  local -a files
  shopt -s nullglob; files=("$tmp"/received-*.json); shopt -u nullglob
  ((${#files[@]} == 5))
}
poll have_events || fail 'received hooks did not record all messages'
python3 - "$tmp" "$speaker" <<'PY' || fail 'speaker differs between history, event or model records'
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
speaker = sys.argv[2]
texts = ('says so', 'asks so', 'chat says so', 'chat again', 'no sender')
def check(e):
    if e['text'] == 'no sender':
        assert 'from' not in e, e
    else:
        assert e['from'] == speaker, e
users = [e for e in map(json.loads, (root / 'history').read_text().splitlines()) if e['role'] == 'user']
assert tuple(e['text'] for e in users) == texts
for e in users:
    check(e)
for kind in ('before_received', 'received'):
    events = [json.loads(p.read_text()) for p in root.glob(kind + '-*.json')]
    assert sorted(e['text'] for e in events) == sorted(texts)
    for e in events:
        check(e)
calls = [json.loads(p.read_text())['request'] for p in root.glob('call-*.json')]
assert all(len(c['round']) == 1 for c in calls)
assert sorted(c['round'][0]['text'] for c in calls) == sorted(texts)
for c in calls:
    check(c['round'][0])
    for e in c['history']:
        if e['role'] == 'user':
            check(e)
plain = [l.split('\t', 2) for l in (root / 'plain').read_text().splitlines() if '\tuser' in l]
assert len(plain) == len(texts)
for _, role, text in plain:
    assert role.startswith('user') and (speaker in role) == (text != 'no sender')
PY
