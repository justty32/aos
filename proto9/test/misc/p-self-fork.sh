#!/usr/bin/env bash
# Checks aos-fork --finished: an fsm agent forks itself from its own tool while its round is open, on a scratch kernel with a local model.
# p-self-fork-own.sh sources the part above the "cases" line for its fixtures.
. "$(dirname "$(realpath "${BASH_SOURCE[0]}")")/../decl/lib.sh"
init "${SELF_FORK_NAME:-self-fork}" "$1" "$2"
set -o pipefail
rm -rf "$W"; mkdir -p "$W/work" || exit 1
W=$(realpath "$W") || exit 1
R=$W/r
P=$R/kernel/procs
A=$P/parent
D=$W/work      # the one folder a shut-in agent may write: scripts, markers, the model, what it was asked
FORK=$H/bin/aos-fork
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT

bad_setup() {
  fail=$((fail+1)); echo "FAIL $1"
  sed 's/^/  | /' "$W/setup"
  finish
  exit 1
}
setup() {
  local name=$1; shift
  "$@" >"$W/setup" 2>&1 || bad_setup "$name"
}
k() { timeout 30 aos req "$R" kernel "$@"; }
a() { timeout 45 aos req "$A" agent "$@"; }
fork() { timeout 45 "$FORK" "$R" "$@"; }
ready() {
  local until=$((SECONDS + 15)) state
  while (( SECONDS < until )); do
    if state=$(timeout 2 aos req "$1" agent status) && [[ ${state%%$'\n'*} = idle ]]; then return 0; fi
    sleep 0.1
  done
  printf 'agent did not become idle: %s\n%s\n' "$1" "$state"
  return 1
}
until_true() {      # until_true CMD...: up to 20 s
  local i
  for ((i = 0; i < 200; i++)); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done
  echo "never true: $*"; return 1
}
proc_snapshot() { k ls -j && find "$P" -mindepth 1 -maxdepth 1 -printf '%f\n' | LC_ALL=C sort; }
same_procs() {
  local now
  now=$(proc_snapshot) || return 1
  [[ $now = "$before" ]] || { printf 'procs changed:\n%s\n--- now:\n%s\n' "$before" "$now"; return 1; }
}
refuses() {
  local pattern=$1 out rc; shift
  out=$("$@" 2>&1); rc=$?
  if [[ $rc != 1 ]] || ! grep -Eq -- "$pattern" <<<"$out"; then
    printf 'expected exit 1 and /%s/; got exit %s:\n%s\n' "$pattern" "$rc" "$out"
    return 1
  fi
}
has() { grep -Eq -- "$1" "$2" || { printf 'no /%s/ in:\n' "$1"; cat "$2"; return 1; }; }
history_of() {      # history_of AGENT [TEXT]: its saved history, without the entries whose text is TEXT
  python3 -I -c 'import json, sys
h = json.load(open(sys.argv[1] + "/agent/save.json", encoding="utf-8"))["history"]
print(json.dumps([e for e in h if e.get("text") not in sys.argv[2:]], sort_keys=True))' "$@"
}

cat >"$D/model" <<'PY' || bad_setup write-model
#!/usr/bin/env python3
# A fixture model: "do TOOL PATH" calls that tool to run bash PATH; "park..." exits 3; anything else is kept (argv[1]/<agent>.json) and answered.
import json
import os
import sys

req = json.load(sys.stdin)
last = req['history'][-1]
text = req['round'][0]['text']
if last['role'] == 'tool':
    print(json.dumps({'text': 'tool said: ' + last['text']}))
elif text.startswith('do '):
    _, tool, path = text.split(' ', 2)
    print(json.dumps({'text': '', 'calls': [{'id': f'c{len(req["history"])}', 'name': tool, 'args': {'command': 'bash ' + path}}]}))
elif text.startswith('park'):
    sys.exit(3)
