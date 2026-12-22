#!/usr/bin/env bash
# usage-mask.sh: harness eca-usage-mask: the ledger X/eca/usage.jsonl masks the inputs of denied tool calls, each at most 4096 bytes of JSON, and is mode 0600 (no kernel).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-usage-mask "$1" "$2"
rm -rf "$W"; mkdir -p "$W/x"
export PYTHONPATH="$H/lib/base:$H/lib/agent/eca"
out=$(python3 - "$W/x" <<'PY' 2>&1
import json, os, sys
import aos_path  # noqa: F401
import ecallmusage as U
root = sys.argv[1]
d = {'usage': {'input_tokens': 1}, 'result': 'the answer', 'num_turns': 1, 'permission_denials': [
    {'tool_name': 'Bash', 'tool_input': {'command': "curl -H 'Authorization: Bearer sk-abcdefghijklmnopqrstuvwxyz0123' x"}},
    {'tool_name': 'Write', 'tool_input': {'file_path': '/a', 'content': 'A' * 1000000}}]}
U.keep_usage(root, d, 1.0, 'round')
f = os.path.join(root, 'eca', 'usage.jsonl')
raw = open(f).read()
cli = json.loads(raw)['cli']
pd = cli['permission_denials']
print('key-gone', 'sk-abcdefghijklmnopqrstuvwxyz0123' not in raw)
print('masked', '***' in pd[0]['tool_input']['command'])
print('names', [e['tool_name'] for e in pd], 'result' not in cli, cli['num_turns'])
print('bounded', len(raw) < 100000)
print('fits', all(len(json.dumps(e['tool_input'], ensure_ascii=False).encode()) <= 4096 for e in pd))
print('mode', oct(os.stat(f).st_mode & 0o777))
PY
)
chk() { if [ "$(printf '%s\n' "$out" | grep "^$1 ")" = "$1 $2" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '%s\n' "$out" | sed 's/^/  | /'; fi; }
chk key-gone True
chk masked True
chk names "['Bash', 'Write'] True 1"
chk bounded True
chk fits True
chk mode 0o600
finish
