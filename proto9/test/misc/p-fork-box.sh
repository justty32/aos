#!/usr/bin/env bash
# Checks aos-fork from outside on a shut-in parent: a link it plants in its own files does not bring a file from outside into the child.
SELF_FORK_NAME=fork-box . "$(dirname "$(realpath "$0")")/p-self-fork.sh" "$1" "$2"

if ! command -v bwrap >/dev/null; then
  echo "NOTE fork-box skipped: no bwrap (no PASS counted)"
  finish
  exit
fi

SECRET=outside-secret-word
O=$W/outside      # not shown in the box
mkdir -p "$O" || exit 1
echo "{\"fs\":{\"rest\":\"hidden\",\"ro\":[\"sys\"],\"rw\":[\"$D\"]},\"net\":\"off\",\"ps\":\"own\",\"env\":[\"PATH\",\"LANG\",\"AOS_HOME\"]}" >"$W/ns.json"

python3 -I - "$D/pixel.png" >"$W/setup" 2>&1 <<'PY' || bad_setup write-image
import base64
import sys

with open(sys.argv[1], 'wb') as fh:
    fh.write(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jJxoAAAAASUVORK5CYII='))
PY

idle_parent() {      # idle_parent NAME EXEC-WORDS...: an agent with a picture in its history and a periodic timer, then stopped
  SRC=fsm-image start_agent "$@" --cwd "$D"
  setup "ask-$1" ask "$P/$1" --image "$D/pixel.png" 'remember this picture'
  setup "timer-$1" timeout 25 aos req "$P/$1" agent timer add --every 1h -- /bin/true
  setup "idle-$1" ready "$P/$1"
  setup "stop-$1" k kill "$1"      # a running agent would write its files again over the planted link
}
idle_parent boxed --ns "$W/ns.json"
idle_parent plain
B=$P/boxed
t boxed-is-shut-in 0 '' '' test -f "$B/ns/list.json"

# The outside copies are valid files of an agent, each carrying the secret.
python3 -I - "$B/agent" "$O" "$SECRET" >"$W/setup" 2>&1 <<'PY' || bad_setup outside-copies
import json
import shutil
import sys
from pathlib import Path

agent, out, secret = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
shutil.copytree(agent, out / 'agent', symlinks=True)
save = json.loads((agent / 'save.json').read_text(encoding='utf-8'))
save['history'].append({'role': 'user', 'text': secret})
(out / 'save.json').write_text(json.dumps(save), encoding='utf-8')
for entry in save['history']:      # with the folder swapped, pictures would be refused by themselves: leave them out of that copy
    entry.pop('media', None)
(out / 'agent' / 'save.json').write_text(json.dumps(save), encoding='utf-8')
timers = json.loads((agent / 'timer' / 'list.json').read_text(encoding='utf-8'))
timers['timers'][0]['name'] = secret
(out / 'list.json').write_text(json.dumps(timers), encoding='utf-8')
PY

plant() { mv "$B/$1" "$W/kept" && ln -s "$2" "$B/$1"; }      # plant NAME-IN-PARENT TARGET
restore() { rm "$B/$1" && mv "$W/kept" "$B/$1"; }
refused_clean() {      # refused_clean NEW FLAGS...: exit 1 as aos-fork, no child, the secret neither printed nor in the procs folder
  local out rc new=$1; shift
  out=$(fork boxed "$new" "$@" 2>&1); rc=$?
  if [[ $rc != 1 || $out != 'aos-fork: '*'not followed'* ]]; then printf 'expected a refusal; got exit %s:\n%s\n' "$rc" "$out"; return 1; fi
  if grep -q -- "$SECRET" <<<"$out"; then printf 'the secret was printed:\n%s\n' "$out"; return 1; fi
  if [[ -e $P/$new || -e $P/$new.forking ]]; then echo "a child was made: $new"; return 1; fi
  if grep -rq -- "$SECRET" "$P"; then echo 'the secret is under the procs folder'; grep -rl -- "$SECRET" "$P"; return 1; fi
}
attack() {      # attack CASE NAME-IN-PARENT TARGET
  setup "plant-$1" plant "$2" "$3"
  t "$1-preview-refused" 0 '' '' refused_clean "$1"
  t "$1-apply-refused" 0 '' '' refused_clean "$1" --apply
  setup "restore-$1" restore "$2"
}
attack save-link agent/save.json "$O/save.json"
attack agent-folder-link agent "$O/agent"
attack timer-link agent/timer/list.json "$O/list.json"
setup outside-meta cp "$B/meta.json" "$O/meta.json"
attack meta-link meta.json "$O/meta.json"

# A swap after prepare has looked: the media file or its folder, and (with the listing already made) Claude's memory.
cat >"$W/swap.py" <<'PY' || bad_setup write-swap
#!/usr/bin/env python3
# Calls agentfork.prepare, swaps a file or folder of the parent for a link out of its box, then write_child: WHAT HOME PARENT OUTSIDE WORK.
import os
import sys

what, home, parent, outside, work = sys.argv[1:]
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(home, 'lib', 'base'), os.path.dirname(os.path.realpath(os.path.join(home, 'bin', 'aos-fork')))]
import aos_path  # noqa: E402,F401
import agentfork  # noqa: E402

