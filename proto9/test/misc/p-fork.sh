#!/usr/bin/env bash
# Checks fsm agent forks on a scratch kernel with a local model fixture.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init fork "$1" "$2"
set -o pipefail
REFUSED=1
mkdir -p "$W/work" || exit "$REFUSED"
W=$(realpath "$W") || exit "$REFUSED"
R=$W/r
P=$R/kernel/procs
A=$P/parent
FORK=$H/bin/aos-fork
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

bad_setup() {
  fail=$((fail+1)); echo "FAIL $1"
  sed 's/^/  | /' "$W/setup"
  finish
  exit "$REFUSED"
}

setup() {
  local name=$1; shift
  "$@" >"$W/setup" 2>&1 || bad_setup "$name"
}

k() { timeout 30 aos req "$R" kernel "$@"; }
a() { timeout 25 aos req "$A" agent "$@"; }
fork() { timeout 45 "$FORK" "$R" "$@"; }

ready() {
  local until=$((SECONDS + 10)) state
  while (( SECONDS < until )); do
    if state=$(timeout 1 aos req "$1" agent status) && [[ ${state%%$'\n'*} = idle ]]; then
      return 0
    fi
    sleep 0.1
  done
  printf 'agent did not become idle: %s\n%s\n' "$1" "$state"
  return "$REFUSED"
}

proc_snapshot() {
  k ls -j && find "$P" -mindepth 1 -maxdepth 1 -printf '%f\n' | LC_ALL=C sort
}

same_procs() {
  local now
  now=$(proc_snapshot) || return "$REFUSED"
  if [[ $now != "$before" ]]; then
    printf 'proc list or folders changed:\nbefore:\n%s\nafter:\n%s\n' "$before" "$now"
    return "$REFUSED"
  fi
}

proc_row() {
  k ls -j | python3 -I -c '
import json
import sys

proc_id, expected = sys.argv[1:]
rows = {row["id"]: row for row in map(json.loads, sys.stdin)}
row = rows.get(proc_id, {})
if row.get("status") != expected or row.get("staging", False) is not proc_id.endswith(".forking"):
    sys.exit(f"expected {proc_id} {expected} with the matching staging flag, got {row!r}")
if not proc_id.endswith(".forking") and proc_id + ".forking" in rows:
    sys.exit(f"{proc_id}.forking is still listed after publish")
' "$@"
}

parent_sha() (
  cd "$A/agent" && sha256sum save.json timer/list.json &&
    find media -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum
)

cat >"$W/model" <<'PY' || bad_setup write-model
#!/usr/bin/env python3
# Answers the fixture's rounds and saves the child probe's input for inspection.
import json
from pathlib import Path
import sys

PROBE = 'what did the parent learn?'


