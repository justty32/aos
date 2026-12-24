#!/usr/bin/env bash
# Checks the other ways an agent forks itself: ID "." (into its own kernel, also shut in) and an eca with --finished --recap.
SELF_FORK_NAME=self-fork-own . "$(dirname "$(realpath "$0")")/p-self-fork.sh" "$1" "$2"

own_fork() { timeout 45 "$FORK" "$P/$1" . "${@:2}"; }      # own_fork AGENT NEW...: asked from outside
cwd_of() { timeout 25 aos req "$1" cwd; }

# (f): an fsm agent that carries kernel forks itself from its own tool; the child is under it
start_agent own --cwd "$D"
setup own-kernel aos req "$P/own" ext add kernel
setup own-first ask "$P/own" 'first question'
setup own-idle ready "$P/own"
done_one=$(history_of "$P/own") || bad_setup snapshot
script f '$AOS_AGENT_SELF' . kid --finished --apply --start
t own-fork 0 '' '' eval 'ask "$P/own" "do shell $D/f.sh" >"$W/f.out" && has "fork-rc=0" "$W/f.out"'
KID=$P/own/kernel/procs/kid
t own-child-ready 0 '' '' ready "$KID"
t own-child-is-under-parent 0 '' '' test -d "$KID" -a ! -e "$P/kid"
t own-child-history 0 "$done_one" '' history_of "$KID"
t own-child-cwd 0 "$D" '' cwd_of "$KID"
t own-child-forked-from 0 own '' python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["forked"]["from"])' "$KID/agent/save.json"
t own-child-answers 0 'fixture answer' '' ask "$KID" 'what do you know?'

start_agent nokern --cwd "$D"
t no-kernel-refused-in-preview 0 '' '' refuses 'kernel' own_fork nokern x
t no-kernel-refused-on-apply 0 '' '' refuses 'kernel' own_fork nokern x --apply
t no-kernel-created-nothing 0 '' '' test ! -e "$P/nokern/kernel/procs/x" -a ! -e "$P/nokern/kernel/procs/x.forking"

# The cwd: the parent's own instance is as none given; a folder below it needs --cwd.
start_agent homebody
setup homebody-kernel aos req "$P/homebody" ext add kernel
t instance-cwd-fork 0 kid '' own_fork homebody kid --apply --start
t instance-cwd-child-ready 0 '' '' ready "$P/homebody/kernel/procs/kid"
t instance-cwd-not-passed 0 "$P/homebody/kernel/procs/kid" '' cwd_of "$P/homebody/kernel/procs/kid"
setup below mkdir "$P/homebody/sub"
setup cwd-set aos req "$P/homebody" cwd set "$P/homebody/sub"
t cwd-below-instance-refused 0 '' '' refuses 'inside the parent.*--cwd' own_fork homebody kid2
t cwd-below-instance-with-flag 0 kid2 '' own_fork homebody kid2 --cwd "$D" --apply --start
t cwd-flag-child-ready 0 '' '' ready "$P/homebody/kernel/procs/kid2"
t cwd-flag-used 0 "$D" '' cwd_of "$P/homebody/kernel/procs/kid2"

# The log: "." has no --like to carry it over, so the child gets the parent's log name when the parent has one.
logs_of() { find "$1" -maxdepth 1 \( -name log -o -name 'log.*' \) -printf '%f\n'; }
start_agent logged --cwd "$D" --log log.txt
setup logged-kernel aos req "$P/logged" ext add kernel
t logged-parent-has-log 0 log.txt '' logs_of "$P/logged"
t logged-fork 0 logkid '' own_fork logged logkid --apply --start
t logged-child-ready 0 '' '' ready "$P/logged/kernel/procs/logkid"
t logged-child-has-the-log 0 log.txt '' logs_of "$P/logged/kernel/procs/logkid"
t unlogged-parent-has-no-log 0 '' '' logs_of "$P/homebody"
t unlogged-child-has-no-log 0 '' '' logs_of "$P/homebody/kernel/procs/kid"

