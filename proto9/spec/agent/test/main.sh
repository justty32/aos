# Checks conversation delivery, ask timeouts, and queued versus joined messages on the private fake agent.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/check.sh"
setup "${AM_MAIN:-}"
dirty=1
record_model --model fake

# Say must return an id even while the agent cannot answer.
paused=1
a ctl pause -t 1 >/dev/null || fail 'pause for say'
out=$(printf 'message from stdin\n' | a say) || fail 'say on stdin'
id=$(line_id "$out") || exit 1
out=$(a ask --queue --timeout .25 should be withdrawn); rc=$?
[[ $rc != 0 && $rc != 3 && $out == *withdrawn* ]] || fail "queued timeout exit $rc: $out"
a ctl resume >/dev/null || fail resume
paused=0
listen_is "$id" 'echo: message from stdin'
h=$(a history ls -a -j) || fail 'read history after withdrawal'
[[ $h != *'should be withdrawn'* ]] || fail 'withdrawn message reached history'

# Wait for the model entry before treating the ask as taken; release only after its timeout reply.
arm
a ask -t 2.5 taken message > "$tmp/ask-out" &
ask_pid=$!
poll entered || fail 'taken ask never reached the model'
wait "$ask_pid"; rc=$?
ask_pid=
out=$(cat "$tmp/ask-out")
[[ $rc == 3 && $out == *timed\ out* && $out == *listen* ]] || fail "taken timeout exit $rc: $out"
id=$(line_id "$out") || exit 1
release
listen_is "$id" 'echo: taken message'

# The first fake reply calls a tool, giving the round another model step.
name=$tag
add_tool "$name" --name "$name" -- "$AM_TOOL" "$tmp/tool-runs"
arm
out=$(a say "use $name {}") || fail 'say tool prompt'
first=$(line_id "$out") || exit 1
poll entered || fail 'first model call did not reach gate'
out=$(a say joins this round) || fail 'say joined message'
joined=$(line_id "$out") || exit 1
out=$(a say --queue gets own round) || fail 'say queued message'
queued=$(line_id "$out") || exit 1
release
answer=$(a listen "$first") || fail 'first round answer'
listen_is "$joined" "$answer"
listen_is "$queued" 'echo: gets own round'
python3 - "$tmp" "$first" "$joined" "$queued" <<'PY' || fail 'model did not receive the joined and queued rounds separately'
import json, pathlib, sys
root, first, joined, queued = sys.argv[1:]
rounds = [[x['id'] for x in json.loads(p.read_text())['request']['round']] for p in pathlib.Path(root).glob('call-*.json')]
assert [first, joined] in rounds and [queued] in rounds
assert not any(queued in r and first in r for r in rounds)
PY
out=$(printf 'chat one\nchat two\n' | a chat) || fail chat
equal "$out" $'echo: chat one\necho: chat two' 'chat answers in input order'
