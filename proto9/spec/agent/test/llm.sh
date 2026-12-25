# Checks fake model arguments and failures, retry and chat outcomes, and tools in the proc cwd.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/check.sh"
setup "${AM_LLM:-}"
dirty=1
record_model --model=fake
out=$(a ask -t 2 show args extrakeys) || fail 'model with recorded args/extra reply keys'
equal "$out" 'args=--model=fake' 'arguments reached fake model'
orig_cwd=$(x cwd) || fail 'read proc cwd'
equal "$orig_cwd" "$AOS_OBJ" 'default cwd is instance folder'
cwd_changed=1
mkdir "$tmp/cwd" && x cwd set "$tmp/cwd" >/dev/null || fail 'set proc cwd'

name=$tag
base=$(a tools ls) || fail 'tool list before add'
add_tool "$name" --name "$name" --desc 'Overridden description.' -- "$AM_TOOL" "$tmp/tool-runs"
out=$(a tools add --name "$name" -- "$AM_TOOL" "$tmp/tool-runs"); rc=$?
[[ $rc != 0 && $out =~ [[:alpha:]] ]] || fail 'tool name clash did not refuse in English'
a tools ls -j > "$tmp/tools" || fail 'list tooldefs'
a tools get "$name" > "$tmp/tool" || fail 'get tooldef'
out=$(a ask -t 2 "use $name {}") || fail 'valid tool call'
equal "$out" "tool results: cwd=$tmp/cwd self=$AOS_OBJ" 'tool cwd and endpoint'
out=$(a ask -t 2 "use $name {\"extra\":true}") || fail 'invalid arguments should go to model as result'
[[ $out == 'tool results: '*invalid* ]] || fail "no validation error reached model: $out"
equal "$(cat "$tmp/tool-runs")" ran 'only the valid call ran the tool'
python3 - "$tmp" "$AOS_OBJ" "$name" <<'PY' || fail 'model input, cwd, tool list, or tooldef mismatch'
import json, pathlib, sys
root, agent, name = pathlib.Path(sys.argv[1]), *sys.argv[2:]
listed, = (d for d in map(json.loads, (root / 'tools').read_text().splitlines()) if d['name'] == name)
got = json.loads((root / 'tool').read_text())
assert got.pop('argv') == [str(root / 'tool-runs')]      # "get" adds the words the tool was added with
assert listed == got
assert listed['description'] == 'Overridden description.'
calls = [json.loads(p.read_text()) for p in root.glob('call-*.json')]
assert calls and all(c['request']['agent'] == agent and c['args'] == ['--model=fake'] for c in calls)
changed = [c for c in calls if any(name in e['text'] for e in c['request']['round'])]
assert changed and all(c['cwd'] == str(root / 'cwd') and listed in c['request']['tools'] for c in changed)
PY
a tools rm "$name" >/dev/null || fail 'remove tool'
tools=()
equal "$(a tools ls)" "$base" 'tool removal restores names'

# A single failed fake call leaves the accepted message idle and retryable with its original id.
: > "$tmp/fail"
out=$(a ask -t 2 recover this); rc=$?
[[ $rc == 3 && $out == *'llm failed'*'fake-llm: told to fail (--fail)'* && $out == *listen* ]] || fail "failed ask exit $rc: $out"
id=$(line_id "$out") || exit 1
poll status_is idle || fail 'failed round did not return to idle'
h=$(a history ls -a -j) || fail 'read stopped history'
[[ $h == *'recover this'* ]] || fail 'failed message did not stay in history'
a ctl retry "$id" >/dev/null || fail 'queue retry by id'
listen_is "$id" 'echo: recover this'
python3 - "$tmp" <<'PY' || fail 'expected one failed attempt and one retry'
import json, pathlib, sys
calls = (json.loads(p.read_text()) for p in pathlib.Path(sys.argv[1]).glob('call-*.json'))
assert sum(any(e['text'] == 'recover this' for e in c['request']['round']) for c in calls) == 2
PY

# With -k, an ask whose fake call fails is still waiting at its own timeout.
: > "$tmp/fail"
out=$(a ask -k -t 1 keep trying); rc=$?
[[ $rc == 3 && $out == *timed\ out* && $out == *listen* ]] || fail "keep-waiting ask exit $rc: $out"
id=$(line_id "$out") || exit 1
a ctl cancel "$id" >/dev/null || fail 'cancel stopped id'
out=$(a listen "$id"); rc=$?
[[ $rc == 1 && $out == *cancelled* ]] || fail "cancelled stopped id exit $rc: $out"
h=$(a history ls -a -j) || fail 'read history after cancel'
[[ $h != *'keep trying'* ]] || fail 'cancelled stopped id remained in history'

: > "$tmp/fail"
out=$(printf 'first failed\nsecond answers\n' | a chat) || fail 'chat recovery'
[[ $out == '(llm failed: '*$'\necho: first failed | second answers' ]] || fail "chat did not print failure then shared answer: $out"
add_hook before_received -b -- "$AM_HOOK" "$tmp" refuse
out=$(printf 'decl-test-refused\n' | a chat); rc=$?
[[ $rc == 1 && $out == *'fixture refused this message'* ]] || fail "refused chat exit $rc: $out"
: > "$tmp/fail"
out=$(printf 'decl-test-refused\nstill waiting\n' | a chat); rc=$?
[[ $rc == 3 && $out == *'fixture refused this message'* && $out == *'(llm failed:'* ]] || fail "mixed chat exit $rc: $out"
id=$(line_id "$out") || exit 1
a ctl retry >/dev/null || fail 'queue retry without id'
listen_is "$id" 'echo: still waiting'
