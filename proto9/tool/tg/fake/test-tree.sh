#!/bin/bash
# test-tree.sh: tg as a proc on a real aos tree in scratch (git archive of HEAD, this line's files over it, installed, booted; nodes are src/human, no model) against the fake API.
# usage: proto9/tool/tg/fake/test-tree.sh DIR [REPO]   DIR: new or empty, short (unix sockets: at most 107 bytes); the tree is shut
#        down at the end. REPO: the git checkout to archive (default: the one this tg is in). HOME is DIR/h for the whole tree,
#        so the proc reads DIR/h/.config/aos/tg.env. Checks: test-tree-proc, -line, -more, then -proc's restart part.
set -u
[ -n "$BASH_VERSION" ] || { echo "not bash, refuse" >&2; exit 2; }
for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
env | grep -q '^AOS_' && { echo "AOS_* still set, refuse" >&2; exit 2; }
[ $# -ge 1 ] && [ $# -le 2 ] || { echo "usage: test-tree.sh DIR [REPO]" >&2; exit 2; }
mkdir -p "$1" && [ -z "$(ls -A "$1")" ] || { echo "test-tree.sh: $1 is not a new or empty folder" >&2; exit 2; }
D=$(cd "$1" && pwd); TGD=$(cd "$(dirname "$(realpath "$0")")/.." && pwd); REPO=$(cd "${2:-$TGD/../../..}" && pwd)
export PYTHONDONTWRITEBYTECODE=1
. "$TGD/fake/common.sh"

echo "== install and boot"
mkdir -p "$D/src" && git -C "$REPO" archive HEAD proto9 | tar -x -C "$D/src" || exit 1
mkdir -p "$D/src/proto9/tool/tg" && cp -a "$TGD/." "$D/src/proto9/tool/tg/" && rm -rf "$D/src/proto9/tool/tg/__pycache__"
for f in proto9/tool/base/shell proto9/tool/base/line_connect proto9/tool/lib/aostool/shelltool.py proto9/src/tg \
         proto9/lib/agent/butler/mailcopy.py proto9/install/install-copy proto9/install/decl-src; do      # this line's other files
  [ -e "$REPO/$f" ] && { rm -rf "$D/src/$f"; cp -a "$REPO/$f" "$D/src/$f"; }
done
"$D/src/proto9/install/install" --commit "$(git -C "$REPO" rev-parse HEAD)" "$D/home" > "$D/install.out" 2>&1
echo "install exit $? (3: a set under proto9/tool/ not declared, from another line's work)"
export AOS_HOME=$D/home PATH=$D/home/bin:$PATH HOME=$D/h
mkdir -p "$HOME/.config/aos"
TG=$D/home/bin/aos-tg; [ -x "$TG" ] && [ -e "$AOS_HOME/src/tg/.exec" ] || { echo "no bin/aos-tg or src/tg"; exit 1; }
UP=$D/src/proto9/tool/tg/tg-up; OLDPID=
R=$D/r; aos-boot "$R" > /dev/null || exit 1
trap 'fake_stop; [ -n "$OLDPID" ] && kill "$OLDPID" 2>/dev/null; aos-shutdown "$R" > /dev/null 2>&1' EXIT
H=$AOS_HOME/src/human; U=$R/kernel/procs/user; B=$U/kernel/procs/butler; RA=$R/kernel/procs/repo-aos/kernel/procs
P=$U/kernel/procs/tg; ST=$P/tg
x() { aos req "$@" > /dev/null || { echo "failed: aos req $*"; exit 1; }; }
x "$R" kernel exec --name user --cwd "$D" "$H"; x "$U" ext add kernel; x "$U" kernel exec --name butler --cwd "$D" "$H"
x "$R" kernel exec --name repo-aos --cwd "$D" "$AOS_HOME/src/kernel"
x "$R/kernel/procs/repo-aos" kernel exec --name opus --cwd "$D" "$H"; x "$R/kernel/procs/repo-aos" kernel exec --name argon --cwd "$D" "$H"
x "$R" kernel exec --name lab --cwd "$D" "$AOS_HOME/src/kernel"; x "$R/kernel/procs/lab" kernel exec --name opus --cwd "$D" "$H"
"$AOS_HOME/lib/agent/butler/mail_copy" --mark-seen "$U" > /dev/null
HOOK=("$AOS_HOME/lib/agent/butler/mail_copy" "$B" butler-in)
x "$U" agent hook new_mail add --name mail_copy -- "${HOOK[@]}"
fake_start
M=$D/mnt; mkdir -p "$M"; E=$D/tg.env
printf 'AOS_TG_TOKEN=%s\nAOS_TG_CHAT=42\nAOS_TG_FROM=%s\nAOS_TG_TO=%s\nAOS_TG_MNT=%s\nAOS_TG_WAIT=4\nAOS_TG_HELD=notice\n' "$TOKEN" "$U" "$B" "$M" > "$E"
printf 'TG_API_BASE=http://127.0.0.1:%s\n' "$PORT" >> "$E"; chmod 600 "$E"; cp -p "$E" "$HOME/.config/aos/tg.env"
sed 's/^AOS_TG_HELD=.*/AOS_TG_HELD=quiet/' "$E" > "$D/quiet.env"; chmod 600 "$D/quiet.env"
. "$TGD/fake/test-tree-lib.sh"
for part in proc line more; do . "$TGD/fake/test-tree-$part.sh"; done
tree_restart
summary