SECRET = b'outside-secret-word'
row = {'id': os.path.basename(parent), 'kind': 'exec', 'target': os.path.join(home, 'src', 'fsm-image'), 'cwd': work}
stage = os.path.join(work, 'stage-' + what)
os.makedirs(stage)
os.makedirs(os.path.join(outside, what), exist_ok=True)
kept = os.path.join(work, 'kept-' + what)


def swap(path, target):
    os.rename(path, kept)
    os.symlink(target, path)
    swapped.append(path)


swapped = []
child, media, timers, _, registers, _ = agentfork.prepare(parent, row, os.path.join(os.path.dirname(parent), 'never'))
rel, = media
recap = None
if what == 'media-file':
    target = os.path.join(outside, what, 'secret')
    with open(target, 'wb') as fh:
        fh.write(SECRET)
    swap(media[rel], target)
elif what == 'media-folder':
    with open(os.path.join(outside, what, rel), 'wb') as fh:
        fh.write(SECRET)
    swap(os.path.dirname(media[rel]), os.path.join(outside, what))
else:
    recap = 'recap'
    memory = os.path.join(parent, 'eca', 'claude', 'memory')
    os.makedirs(os.path.join(memory, 'sub'))
    for name in ('note.md', os.path.join('sub', 'deep.md')):
        with open(os.path.join(memory, name), 'w', encoding='utf-8') as fh:
            fh.write('own memory')
        os.chmod(os.path.join(memory, name), 0o640)
        os.utime(os.path.join(memory, name), (1000000000, 1000000000))
    target = os.path.join(outside, what, 'deep.md')
    if what == 'memory-folder-names':      # only folders outside: their names must not come over either
        os.makedirs(os.path.join(outside, what, SECRET.decode(), 'inner'))
    else:
        with open(target, 'wb') as fh:
            fh.write(SECRET)

    def late(name):      # name was just looked at and is not opened yet: the moment for a swap
        if name == 'note.md' and what == 'memory-file' and not swapped:
            swap(os.path.join(memory, name), target)
        elif name == 'sub' and what.startswith('memory-folder') and not swapped:
            swap(os.path.join(memory, name), os.path.join(outside, what))

    if hasattr(agentfork, '_skip_memory_files'):      # the code before this check: copytree asks it between listing and copying
        skip = agentfork._skip_memory_files

        def skip_late(path, names):
            out = skip(path, names)
            for name in names:
                late(name)
            return out

        agentfork._skip_memory_files = skip_late
    else:
        stat = os.stat

        def stat_late(path, *args, **words):
            got = stat(path, *args, **words)
            if words.get('dir_fd') is not None:
                late(path)
            return got

        os.stat = stat_late
why = ''
try:
    agentfork.write_child(stage, child, media, timers, parent, recap, registers)
except OSError as e:
    why = str(e)
finally:
    for path in swapped:
        os.unlink(path)
        os.rename(kept, path)

leaked = False
for folder, folders, names in os.walk(stage):
    leaked = leaked or SECRET.decode() in folders
    for name in names:
        with open(os.path.join(folder, name), 'rb') as fh:
            leaked = leaked or SECRET in fh.read()
if what == 'memory-kept':
    st = os.stat(os.path.join(stage, 'eca', 'claude', 'memory', 'sub', 'deep.md'))
    print('refused:', why) if why else print('mode %o mtime %d' % (st.st_mode & 0o777, st.st_mtime))
else:
    print('leaked' if leaked else 'refused' if 'not followed' in why or 'symbolic links' in why or 'Not a directory' in why else 'copied: ' + why)
if what.startswith('memory'):
    import shutil
    shutil.rmtree(os.path.join(parent, 'eca', 'claude'))
PY
swap() { timeout 40 python3 -I "$W/swap.py" "$1" "$H" "$B" "$O" "$D"; }
for what in media-file media-folder memory-file memory-folder memory-folder-names; do
  t "swapped-$what" 0 refused '' swap "$what"
done
t memory-keeps-mode-and-time 0 'mode 640 mtime 1000000000' '' swap memory-kept

# Untouched, a shut-in parent is still forked from outside; one not shut in still has its links followed.
t boxed-preview-ok 0 '' '' eval 'fork boxed good >"$W/preview" && has "^media files: 1$" "$W/preview"'
t boxed-apply-ok 0 good '' fork boxed good --apply
t boxed-child-media 0 '' '' eval 'cmp "$P"/good/agent/media/* "$D/pixel.png"'
setup plain-outside cp "$P/plain/agent/save.json" "$O/plain.json"
setup plain-secret sed -i "s/remember this picture/$SECRET/" "$O/plain.json"
setup plain-link ln -sfn "$O/plain.json" "$P/plain/agent/save.json"
t plain-link-followed 0 linked '' fork plain linked --apply
t plain-child-has-linked-save 0 '' '' grep -q -- "$SECRET" "$P/linked/agent/save.json"
finish