else:
    with open(os.path.join(sys.argv[1], os.path.basename(req['agent']) + '.json'), 'w', encoding='utf-8') as fh:
        json.dump(req, fh)
    print(json.dumps({'text': 'fixture answer'}))
PY
setup chmod-model chmod +x "$D/model"

script() {      # script NAME K ID NEW FLAGS...: $D/NAME.sh, what the agent's tool runs; K and ID are words for that shell
  local name=$1 kern=$2 id=$3 new=$4; shift 4
  { echo 'K=${AOS_AGENT_SELF%/kernel/procs/*}'
    echo "\"\$AOS_HOME/bin/aos-fork\" \"$kern\" \"$id\" $new $* 2>&1; echo \"fork-rc=\$?\""; } >"$D/$name.sh"
}
start_agent() {      # start_agent NAME EXEC-WORDS...: an fsm agent ($SRC, else fsm-text) with the fixture model and the shell tool
  local name=$1; shift
  setup "exec-$name" k exec --name "$name" "$@" "$H/src/${SRC:-fsm-text}"
  setup "ready-$name" ready "$P/$name"
  setup "llm-$name" timeout 25 aos req "$P/$name" agent llm set "$D/model" "$D"
  setup "tool-$name" timeout 25 aos req "$P/$name" agent tools add "$H/tool/base/shell"
}
ask() { local x=$1; shift; timeout 60 aos req "$x" agent ask -t 50 "$@"; }
setup boot aos-boot "$R"

# ----- cases -----
[[ ${BASH_SOURCE[0]} = "$0" ]] || return 0

python3 -I - "$D" >"$W/setup" 2>&1 <<'PY' || bad_setup write-images
import struct, sys, zlib


def png(gray):
    chunk = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 0, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes((0, gray)))) + chunk(b'IEND', b''))


for name, gray in (('finished.png', 10), ('open.png', 200)):
    open(sys.argv[1] + '/' + name, 'wb').write(png(gray))
PY
SRC=fsm-image start_agent parent --cwd "$D"
setup first ask "$A" 'first question'
setup second ask "$A" --image "$D/finished.png" 'second question, with a picture'
setup idle ready "$A"
done_two=$(history_of "$A") || bad_setup snapshot

# (a) (d): the third round forks, with a picture of its own and a queued message waiting
script a '$K' '${AOS_AGENT_SELF##*/}' selfkid --finished --apply --start
sed -i "1i touch $D/in-call; for i in \$(seq 200); do [ -e $D/go ] \&\& break; sleep 0.1; done" "$D/a.sh"
ask "$A" --image "$D/open.png" "do shell $D/a.sh" >"$W/a.out" 2>&1 &
asked=$!
setup in-call until_true test -e "$D/in-call"
queued=$(a say --queue 'queued question' 2>"$W/setup") || bad_setup say-queued
left_preview() { fork parent selfkid --finished >"$W/preview" && has '^left out: history entries of open rounds: 2, queued messages: 1$' "$W/preview"; }
t preview-counts-left-out 0 '' '' left_preview
before=$(proc_snapshot 2>"$W/setup") || bad_setup list-in-round
t open-round-refused-without-flag 0 '' '' refuses 'parent has open rounds or queued messages: wait, or give --finished to leave them out' \
  fork parent nokid --apply
