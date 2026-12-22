#!/usr/bin/env bash
# stub-view.sh: harness stub-view: a folder's stub ("Links into the install" in aos-spec/proc/portable) tells its install program the folder,
# with or without meta.json, also through a view of links (as aos-mount shows it).
# No kernel. F/eca: the eca stub and meta.json (aos_mt.place_stub); V/eca/.exec a link to F/eca/.exec, no meta.json (the aos-mount view);
# G: a copy of F without meta.json. `eca help x` is read-only and prints the agent root eca-attach found (exit 2).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init stub-view "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
mkdir -p "$W/F/eca" "$W/F/agent/mail" "$W/V/eca" "$W/V/agent/mail"
python3 - "$H" "$W" <<'P' || echo "stub-view: place_stub failed"
import sys
sys.path.insert(0, sys.argv[1] + '/lib/base')
import aos_mt
h, w = sys.argv[1:]
aos_mt.place_stub(w + '/F/eca', h + '/lib/agent/eca/eca-attach')
aos_mt.place_stub(w + '/F/agent/mail', h + '/lib/agent/mail/mail-exec')
P
ln -s "$W/F/eca/.exec" "$W/V/eca/.exec"
ln -s "$W/F/agent/mail/.exec" "$W/V/agent/mail/.exec"
cp -r "$W/F" "$W/G"; rm "$W/G/eca/meta.json" "$W/G/agent/mail/meta.json"
said() { echo "eca help x: this program does only open -a here (nothing done); the other eca words are requests: aos req $1 eca help x"; }
t eca-root 2 "$(said "$W/F")" "" aos exec "$W/F" eca help x
t eca-view 2 "$(said "$W/V")" "" aos exec "$W/V" eca help x
t eca-view-cwd 2 "$(said "$W/V")" "" sh -c 'cd "$1" && aos exec . eca help x' x "$W/V"
t eca-call-cwd 2 "$(said "$W/V")" "" sh -c 'cd "$1" && aos call eca help x' x "$W/V"
t eca-stub-alone 2 "$(said "$W/G")" "" "$W/G/eca/.exec" help x
t eca-stub-view 2 "$(said "$W/V")" "" "$W/V/eca/.exec" help x
obj() {   # obj OP AOS_OBJ PROG: what obj_of_self gives PROG (a program of the install) run with AOS_OP=OP for AOS_OBJ
  AOS_OP=$1 AOS_OBJ=$2 python3 -c 'import sys; sys.path.insert(0, sys.argv[1] + "/lib/base"); import aos_mt; print(aos_mt.obj_of_self(sys.argv[2]))' \
    "$H" "$H/lib/agent/$3"
}
t mail-view 0 "$W/V/agent/mail" "" obj exec "$W/V/agent/mail" mail/mail-exec
t mail-stub-alone 0 "$W/G/agent/mail" "" obj exec "$W/G/agent/mail" mail/mail-exec
t other-prog 0 "None" "" obj exec "$W/V/agent/mail" eca/eca-attach
t not-exec 0 "None" "" obj read "$W/V/eca" eca/eca-attach
t help-missing-root 2 "" \
  'aos: agent: no such file or folder; a word such as agent, kernel or mail goes after the root of what takes it: aos help <root> agent mail' \
  sh -c 'cd "$1" && aos help agent mail' x "$W"
finish
