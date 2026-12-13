# tests/34j-steps.sh: run.sh section 34j (12-13, task 007 view-steps-plan; line alt-steps-1213): the steps of an eca
# screen -- ./eca-steps-hook X (one line a PreToolUse / PostToolUse into X/eca/steps/events.jsonl: each field, the input
# cut at 4 KiB with its length and sha256, keys masked, no tool output and no env value, X/eca/steps/off, bad input
# (not JSON, empty, long, control characters, fields missing) exits 0 quietly and breaks no line, 50 at once, the
# rename at 16 MiB alone and at once) and ./eca-steps-view (each tool's reading, Bash by the rules of anchor-1213's
# shell.lua -- the Python port gives what shell.lua gives --, pairs and the steps without a Post, the same bytes again,
# the 16 MiB cap of the view), and the settings eca open writes (PreToolUse and PostToolUse run eca-steps-hook X).
# Fake hook inputs only: no Claude Code, no model. Sourced by run.sh in order (uses $W, $ME, x, t, c, ok, no).
echo; echo "# 34j. eca steps: eca-steps-hook and eca-steps-view (12-13, task 007)"

SJ=$W/st34j; XJ=$SJ/X; mkdir -p "$XJ"; HKJ=$ME/eca-steps-hook; VWJ=$ME/eca-steps-view; EVJ=$XJ/eca/steps/events.jsonl
# hj X JSON: one hook call (stdin JSON) for root X; RC, OUT as x
hj() { local IN=$2; x "$HKJ" "$1"; }      # IN not in the env: 300 KB would not pass exec
# pyj FILE EXPR: EXPR (Python, true = pass) over L = the JSON lines of FILE (bad lines -> None), last = L[-1]
pyj() { python3 -c 'import json,sys,hashlib
def p(l):
    try: return json.loads(l)
    except ValueError: return None
L=[p(l) for l in open(sys.argv[1], "rb")] if __import__("os").path.exists(sys.argv[1]) else []
last=L[-1] if L else {}
sys.exit(0 if eval(sys.argv[2]) else 1)' "$1" "$2"; }
quiet() { [ "$RC" = 0 ] && [ -z "$OUT" ]; }
PREJ='{"hook_event_name": "PreToolUse", "session_id": "s1", "transcript_path": "/t/s1.jsonl", "cwd": "/w", "permission_mode": "default", "tool_name": "Bash", "tool_input": {"command": "ls /tmp", "description": "list"}, "tool_use_id": "tu1", "agent_id": "a1", "agent_type": "general-purpose", "parent_tool_use_id": "tu0", "agent_meta": {"x": 1}, "foo": "bar"}'

# --- the fields ---
hj "$XJ" "$PREJ"; c "34j.1 a PreToolUse: exit 0, prints nothing, one line in X/eca/steps/events.jsonl" bash -c '[ "$1" = 0 ] && [ -z "$2" ] && [ "$(grep -c . "$3")" = 1 ]' _ "$RC" "$OUT" "$EVJ"
c "34j.1 ... seq 1, at, hook, session_id, transcript_path, cwd, permission_mode, tool_name, tool_use_id, tool_input as given" pyj "$EVJ" 'last["seq"] == 1 and isinstance(last["at"], float) and last["hook"] == "PreToolUse" and last["session_id"] == "s1" and last["transcript_path"] == "/t/s1.jsonl" and last["cwd"] == "/w" and last["permission_mode"] == "default" and last["tool_name"] == "Bash" and last["tool_use_id"] == "tu1" and last["tool_input"] == {"command": "ls /tmp", "description": "list"} and "cut" not in last'
c "34j.1 ... a subagent's fields as they came (agent_id, agent_type, parent_tool_use_id); a dict under such a name and other fields not kept" pyj "$EVJ" 'last["agent_id"] == "a1" and last["agent_type"] == "general-purpose" and last["parent_tool_use_id"] == "tu0" and "agent_meta" not in last and "foo" not in last and "hook_event_name" not in last'
hj "$XJ" '{"hook_event_name": "PostToolUse", "session_id": "s1", "cwd": "/w", "tool_name": "Bash", "tool_input": {"command": "ls /tmp"}, "tool_use_id": "tu1", "tool_response": {"stdout": "OUTPUT-NOT-KEPT", "stderr": "", "interrupted": false}}'
c "34j.2 a PostToolUse: done true, interrupted false, seq 2; nothing of tool_response" pyj "$EVJ" 'last["seq"] == 2 and last["done"] is True and last["interrupted"] is False and "tool_response" not in last and b"OUTPUT-NOT-KEPT" not in open(sys.argv[1], "rb").read()'
hj "$XJ" '{"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Bash", "tool_input": {"command": "sleep 9"}, "tool_use_id": "tu2", "tool_response": {"interrupted": true}}'
c "34j.2 ... interrupted true when the tool says so" pyj "$EVJ" 'last["interrupted"] is True and last["done"] is True'
hj "$XJ" '{"hook_event_name": "PostToolUseFailure", "session_id": "s1", "tool_name": "Bash", "tool_input": {"command": "false"}, "tool_use_id": "tu3", "error": "ERR-NOT-KEPT", "is_interrupt": false}'
c "34j.2 ... PostToolUseFailure (when it comes): done false; its error not kept" pyj "$EVJ" 'last["done"] is False and last["interrupted"] is False and b"ERR-NOT-KEPT" not in open(sys.argv[1], "rb").read()'
N34J=$(grep -c . "$EVJ")
hj "$XJ" '{"hook_event_name": "SessionStart", "session_id": "s1"}'; hj "$XJ" '{"hook_event_name": "UserPromptSubmit", "prompt": "x"}'
c "34j.2 ... other hook events write nothing" [ "$(grep -c . "$EVJ")" = "$N34J" ]
IN=$PREJ x env MY_API_TOKEN=envsecret-34j AOS_HOME=/envpath-34j "$HKJ" "$XJ"
c "34j.3 no value of the hook's environment is kept (MY_API_TOKEN, AOS_HOME)" bash -c '[ "$(grep -c . "$1")" = "$2" ] && ! grep -q "envsecret-34j\|envpath-34j" "$1"' _ "$EVJ" "$((N34J + 1))"

# --- keys masked (the table in README) ---
hj "$XJ" "$(python3 -c 'import json; print(json.dumps({"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "Bash", "tool_use_id": "tm", "tool_input": {"command": "GITHUB_TOKEN=ghp_abcdefghij1234567890 gh api; export OPENAI_API_KEY=\"sk-proj-abc def\"; MY_SECRET=\x27x y\x27 PASSWORD=hunter2 run; curl -H \"Authorization: Bearer abcdefghijkl123\" u; echo Bearer zyxwvutsrq987654; echo sk-ant-api03-abcdefghijklmnopqrstuv; git clone https://me:pa55word@github.com/x; mysql --password=hunter3 -u root; echo KEYBOARD=1 hello", "headers": {"Authorization": "Basic Zm9vOmJhcg==", "Accept": "text/plain"}, "content": "{\"api_key\": \"abc123\", \"name\": \"n\"}\n-----BEGIN RSA PRIVATE KEY-----\nMIIEow\n-----END RSA PRIVATE KEY-----\ndone"}}))')"
c "34j.4 masked: *_TOKEN=, *_API_KEY=\"...\", *_SECRET='...', PASSWORD=, Authorization:, Bearer, sk-..., user:pass@ in a URL, --password=, a JSON api_key, a header dict, a PEM key" pyj "$EVJ" 'all(s not in json.dumps(last) for s in ("ghp_abc", "sk-proj", "abc def", "x y", "hunter2", "abcdefghijkl123", "zyxwvutsrq987654", "api03", "pa55word", "hunter3", "Zm9vOmJhcg", "abc123", "MIIEow"))'
c "34j.4 ... each says what it was (NAME=***, NAME=\"***\" in its own quotes, Authorization: ***, Bearer ***, sk-***, me:***@, --password=***, \"api_key\": \"***\") and the rest is left (KEYBOARD=1 hello, Accept, done)" pyj "$EVJ" 'all(s in last["tool_input"]["command"] for s in ("GITHUB_TOKEN=*** gh api", "OPENAI_API_KEY=\"***\";", "MY_SECRET=\x27***\x27 PASSWORD=*** run", "Authorization: ***", "echo Bearer ***", "echo sk-***", "https://me:***@github.com", "--password=*** -u root", "KEYBOARD=1 hello")) and last["tool_input"]["headers"] == {"Authorization": "***", "Accept": "text/plain"} and "\"api_key\": \"***\"" in last["tool_input"]["content"] and "PRIVATE KEY-----***" in last["tool_input"]["content"] and "done" in last["tool_input"]["content"]'

