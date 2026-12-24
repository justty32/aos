#!/usr/bin/env bash
# Checks "eca watch" on an eca with a slow stub claude: it follows the running round to its answer, and says so when none runs.
SELF_FORK_NAME=eca-watch . "$(dirname "$(realpath "$0")")/p-self-fork.sh" "$1" "$2"

mkdir -p "$W/stub"
cat >"$W/stub/claude" <<'PY' || bad_setup write-eca-stub
#!/usr/bin/env python3
# Answers each prompt after a few seconds, so that a watch can be asked while the round runs.
import json
import sys
import time

for line in sys.stdin:
    msg = json.loads(line)
    time.sleep(6)
    print(json.dumps({'type': 'result', 'subtype': 'success', 'result': 'slow answer', 'user_message_uuids': [msg['uuid']]}), flush=True)
PY
setup chmod-stub chmod +x "$W/stub/claude"
setup exec-eca k exec --name watched --cwd "$D" --env "PATH=$W/stub:$PATH" "$H/src/eca-claude"
E=$P/watched
setup eca-ready ready "$E"
watch() { timeout 40 aos req "$E" eca watch </dev/null; }
busy() { [[ $(timeout 5 aos req "$E" agent status | head -1) = busy ]]; }
status_word() { timeout 5 aos req "$E" agent status | head -1; }

t idle-watch 0 'no round running (agent status: idle)' '' watch
setup say timeout 25 aos req "$E" agent say 'take your time'
setup is-busy until_true busy
t busy-watch 0 'assistant: slow answer' '' watch
t watch-returned-after-the-answer 0 idle '' status_word
t idle-watch-again 0 'no round running (agent status: idle)' '' watch
finish