# (g): an eca forks itself in its own turn
mkdir -p "$W/stub"
cat >"$W/stub/claude" <<'PY' || bad_setup write-eca-stub
#!/usr/bin/env python3
# Records each prompt; asked to fork, it writes a recap and runs aos-fork on its own agent, without and with --recap.
import json
import os
import subprocess
import sys

with open(os.environ['FORK_CLAUDE_LOG'], 'a', encoding='utf-8') as log:
    for line in sys.stdin:
        msg = json.loads(line)
        prompt = msg['message']['content']
        print(json.dumps({'argv': sys.argv[1:], 'prompt': prompt}), file=log, flush=True)
        if 'fork yourself' in str(prompt):
            me = os.environ['AOS_AGENT_SELF']
            recap = os.environ['FORK_CLAUDE_LOG'] + '.recap'
            with open(recap, 'w', encoding='utf-8') as fh:
                fh.write('Recap written in the open round.')
            cmd = [os.environ['AOS_HOME'] + '/bin/aos-fork', me.rsplit('/kernel/procs/', 1)[0], os.path.basename(me), 'eca-kid', '--finished', '--apply']
            with open(os.environ['FORK_CLAUDE_LOG'] + '.fork', 'w', encoding='utf-8') as out:
                for words in (cmd, cmd + ['--recap', recap]):
                    p = subprocess.run(words, capture_output=True, text=True, timeout=40, stdin=subprocess.DEVNULL)
                    print(f'rc={p.returncode} {p.stdout}{p.stderr}', file=out)
        print(json.dumps({'type': 'result', 'subtype': 'success', 'result': 'stub ok',
                          'user_message_uuids': [msg['uuid']]}), flush=True)
PY
setup chmod-stub chmod +x "$W/stub/claude"
setup exec-eca k exec --name eca-self --cwd "$D" --env "PATH=$W/stub:$PATH" --env "FORK_CLAUDE_LOG=$W/claude.jsonl" "$H/src/eca-claude"
setup eca-ready ready "$P/eca-self"
setup eca-first ask "$P/eca-self" 'an earlier turn'
setup guard-folder mkdir -p "$P/eca-self/eca/guard"
echo block >"$P/eca-self/eca/guard/mode" || bad_setup guard-mode
printf '{"scratch": ["%s/"], "repos": ["%s/repo/"]}\n' "$D" "$W" >"$P/eca-self/eca/guard/conf.json" || bad_setup guard-conf
t eca-turn-forks 0 'stub ok' '' ask "$P/eca-self" 'now fork yourself'
t eca-without-recap-refused 0 '' '' has '^rc=1 aos-fork: eca agents need --recap FILE: a CLI conversation cannot be copied' "$W/claude.jsonl.fork"
t eca-with-recap-forked 0 '' '' has '^rc=0 eca-kid' "$W/claude.jsonl.fork"
t eca-kid-guard-mode 0 '' '' cmp "$P/eca-self/eca/guard/mode" "$P/eca-kid/eca/guard/mode"
t eca-kid-guard-conf 0 '' '' cmp "$P/eca-self/eca/guard/conf.json" "$P/eca-kid/eca/guard/conf.json"
t eca-kid-starts 0 '' '' eval 'k start eca-kid >/dev/null && ready "$P/eca-kid"'
t eca-kid-answers 0 'stub ok' '' ask "$P/eca-kid" 'what next?'
eca_fresh() {
  python3 -I - "$W/claude.jsonl" "$P" <<'PY'
import json
from pathlib import Path
import sys

rows = [json.loads(line) for line in Path(sys.argv[1]).read_text(encoding='utf-8').splitlines()]
argv, prompt = rows[-1]['argv'], rows[-1]['prompt']
old, new = (json.loads((Path(sys.argv[2]) / p / 'eca/session.json').read_text())['session'] for p in ('eca-self', 'eca-kid'))
assert prompt == 'Recap written in the open round.\n\nwhat next?', f'wrong first prompt: {prompt!r}'
assert new != old and '--resume' not in argv and old not in argv, f'the child went on with the parent session: {argv}'
PY
}
t eca-kid-starts-with-recap-fresh 0 '' '' eca_fresh