# --- cut at 4 KiB ---
hj "$XJ" "$(python3 -c 'import json; print(json.dumps({"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "Write", "tool_use_id": "tw", "tool_input": {"file_path": "/w/big.txt", "content": "é" * 9000 + " MY_TOKEN=zz"}}))')"
c "34j.5 a Write of 9000 characters: cut true, input_len (bytes of the input as it came), input_sha256 of the masked whole, file_path whole, content ends ...[cut], tool_input within 4096 bytes" pyj "$EVJ" 'last["cut"] is True and last["input_len"] == len(json.dumps({"file_path": "/w/big.txt", "content": "é" * 9000 + " MY_TOKEN=zz"}, ensure_ascii=False).encode()) and "bounded" not in last and last["input_sha256"] == hashlib.sha256(json.dumps({"file_path": "/w/big.txt", "content": "é" * 9000 + " MY_TOKEN=***"}, ensure_ascii=False).encode()).hexdigest() and last["tool_input"]["file_path"] == "/w/big.txt" and last["tool_input"]["content"].endswith("...[cut]") and len(json.dumps(last["tool_input"], ensure_ascii=False).encode()) <= 4096'
hj "$XJ" "$(python3 -c 'import json; print(json.dumps({"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "Bash", "tool_use_id": "tb", "tool_input": {"command": "echo " + "a" * 6000 + "; pkill x"}}))')"
c "34j.5 ... a Bash command of 6000 bytes: cut, its line under 5000 bytes" bash -c 'l=$(tail -1 "$1"); [ ${#l} -lt 5000 ] && printf "%s" "$l" | grep -q "\"cut\": true"' _ "$EVJ"
hj "$XJ" "$(python3 -c 'import json; print(json.dumps({"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "X", "tool_use_id": "tx", "tool_input": {"k%d" % i: i for i in range(2000)}}))')"
c "34j.5 ... an input of 2000 small fields: its first 256 kept, cut and bounded true, input_len of all 2000" pyj "$EVJ" 'list(last["tool_input"]) == ["k%d" % i for i in range(256)] and last["cut"] is True and last["bounded"] is True and last["input_len"] == len(json.dumps({"k%d" % i: i for i in range(2000)}))'
hj "$XJ" "$(python3 -c 'import json; print(json.dumps({"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "X", "tool_use_id": "tx", "tool_input": {"k%d" % i: "v" * 30 for i in range(200)}}))')"
c "34j.5 ... 200 fields of 30 characters (nothing to shorten under 16): kept as {\"_cut\": the first 2048 bytes}" pyj "$EVJ" 'list(last["tool_input"]) == ["_cut"] and last["cut"] is True'