def main(argv):
    """Read the agent request, capture the probe, and print a fixture reply."""
    req = json.load(sys.stdin)
    if not req.get('round'):
        text = 'Remember the first turn.'
    else:
        if req['round'][0]['text'] == PROBE:
            path = Path(argv[0])
            tmp = path.with_suffix('.tmp')
            tmp.write_text(json.dumps(req), encoding='utf-8')
            tmp.replace(path)
        text = 'fixture answer'
    print(json.dumps({'text': text, 'usage': {'in': 7, 'out': 3}}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
PY
setup chmod-model chmod +x "$W/model"
python3 -I - "$W/pixel.png" >"$W/setup" 2>&1 <<'PY' || bad_setup write-image
import base64
from pathlib import Path
import sys

Path(sys.argv[1]).write_bytes(base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jJxoAAAAASUVORK5CYII='))
PY
setup boot aos-boot "$R"
setup exec-parent k exec --name parent --cwd "$W/work" "$H/src/fsm-image"
setup parent-idle ready "$A"
setup llm-set a llm set "$W/model" "$W/request.json"
setup system-set a system set <<<'Fork fixture system.'
setup first-ask a ask -t 15 'remember this'
setup compact a compact -k 0
setup image-ask a ask -t 15 --image "$W/pixel.png" 'remember this image'
setup last-ask a ask -t 15 'one more turn'
setup periodic a timer add --every 1h -- /bin/true
setup one-shot a timer add --after 1h -- /bin/true
setup parent-idle ready "$A"
setup stop-parent k kill parent

# Give the exported periodic timer a missed tick and a previous failure to clear.
python3 -I - "$A/agent/timer/list.json" >"$W/setup" 2>&1 <<'PY' || bad_setup timer-fixture
import json
from pathlib import Path
import sys
import time

path = Path(sys.argv[1])
with path.open(encoding='utf-8') as stream:
    doc = json.load(stream)
periodic, = [timer for timer in doc['timers'] if timer['period']]
past = time.time() - 60
periodic.update(anchor=past, next=past, last=1, cannot_call=True)
tmp = path.with_suffix('.tmp')
tmp.write_text(json.dumps(doc), encoding='utf-8')
tmp.replace(path)
PY
before=$(proc_snapshot 2>"$W/setup") || bad_setup list-before-preview
sha=$(parent_sha 2>"$W/setup") || bad_setup hash-parent

preview() {
  local out rc
  out=$(fork parent child 2>&1); rc=$?
  if [[ $rc != 0 || -z $out ]]; then
    printf 'expected a preview and exit 0; got exit %s: %s\n' "$rc" "$out"
    return "$REFUSED"
  fi
  same_procs
}
t preview-does-not-create 0 '' '' preview

t apply 0 child '' fork parent child --apply
t child-published-stopped 0 '' '' proc_row child stopped
t staging-folder-removed 0 '' '' test ! -e "$P/child.forking"

copied_files() {
  python3 -I - "$A/agent" "$P/child/agent" <<'PY'
import copy
from datetime import datetime, timedelta
import json
from pathlib import Path
import sys
import time


def read(path):
    with path.open(encoding='utf-8') as stream:
        return json.load(stream)


parent, child = map(Path, sys.argv[1:])
old, new = (read(root / 'save.json') for root in (parent, child))
assert len(old['history']) >= 3, 'the parent fixture has too little history'
assert any(row['text'].startswith('(summary of ') for row in old['history']), 'no compacted summary in the fixture'
expected = copy.deepcopy(old['history'])
files = 0
for row in expected:
    for image in row.get('media', []):
        source = Path(image['path'])
        relative = source.relative_to(parent / 'media')
        target = child / 'media' / relative
        assert target.read_bytes() == source.read_bytes(), f'image bytes differ: {relative}'
        image['path'] = str(target)
        files += 1
assert files == 1, f'expected one image in the fixture, got {files}'
assert new['history'] == expected, 'history changed besides the copied image path'
assert new['forked']['from'] == 'parent', 'wrong parent in forked'
assert datetime.fromisoformat(new['forked']['at']).utcoffset() == timedelta(0), 'fork time is not UTC'
assert old['usage']['calls'] > 0, 'fixture has no usage to reset'
assert new['usage'] == dict(last=None, calls=0, known=0, **{'in': 0, 'out': 0}), 'usage was not reset'
assert all(not new.get(key) for key in ('inbox', 'groups', 'known', 'answers', 'heard')), 'child kept pending messages or reply state'
assert new['system'] == old['system'], 'saved system text was changed'

old_list, new_list = (read(root / 'timer/list.json') for root in (parent, child))
assert old_list['n'] == new_list['n'] == 2, 'the timer number must not be reused'
assert [row['name'] for row in new_list['timers']] == ['t1'], 'only the periodic timer should remain'
assert [row['name'] for row in old_list['timers']] == ['t1', 't2'], 'wrong parent timers'
old_timer, new_timer = old_list['timers'][0], new_list['timers'][0]
for key in ('anchor', 'period', 'target', 'argv', 'stdin', 'missed', 'timeout'):
    assert new_timer[key] == old_timer[key], f'timer definition changed: {key}'
assert new_timer['last'] is None and new_timer['cannot_call'] is False, 'timer kept its last failure or last run'
assert new_timer['next'] > time.time(), 'timer is overdue'
assert new_timer['next'] == old_timer['anchor'] + old_timer['period'], 'timer did not advance to the next grid time'
PY
}
t copied-history-media-timers-and-reset 0 '' '' copied_files
t parent-save-media-and-timers-unchanged 0 "$sha" '' parent_sha

t apply-start 0 started '' fork parent started --apply --start
t started-running 0 '' '' proc_row started running
t started-ready 0 '' '' ready "$P/started"
t started-answer 0 'fixture answer' '' timeout 25 aos req "$P/started" agent ask -t 15 'what did the parent learn?'

probe_request() {
  python3 -I - "$W/request.json" "$P/child" "$P/started" <<'PY'
import json
from pathlib import Path
import sys


def read(path):
    with path.open(encoding='utf-8') as stream:
        return json.load(stream)


capture, stopped, started = map(Path, sys.argv[1:])
request = read(capture)
assert request['agent'] == str(started), 'probe was not sent by the started child'
assert request['round'][0]['text'] == 'what did the parent learn?', 'wrong round in the captured request'
expected = read(stopped / 'agent/save.json')['history']
for row in expected:
    for image in row.get('media', []):
        image['path'] = str(started / Path(image['path']).relative_to(stopped))
assert request['history'][:-1] == expected, 'the model did not get the copied history'
assert request['history'][-1]['text'] == request['round'][0]['text'], 'the new question was not last'
save = read(started / 'agent/save.json')
notice = f'You are started, forked from parent at {save["forked"]["at"]}; its mail and open messages are not yours.'
assert request['system'].splitlines() == ['Fork fixture system.', notice], 'wrong system text or fork notice'
PY
}
t model-sees-copied-history-and-notice 0 '' '' probe_request
t shown-system-stays-plain 0 'Fork fixture system.' '' timeout 5 aos req "$P/started" agent system

# a parent started at every boot (--boot-behavior always): a child nobody asked to start is not; one asked to start is as its parent
boot_of() { k ls -j | python3 -I -c 'import json, sys
print(next(d.get("boot_behavior", "wake") for d in map(json.loads, sys.stdin) if d["id"] == sys.argv[1]))' "$1"; }
setup parent-always k set parent --boot-behavior always
t always-apply 0 quiet '' fork parent quiet --apply
t always-child-not-at-boot 0 wake '' boot_of quiet
t always-parent-stays 0 always '' boot_of parent
t always-apply-start 0 loud '' fork parent loud --apply --start
t always-started-child-too 0 always '' boot_of loud
setup parent-wake-again k set parent --boot-behavior wake

setup stopped-busy k exec --stopped --like parent --name busy
mkdir -p "$P/busy/agent" >"$W/setup" 2>&1 || bad_setup busy-folder
python3 -I - "$A/agent/save.json" "$P/busy/agent/save.json" >"$W/setup" 2>&1 <<'PY' || bad_setup busy-fixture
import json
import sys

with open(sys.argv[1], encoding='utf-8') as stream:
    save = json.load(stream)
save.update(history=[], groups=[], inbox=[{'id': 'm99', 'text': 'still waiting', 'queue': True}])
with open(sys.argv[2], 'w', encoding='utf-8') as stream:
    json.dump(save, stream)
PY

refuses() {
  local pattern=$1 out rc; shift
  out=$("$@" 2>&1); rc=$?
  if [[ $rc != "$REFUSED" ]] || ! grep -Eq -- "$pattern" <<<"$out"; then
    printf 'expected exit %s and /%s/; got exit %s:\n%s\n' "$REFUSED" "$pattern" "$rc" "$out"
    return "$REFUSED"
  fi
}
before=$(proc_snapshot 2>"$W/setup") || bad_setup list-before-busy
expected_busy='busy has open rounds or queued messages: wait, or give --finished to leave them out'
t busy-refused 0 '' '' refuses "$expected_busy" fork busy rejected --apply
t busy-created-nothing 0 '' '' same_procs

setup staging-fixture k exec --stopped --like parent --staging --name blocked.forking
before=$(proc_snapshot 2>"$W/setup") || bad_setup list-before-collision
t staging-name-taken 0 '' '' refuses 'blocked\.forking' fork parent blocked --apply
t staging-start-refused 0 '' '' refuses 'staging' k start blocked.forking
t staging-still-stopped 0 '' '' proc_row blocked.forking stopped
t staging-collision-unchanged 0 '' '' same_procs
t staging-collision-wrote-no-save 0 '' '' test ! -e "$P/blocked.forking/agent/save.json"

printf '%s' 'Recap: start from this, not the old image.' >"$W/recap"
t apply-recap 0 recapped '' fork parent recapped --apply --recap "$W/recap"
recap_history() {
  python3 -I - "$P/recapped/agent" "$W/recap" <<'PY'
import json
from pathlib import Path
import re
import sys

child, recap = map(Path, sys.argv[1:])
with (child / 'save.json').open(encoding='utf-8') as stream:
    entry, = json.load(stream)['history']
assert entry['role'] == 'user' and not entry.get('media'), 'expected a text-only user summary'
header, sep, text = entry['text'].partition('\n')
assert re.fullmatch(r'\(summary of \d+ earlier entries, compacted [^\n]+\)', header), 'expected the compact summary header'
assert sep and text == recap.read_text(encoding='utf-8'), 'summary did not contain the recap text'
assert not any(path.is_file() for path in (child / 'media').rglob('*')), 'recap carried old images'
PY
}
t recap-is-one-summary-no-media 0 '' '' recap_history
t parent-still-unchanged 0 "$sha" '' parent_sha

setup eca-stub-folder mkdir -p "$W/stub"
cat >"$W/stub/claude" <<'PY' || bad_setup write-eca-stub
#!/usr/bin/env python3
# Record each stream-json prompt and acknowledge its UUID so the turn can close stdin.
import json
import os
import sys

with open(os.environ['FORK_CLAUDE_LOG'], 'a', encoding='utf-8') as log:
    for line in sys.stdin:
        msg = json.loads(line)
        print(json.dumps({'argv': sys.argv[1:], 'prompt': msg['message']['content']}), file=log, flush=True)
        print(json.dumps({'type': 'result', 'subtype': 'success', 'result': 'stub ok',
                          'user_message_uuids': [msg['uuid']]}), flush=True)
PY
setup chmod-eca-stub chmod +x "$W/stub/claude"
setup exec-eca-parent k exec --name eca-parent --cwd "$W/work" \
  --env "PATH=$W/stub:$PATH" --env "FORK_CLAUDE_LOG=$W/claude.jsonl" "$H/src/eca-claude"
eca_ask() { timeout 25 aos req "$P/$1" agent ask -t 15 "$2"; }
setup eca-parent-ready ready "$P/eca-parent"
t eca-parent-answer 0 'stub ok' '' eca_ask eca-parent 'This turn stays with the parent.'
setup eca-parent-idle ready "$P/eca-parent"
setup stop-eca-parent k kill eca-parent
setup eca-parent-session test -s "$P/eca-parent/eca/session.json"

before=$(proc_snapshot 2>"$W/setup") || bad_setup list-before-eca-refusal
t eca-recap-required 0 '' '' refuses '--recap' fork eca-parent eca-child --apply
t eca-refusal-created-nothing 0 '' '' same_procs
printf '%s\n%s' 'Forkrecaponly: the child starts here.' 'This is the second recap line.' >"$W/eca-recap"
t eca-apply-recap 0 eca-child '' fork eca-parent eca-child --apply --recap "$W/eca-recap"
t eca-child-stopped 0 '' '' proc_row eca-child stopped
t eca-child-recap-bytes 0 '' '' cmp "$W/eca-recap" "$P/eca-child/eca/fork-recap.txt"
t eca-child-no-parent-session 0 '' '' test ! -e "$P/eca-child/eca/session.json"
t eca-child-empty-history 0 '' '' python3 -I -c '
import json
import sys

with open(sys.argv[1], encoding="utf-8") as stream:
    assert json.load(stream)["history"] == [], "eca fork kept the parent history"
' "$P/eca-child/agent/save.json"

setup start-eca-child k start eca-child
setup eca-child-ready ready "$P/eca-child"
first_question='What should the child do first?'
second_question='What should the child do next?'
t eca-child-first-answer 0 'stub ok' '' eca_ask eca-child "$first_question"
t eca-child-recap-removed 0 '' '' test ! -e "$P/eca-child/eca/fork-recap.txt"

eca_prompt() {
  python3 -I - "$W" "$P" "$@" <<'PY'
import json
from pathlib import Path
import sys

work, procs = map(Path, sys.argv[1:3])
turn, question = sys.argv[3:]
rows = [json.loads(line) for line in (work / 'claude.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(rows) == int(turn) + 1, 'expected one parent prompt and one per child turn'
argv, prompt = rows[-1]['argv'], rows[-1]['prompt']
session = 'eca/session.json'
old, new = (json.loads((procs / proc / session).read_text(encoding='utf-8')) for proc in ('eca-parent', 'eca-child'))
assert new['cli'] == 'claude' and new['session'] and new['session'] != old['session'], 'expected a fresh child session'
if turn == '1':
    recap = (work / 'eca-recap').read_text(encoding='utf-8')
    assert prompt == recap + '\n\n' + question, f'wrong first prompt: {prompt!r}'
    assert '--resume' not in argv and argv[argv.index('--session-id') + 1] == new['session'], 'first turn did not open the saved child session'
else:
    assert prompt == question, f'wrong second prompt: {prompt!r}'
    assert argv[argv.index('--resume') + 1] == new['session'], 'second turn did not resume the child session'
PY
}
t eca-first-prompt-and-session 0 '' '' eca_prompt 1 "$first_question"
t eca-child-second-answer 0 'stub ok' '' eca_ask eca-child "$second_question"
t eca-second-prompt-no-recap 0 '' '' eca_prompt 2 "$second_question"

# A screen opened before the first round would start a conversation without the recap; clear drops a recap not given yet.
setup fork-eca-open fork eca-parent eca-open --apply --recap "$W/eca-recap"
setup start-eca-open k start eca-open
setup eca-open-ready ready "$P/eca-open"
open_refused() {
  local out rc
  out=$(timeout 20 aos req "$P/eca-open" eca open 2>&1); rc=$?
  [[ $rc = 1 && $out = *'its recap has not been given'* ]] || { printf 'exit %s: %s\n' "$rc" "$out"; return 1; }
  test ! -e "$P/eca-open/eca/session.json" && cmp "$W/eca-recap" "$P/eca-open/eca/fork-recap.txt"
}
t eca-open-keeps-recap 0 '' '' open_refused
aos req "$P/eca-open" eca close >/dev/null 2>&1
setup clear-eca-open aos req "$P/eca-open" agent clear
t eca-clear-drops-recap 0 '' '' test ! -e "$P/eca-open/eca/fork-recap.txt"

# What was added to or taken off the parent's ext lists after its first start goes to the child.
setup exec-changed k exec --name changed --cwd "$W/work" "$H/src/fsm-text"
setup changed-ready ready "$P/changed"
setup changed-ext-add aos req "$P/changed" ext add kernel
setup changed-ext-rm aos req "$P/changed" agent ext rm goal
exts() { aos req "$1" ext ls && aos req "$1" agent ext ls; }
ext_preview() { fork changed changed-child | grep '^ext differing'; }
t ext-preview 0 'ext differing from original: +kernel, agent -goal' '' ext_preview
setup fork-changed fork changed changed-child --apply --start
setup changed-child-ready ready "$P/changed-child"
t ext-lists-kept 0 "$(exts "$P/changed" 2>&1)" '' exts "$P/changed-child"

# The goal is not copied, so the child's goal_done does not name it.
setup exec-aim k exec --name aim --cwd "$W/work" "$H/src/fsm-text"
setup aim-ready ready "$P/aim"
setup aim-goal aos req "$P/aim" agent goal set 'only the parent does this'
setup fork-aim fork aim aim-child --apply --start
setup aim-child-ready ready "$P/aim-child"
no_goal() { aos req "$1" agent goal && aos req "$1" agent tools ls | grep -c 'only the parent does this'; }
t goal-words-of-parent 0 1 '' eval 'no_goal "$P/aim" | tail -1'
t goal-words-not-copied 1 0 '' no_goal "$P/aim-child"

# Someone else's goal_done keeps the words given for it.
cat >"$W/own" <<'SH'
#!/bin/sh
[ "$1" = tooldef ] && echo '{"name":"goal_done","description":"mine","inputSchema":{"type":"object"}}'
SH
setup chmod-own chmod +x "$W/own"
setup exec-own k exec --name own --cwd "$W/work" "$H/src/fsm-text"
setup own-ready ready "$P/own"
setup own-tool aos req "$P/own" agent tools add --desc 'words of their own' "$W/own"
setup fork-own fork own own-child --apply --start
setup own-child-ready ready "$P/own-child"
own_desc() { aos req "$1" agent tools ls | sed -n 's/^goal_done\t//p'; }
t others-goal-done-words-kept 0 'words of their own' '' own_desc "$P/own-child"

# Hooks as the source gave them are not listed as differing; a source timer removed in the parent stays removed in the child.
setup timer-source cp -a "$H/src/fsm-text" "$W/src-timer"
setup timer-source-folder mkdir -p "$W/src-timer/agent/timer"
printf '%s\n' '{"nightly": {"run": "/bin/true", "every": "1d"}, "hourly": {"run": "/bin/true", "every": "1h"}}' \
  >"$W/src-timer/agent/timer/timers.json" || bad_setup write-timers
setup exec-night k exec --name night --cwd "$W/work" "$W/src-timer"
setup night-ready ready "$P/night"
hooks_preview() { fork night night-child | grep '^hooks differing'; }
t untouched-hooks-not-listed 0 'hooks differing from original: none' '' hooks_preview
setup night-hook-extra aos req "$P/night" agent hook done add --name extra /bin/true
notify_target=$(aos req "$P/night" agent hook new_mail ls 2>"$W/setup" | awk -F'\t' '$1 == "mail_notify" {print $3}')
[[ -n $notify_target ]] || bad_setup night-hook-target
setup night-hook-off aos req "$P/night" agent hook new_mail rm mail_notify
setup night-hook-again aos req "$P/night" agent hook new_mail add -t 5 --name mail_notify "$notify_target"
t changed-hooks-listed 0 'hooks differing from original: done/extra, new_mail/mail_notify' '' hooks_preview
timer_names() {
  aos req "$1" agent timer ls -j | python3 -I -c 'import json, sys
print(" ".join(json.loads(line)["name"] for line in sys.stdin))'
}
removed_kept() {
  python3 -I -c 'import json, sys
with open(sys.argv[1], encoding="utf-8") as stream:
    print(json.dumps(json.load(stream).get("removed")))' "$1/agent/timer/list.json"
}
setup night-timer-rm aos req "$P/night" agent timer rm nightly
setup fork-night fork night night-child --apply --start
setup night-child-ready ready "$P/night-child"
t removed-timer-not-in-child 0 hourly '' timer_names "$P/night-child"
t removed-names-kept 0 '["nightly"]' '' removed_kept "$P/night-child"
setup night-child-kill k kill night-child
setup night-child-start k start night-child
setup night-child-again ready "$P/night-child"
t removed-timer-stays-out 0 hourly '' timer_names "$P/night-child"
finish