# (h): a shut-in agent forks itself; the child runs inside the same box
if ! command -v bwrap >/dev/null; then
  echo "NOTE shut-in case skipped: no bwrap (no PASS counted)"
else
  mkdir -p "$W/outside" && echo 'outside-secret' >"$W/outside/secret" || bad_setup outside
  cat >"$D/boxtool" <<'PY' || bad_setup write-boxtool
#!/usr/bin/env python3
# A tool of the agent's own: runs the command inside the agent's box as it is (the shell tool's inner box takes no requests).
import json
import subprocess
import sys

if sys.argv[1:] == ['tooldef']:
    print(json.dumps({'name': 'box_run', 'description': 'run', 'inputSchema': {'type': 'object', 'properties': {'command': {'type': 'string'}}}}))
else:
    p = subprocess.run(['bash', '-c', json.load(sys.stdin)['command']], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    print(p.stdout + p.stderr)
PY
  setup chmod-boxtool chmod +x "$D/boxtool"
  echo "{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"sys\"],\"rw\":[\"$D\"]},\"net\":\"off\",\"ps\":\"own\",\"env\":[\"PATH\",\"LANG\",\"AOS_HOME\"]}" >"$W/ns.json"
  start_agent boxed --cwd "$D" --ns "$W/ns.json"
  setup boxed-kernel aos req "$P/boxed" ext add kernel
  setup boxed-boxtool aos req "$P/boxed" agent tools add "$D/boxtool"
  echo "cat $W/outside/secret 2>&1; echo \"cat-rc=\$?\"" >"$D/peek.sh"
  t boxed-parent-cannot-read-outside 0 '' '' eval 'ask "$P/boxed" "do box_run $D/peek.sh" >"$W/peek0.out" && has "cat-rc=1" "$W/peek0.out"'
  setup boxed-idle ready "$P/boxed"
  script h '$AOS_AGENT_SELF' . boxkid --finished --apply --start
  t boxed-self-fork 0 '' '' eval 'ask "$P/boxed" "do box_run $D/h.sh" >"$W/h.out" && has "fork-rc=0" "$W/h.out"'
  BK=$P/boxed/kernel/procs/boxkid
  t boxed-child-ready 0 '' '' ready "$BK"
  t boxed-child-answers 0 'fixture answer' '' ask "$BK" 'what do you know?'
  t boxed-child-same-box 0 '' '' eval 'ask "$BK" "do box_run $D/peek.sh" >"$W/peek1.out" && has "cat-rc=1" "$W/peek1.out" && ! grep -q outside-secret "$W/peek1.out"'

  # From outside, nothing is forked in a shut-in instance: the agent there controls the folders the child is written in.
  shut='^aos-fork: K is in a shut-in instance: the agent inside must run aos-fork itself$'
  BP=$P/boxed/kernel/procs
  boxed_fork() { timeout 45 "$FORK" "$P/boxed" "$@"; }      # boxed_fork ID NEW FLAGS...: asked from outside
  t outside-dot-preview-refused 0 '' '' refuses "$shut" boxed_fork . x
  t outside-id-preview-refused 0 '' '' refuses "$shut" boxed_fork boxkid x
  setup plant-folder mkdir "$BP/x.forking"
  echo 'outside-file' >"$W/outside/victim" || bad_setup victim
  setup plant-link ln -s "$W/outside/victim" "$BP/x.forking/.meta.json.tmp"
  t outside-dot-apply-refused 0 '' '' refuses "$shut" boxed_fork . x --apply
  t outside-id-apply-refused 0 '' '' refuses "$shut" boxed_fork boxkid x --apply
  t outside-planted-target-unchanged 0 'outside-file' '' cat "$W/outside/victim"
  t outside-created-nothing 0 '.meta.json.tmp' '' eval 'test ! -e "$BP/x" && ls -A "$BP/x.forking"'
fi
finish