# --- off, bad input ---
N34J=$(grep -c . "$EVJ"); touch "$XJ/eca/steps/off"; hj "$XJ" "$PREJ"
c "34j.6 X/eca/steps/off: exit 0, nothing kept" bash -c '[ "$1" = 0 ] && [ "$(grep -c . "$2")" = "$3" ]' _ "$RC" "$EVJ" "$N34J"
rm "$XJ/eca/steps/off"; hj "$XJ" "$PREJ"; c "34j.6 ... off gone: kept again" [ "$(grep -c . "$EVJ")" = $((N34J + 1)) ]
N34J=$(grep -c . "$EVJ"); BAD34J=0
for b in 'not json' '' '[1, 2]' '"a string"' '{"hook_event_name": "PreToolUse", "session_id": "s1", "tool_input": {"command": "a
b"}}' '{"hook_event_name": "PreToolUse", "tool_input": {"command": "ls"' "$(printf '\001\002\033[31m')" "$(head -c 300000 /dev/zero | tr '\0' x)"; do
  hj "$XJ" "$b"; quiet || BAD34J=$((BAD34J + 1))
done
c "34j.7 bad input (not JSON, empty, an array, a string, a raw newline in a string, cut off, control bytes, 300 KB of x): exit 0, nothing printed, nothing kept" bash -c '[ "$1" = 0 ] && [ "$(grep -c . "$2")" = "$3" ]' _ "$BAD34J" "$EVJ" "$N34J"
hj "$XJ" '{"hook_event_name": "PreToolUse"}'; quiet && hj "$XJ" '{"hook_event_name": "PostToolUse", "tool_response": "x"}'; quiet && hj "$XJ" '{"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "Bash", "tool_input": {"command": "echo \u0007\u0000\u001b[0m \ud800"}}'
c "34j.7 ... fields missing, escaped control characters and a lone surrogate: kept, every line is still a JSON object" pyj "$EVJ" 'len(L) == '"$((N34J + 3))"' and all(isinstance(d, dict) for d in L) and "\u0007" in last["tool_input"]["command"]'
hj "$XJ" "$(python3 -c 'import json; print(json.dumps({"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Read", "tool_input": {"file_path": "/w/f"}, "tool_use_id": "tr", "tool_response": {"file": {"content": "y" * 20000000}}}))')"
c "34j.7 ... a PostToolUse of 20 MB (a big tool_response): exit 0 quietly, one short line" bash -c '[ "$1" = 0 ] && [ -z "$2" ] && [ "$(tail -1 "$3" | wc -c)" -lt 400 ]' _ "$RC" "$OUT" "$EVJ"
hj "$SJ/nothere" "$PREJ"; RC1=$RC; hj "rel/X" "$PREJ"
c "34j.7 ... X not there or not absolute: exit 0, nothing made" bash -c '[ "$1" = 0 ] && [ "$2" = 0 ] && [ ! -e "$3/nothere" ] && [ ! -e rel ]' _ "$RC1" "$RC" "$SJ"

