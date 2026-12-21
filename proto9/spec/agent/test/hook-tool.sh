# Checks before_tool copy order, schema boundaries and model-visible results with a local fixture tool.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/branch-check.sh"
setup_branch
add_tool
add_hook before_tool observe record
add_hook before_tool empty empty -b
add_hook before_tool first first -b
add_hook before_tool noisy noisy -b
add_hook before_tool second second -b
add_hook tool result record
add_hook done answer record
add_hook "$tag-fence" fence record

dirty=1
out=$(a ask -t 2 "use $tool {}") || fail 'invalid arguments should reach fake as a result'
[[ $out == 'tool results: '*invalid* ]] || fail "no schema refusal before hooks: $out"
out=$(a ask -t 2 "use $tool {\"text\":\"original\"}") || fail 'rewritten tool call'
eq "$out" 'tool results: {"number":7}' 'model receives tool output without a rewrite note'
for label in observe empty first noisy second result tool-input; do one_event "$label" >/dev/null || exit 1; done
log=$(x log) || fail 'read agent log after malformed hook output'
[[ $log == *"$tag-noisy"*'ignored it'* ]] || fail 'missing English warning for joined stdout and stderr'
a history ls -a -j > "$tmp/history" || fail 'read recorded model calls'
python3 - "$tmp" "$AOS_OBJ" "$tool" <<'PY' || fail 'wrong hook argument copies, tool event, or history'
import json, pathlib, sys
folder, agent, tool = pathlib.Path(sys.argv[1]), *sys.argv[2:]

def record(label):
    p, = folder.glob(label + '.*')
    return json.loads(p.read_bytes())

labels = ['observe', 'empty', 'first', 'noisy', 'second', 'result']
a, b, c, noisy, d, e = (record(name) for name in labels)
original, first, final = {'text': 'original'}, {'text': 'first'}, {'number': 7}
for item in (a, b, c, noisy, d, e):
    assert item['agent'] == agent and item['name'] == tool and item['id'] == e['id']
for item in (a, b, c):
    assert item['args'] == original and 'orig_args' not in item
for item in (noisy, d):
    assert item['args'] == first and item['orig_args'] == original
assert e['args'] == final and e['orig_args'] == original and e['ok'] is True and e['exit'] == 0
assert e['result'] in ('{"number":7}', '{"number":7}\n') and record('tool-input') == final
history = [json.loads(line) for line in (folder / 'history').read_text().splitlines()]
call, = [c for h in history for c in h.get('calls', []) if c['id'] == e['id']]
assert call['name'] == tool and call['args'] == original
PY
for label in observe empty first noisy second; do rm_hook before_tool "$label"; done
add_hook before_tool deny block -b
add_hook before_tool after first -b
out=$(a ask -t 2 "use $tool {\"text\":\"blocked\"}") || fail 'block reason should reach fake as a result'
[[ $out == 'tool results: '*"fixture blocked this action"* ]] || fail "no tool block reason: $out"
a emit "$tag-fence" </dev/null || fail 'emit hook fence'
one_event fence >/dev/null || exit 1
one_event tool-input >/dev/null || exit 1
one_event result >/dev/null || exit 1
late=("$tmp/after".*)
((${#late[@]} == 0)) || fail 'a hook ran after a blocking hook'
python3 - "$tmp" <<'PY' || fail 'done events did not count the valid tool call'
import json, pathlib, sys
rows = [json.loads(p.read_bytes()) for p in pathlib.Path(sys.argv[1]).glob('answer.*')]
row, = [r for r in rows if r['answer'] in ('tool results: {"number":7}', 'tool results: {"number":7}\n')]
assert row['tools'] == 1
PY
