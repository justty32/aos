# Checks agent-only pause/resume, live cancellation, history edits, system prompt, and clear.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/check.sh"
setup "${AM_MAIN:-}"
dirty=1
record_model --model fake

# A timed-out pause still halts the agent at the next boundary, without changing proc state.
proc_state=$(cat "$AOS_OBJ/state") || fail 'read proc state'
arm
out=$(a say hold for pause) || fail say
old=$(line_id "$out") || exit 1
poll entered || fail 'pause round never reached the model'
paused=1
out=$(a ctl pause --timeout .2); rc=$?
[[ $rc == 3 && $out =~ [[:alpha:]] ]] || fail "pause timeout exit $rc: $out"
release
listen_is "$old" 'echo: hold for pause'
poll status_is paused || fail 'timed-out pause did not take effect'
equal "$(cat "$AOS_OBJ/state")" "$proc_state" 'agent pause left proc state unchanged'

printf 'first\nmultiline\n' | a history append >/dev/null || fail 'append default role'
printf 'draft' | a history append --role assistant >/dev/null || fail 'append assistant'
printf 'replacement\ntext' | a history set -1 >/dev/null || fail 'set last entry'
h=$(a history ls -a -j) || fail 'read edited history'
printf '%s\n' "$h" | python3 -c '
import json, sys
u, a = [json.loads(s) for s in sys.stdin][-2:]
assert (u["role"], u["text"]) == ("user", "first\nmultiline")
assert (a["role"], a["text"]) == ("assistant", "replacement\ntext")
' || fail 'append or set produced wrong history'
usage=$(a tokens -j) || fail 'read tokens before summarize'
printf 'manual summary' | a history summarize -2- >/dev/null || fail summarize
out=$(a history ls -1) || fail 'read summary'
equal "${out##*$'\t'}" 'manual summary' 'range replaced by summary'
equal "$(a tokens -j)" "$usage" 'summarize made no llm call'
a history rm -1 >/dev/null || fail 'remove summary'
equal "$(a history ls -a | wc -l)" 2 'only original answer pair remains'

a system > "$tmp/original-system" || fail 'save system prompt'
mv "$tmp/original-system" "$tmp/system" || fail 'arm system restoration'
printf 'fixture system prompt\n' | a system set >/dev/null || fail 'system set'
equal "$(a system)" 'fixture system prompt' 'system readback'
out=$(a say show system) || fail 'queue while paused'
queued=$(line_id "$out") || exit 1
out=$(a clear) || fail 'clear with inbox only'
equal "$out" '' 'clear output'
equal "$(a history ls -a)" '' 'clear history'
equal "$(a system)" 'fixture system prompt' 'clear keeps system'
after=$(a tokens -j) || fail 'read tokens after clear'
python3 - "$usage" "$after" <<'PY' || fail 'clear did not reset last and preserve total'
import json, sys
before, after = map(json.loads, sys.argv[1:])
assert before['last'] is not None and after['last'] is None and before['total'] == after['total']
PY
listen_is "$old" 'echo: hold for pause'
a ctl resume >/dev/null || fail resume
paused=0
listen_is "$queued" 'system=fixture system prompt'

# Cancel a round while it is in the model; only that round's entries disappear.
h=$(a history ls -a -j) || fail 'read history before cancel'
arm
out=$(a say discard this round) || fail say
id=$(line_id "$out") || exit 1
poll entered || fail 'cancel round never reached the model'
out=$(a clear); rc=$?
[[ $rc == 1 && $out == *"$id"* ]] || fail "clear during round exit $rc: $out"
active=$(a history ls -a -j) || fail 'read active history'
[[ $active == *'discard this round'* ]] || fail 'refused clear removed running message'
out=$(a ctl cancel "$id"); rc=$?
[[ $rc != 0 && $out =~ [[:alpha:]] ]] || fail 'cancel by running id did not refuse in English'
a ctl cancel >/dev/null || fail 'cancel running round'
out=$(a listen "$id"); rc=$?
[[ $rc == 1 && $out == *cancelled* ]] || fail "cancelled listen exit $rc: $out"
release
equal "$(a history ls -a -j)" "$h" 'cancel removed only that round'