# --- 50 at once, the rename at 16 MiB ---
XC=$SJ/C; mkdir -p "$XC"
PJ=()      # wait only for these (run.sh's own background kernels never end)
for i in $(seq 50); do printf '{"hook_event_name": "PreToolUse", "session_id": "c", "tool_name": "Bash", "tool_use_id": "c%s", "tool_input": {"command": "%s"}}' "$i" "$(head -c 3000 /dev/zero | tr '\0' y)" | "$HKJ" "$XC" & PJ+=($!); done; wait "${PJ[@]}"
c "34j.8 50 hooks at once: 50 lines, each a JSON object, seq 1..50 once each" pyj "$XC/eca/steps/events.jsonl" 'len(L) == 50 and all(isinstance(d, dict) for d in L) and sorted(d["seq"] for d in L) == list(range(1, 51)) and len({d["tool_use_id"] for d in L}) == 50'
XR=$SJ/R; mkdir -p "$XR/eca/steps"; python3 -c 'import sys
open(sys.argv[1] + "/events.1.jsonl", "w").write("{\"old\": 1}\n")
l = "{\"filler\": \"" + "z" * 1000 + "\"}\n"; n = (16 * 1024 * 1024 - 300) // len(l)
open(sys.argv[1] + "/events.jsonl", "w").write(l * n + "{\"pad\": \"" + "p" * (16 * 1024 * 1024 - 300 - n * len(l) - 12) + "\"}\n")' "$XR/eca/steps"
SZ34J=$(stat -c %s "$XR/eca/steps/events.jsonl"); hj "$XR" "$PREJ"
c "34j.9 events.jsonl at 16 MiB - 300 bytes and a line that does not fit: renamed events.1.jsonl (the older one gone), a new events.jsonl with that line" bash -c '[ "$(stat -c %s "$1/events.1.jsonl")" = "$2" ] && [ "$(grep -c . "$1/events.jsonl")" = 1 ] && grep -q "\"tu1\"" "$1/events.jsonl" && ! grep -q "\"old\"" "$1"/events*.jsonl' _ "$XR/eca/steps" "$SZ34J"
for i in $(seq 30); do hj "$XR" "$PREJ"; done
c "34j.9 ... under the cap no rename: 31 lines" [ "$(grep -c . "$XR/eca/steps/events.jsonl")" = 31 ]
mv "$XR/eca/steps/events.1.jsonl" "$XR/eca/steps/events.jsonl"; N34J=$(grep -c . "$XR/eca/steps/events.jsonl")
PJ=(); for i in $(seq 20); do printf '%s' "$PREJ" | "$HKJ" "$XR" & PJ+=($!); done; wait "${PJ[@]}"
c "34j.9 ... 20 hooks at once at the cap: one rename, nothing lost (the old lines in events.1.jsonl, 20 new ones), every line whole" bash -c '[ "$(grep -c . "$1/events.1.jsonl")" = "$2" ] && [ "$(grep -c . "$1/events.jsonl")" = 20 ] && python3 -c "import json,sys; [json.loads(l) for f in sys.argv[1:] for l in open(f)]" "$1/events.jsonl" "$1/events.1.jsonl"' _ "$XR/eca/steps" "$N34J"

. "$ME/tests/34j-steps-view.sh"
. "$ME/tests/34j-steps-mask.sh"
. "$ME/tests/34j-steps-bash.sh"