t open-round-refusal-creates-nothing 0 '' '' same_procs
touch "$D/go"
wait "$asked"
t parent-round-finished 0 '' '' has '^tool said: selfkid' "$W/a.out"
t self-fork-ok 0 '' '' has 'fork-rc=0' "$W/a.out"
listen_queued() { a listen "$queued"; }
t parent-answers-queued 0 'fixture answer' '' listen_queued
t child-ready 0 '' '' ready "$P/selfkid"
child_is() {      # child_is CHILD WANTED-HISTORY: the history equal but for the pictures' folder; no open rounds, no messages
  python3 -I - "$P/$1" "$2" <<'PY'
import json
from pathlib import Path
import sys

child = Path(sys.argv[1])
save = json.loads((child / 'agent/save.json').read_text(encoding='utf-8'))
want = json.loads(sys.argv[2])
for entry in want + save['history']:
    for image in entry.get('media', []):
        image['path'] = Path(image['path']).name
assert save['history'] == want, f'history:\n{save["history"]}\nwanted:\n{want}'
assert not save.get('groups') and not save.get('inbox'), 'the child has open rounds or messages'
PY
}
t child-running 0 '' '' eval 'k ls -j | grep -q "\"id\": *\"selfkid\".*\"status\": *\"running\""'
t child-history-is-the-finished-rounds 0 '' '' child_is selfkid "$done_two"
only_finished_picture() {
  local files=("$P"/selfkid/agent/media/*)
  [[ ${#files[@]} = 1 ]] && cmp "${files[0]}" "$D/finished.png" || { ls -lR "$P/selfkid/agent/media"; return 1; }
}
t open-picture-not-copied 0 '' '' only_finished_picture
t child-answers 0 'fixture answer' '' ask "$P/selfkid" 'what do you know?'
model_got() {      # model_got AGENT WANTED-HISTORY: what the model was given is that history, then the question
  python3 -I -c 'import json, sys
h = json.load(open(sys.argv[1], encoding="utf-8"))["history"]
want = json.loads(sys.argv[2])
assert [e.get("text") for e in h] == [e.get("text") for e in want] + ["what do you know?"], h' "$D/$1.json" "$2"
}
t model-got-finished-history 0 '' '' model_got selfkid "$done_two"

# (b): the agent's own call without the flag
script b '$K' '${AOS_AGENT_SELF##*/}' nokid --apply --start
tool_refused() {
  ask "$A" "do shell $D/b.sh" >"$W/b.out" && has 'fork-rc=1' "$W/b.out" &&
    has 'parent has open rounds or queued messages: wait, or give --finished to leave them out' "$W/b.out"
}
t tool-without-flag 0 '' '' tool_refused
t tool-without-flag-creates-nothing 0 '' '' test ! -e "$P/nokid" -a ! -e "$P/nokid.forking"

# (c): a parked round in the middle, a finished one after it
setup park a say 'park this one'
parked() { grep -q '"where": *"parked"' "$A/agent/save.json"; }
setup is-parked until_true parked
setup after-park ask "$A" 'after the parked one'
setup idle-c ready "$A"
kept=$(history_of "$A" 'park this one') || bad_setup snapshot-c
t parked-entry-is-in-parent 0 '' '' grep -q 'park this one' "$A/agent/save.json"
script c '$K' '${AOS_AGENT_SELF##*/}' parkkid --finished --apply
t parked-fork 0 '' '' eval 'ask "$A" "do shell $D/c.sh" >"$W/c.out" && has "fork-rc=0" "$W/c.out"'
t parked-left-out-later-round-kept 0 '' '' child_is parkkid "$kept"

# (e): groups that do not say which entries are open
setup bad-exec k exec --stopped --like parent --name bad
setup bad-dir mkdir "$P/bad/agent"
before=$(proc_snapshot 2>"$W/setup") || bad_setup list-before-bad
n=0
for groups in '5' '["x"]' '[{"ids": ["m1"]}]' '[{"added": [99]}]' '[{"added": ["0"]}]' '[{"added": 0}]' '[{"added": [true]}]'; do
  n=$((n+1))
  printf '{"history": [{"role": "user", "text": "a"}, {"role": "user", "text": "b"}], "groups": %s}' "$groups" >"$P/bad/agent/save.json"
  t "malformed-groups-$n" 0 '' '' refuses 'groups does not say which history entries are open' fork bad badkid --finished --apply
done
t malformed-groups-create-nothing 0 '' '' same_procs
finish
