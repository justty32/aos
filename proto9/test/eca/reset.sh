#!/usr/bin/env bash
# reset.sh: harness eca-reset: an eca at a used-up usage limit: the reset time read, one letter to each sender, going on by itself once (reset.py: a fake claude, a clock of the test's, no kernel).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-reset "$1" "$2"
rm -rf "$W"; mkdir -p "$W/bin"
cat > "$W/bin/claude" <<PY
#!/usr/bin/env python3
# fake claude: one line a call into $W/calls; fails with the text in $W/says while that file is there, else answers
import json, os, sys
says = "$W/says"
for line in sys.stdin:
    try:
        m = json.loads(line)
    except ValueError:
        continue
    open("$W/calls", "a").write("call\n")
    bad = os.path.exists(says)
    print(json.dumps({"type": "result", "subtype": "success", "is_error": bad, "result": open(says).read() if bad else "fine",
                      "num_turns": 1, "usage": {"input_tokens": 1, "output_tokens": 1}, "user_message_uuids": [m.get("uuid")]}), flush=True)
PY
chmod +x "$W/bin/claude"
out=$(PATH="$W/bin:$PATH" TZ=Asia/Taipei timeout 60 python3 "$HERE/reset.py" "$H" "$W" 2>"$W/err"); rc=$?
printf '%s\n' "$out"
pass=$(printf '%s\n' "$out" | grep -c '^PASS '); fail=$(printf '%s\n' "$out" | grep -c '^FAIL ')
[ $rc = 0 ] || { fail=$((fail+1)); echo "FAIL reset.py exited $rc"; tail -5 "$W/err"; }
finish
