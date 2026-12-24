#!/usr/bin/env bash
# srv.sh: harness aos-srv: wf/tools/aos-srv and a tree's fixed links (made, used, repointed by aos-mv, kept over a restart) on a scratch root (fake models).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init aos-srv "$1" "$2"
rm -rf "$W"; mkdir -p "$W/outside" "$W/stub"; W=$(realpath "$W")
REPO=$(realpath "$HERE/../../.."); TOOL=$REPO/wf/tools/aos-srv; MV=$REPO/wf/tools/aos-mv
# the folder of the links, read from the one place it is written
PLACE=$(python3 -I -B -c 'import importlib.util as u,sys; s=u.spec_from_file_location("s",sys.argv[1]); m=u.module_from_spec(s); s.loader.exec_module(m); print(m.DEFAULT)' \
  "$REPO/proto9/lib/base/aos_srv.py")
# the root lies deep, so that <link>/.sock does not fit the 107 bytes of an AF_UNIX address
PAD=deep; while [ $((${#W} + ${#PAD} + ${#PLACE})) -lt 105 ]; do PAD=${PAD}-deep; done
R=$W/$PAD/r; mkdir -p "$W/$PAD"
export PATH="$W/stub:$PATH" STUBDIR="$W"
# the outside places are our own: never the user's; "repo" is a git repo, whose documents do not count
export AOS_REFS_OUTSIDE="$W/outside:$W/repo"; mkdir -p "$W/repo/.git"
unset AOS_SRV
cat >"$W/stub/pi" <<'EOS'
#!/bin/sh
: >"$STUBDIR/pi-running"
n=0; while [ -e "$STUBDIR/pi-hold" ] && [ $n -lt 600 ]; do sleep 0.1; n=$((n+1)); done
rm -f "$STUBDIR/pi-running"
echo ok
EOS
chmod +x "$W/stub/pi"
cleanup() {
  rm -f "$W/pi-hold" "$W/hold"
  [ -d "$W/mnt" ] && aos-unmount "$W/mnt" >/dev/null 2>&1
  aos-shutdown "$R" >/dev/null 2>&1; wait
}
trap cleanup EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
eq() {   # eq NAME WANT GOT
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want: %s\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
A() { timeout 90 aos req "$@" 2>&1; }
SR() { timeout 90 "$TOOL" --root "$R" "$@" 2>&1; }
waitfor() { local i; for i in $(seq 200); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
up() { waitfor A "$1" state || die up "$1 does not answer"; }
new() { A "$1" kernel exec --name "$2" --log log "$H/src/$3" >/dev/null || die "exec-$2" failed; up "$1/kernel/procs/$2"; }
idle() { A "$1" agent status | grep -q '^idle'; }
text() { python3 -I -c 'import os,sys; print(os.path.relpath("kernel/procs/"+sys.argv[1], sys.argv[2]))' "$1" "${2:-$PLACE}"; }
words() { python3 -I -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]+"/agent/save.json"))["llm"]))' "$1"; }
llmline() { A "$1" agent llm set '$AOS_HOME/bin/aos' req "$2" llm call work >/dev/null || die llm-set "$1"; waitfor grep -qF -- "$2" "$1/agent/save.json" || die llm-saved "$1"; }
queue() { A "$1" eca-kernel queue; }
qhas() { queue "$1" | grep -Eq -- "$2"; }

out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R"); P=$R/kernel/procs; S=$R/$PLACE; L=$P/llms; N=$L/kernel/procs
new "$R" llms kernel
new "$L" eca-kernel eca-kernel
echo '{"models":[{"name":"fake","llm":["$AOS_HOME/lib/llm/fake-llm"],"flags":[]}],"presets":[{"name":"work","model":"fake"}]}' >"$W/conf.json"
for n in api-proxy api-local; do
  new "$L" $n fsm-text; mkdir -p "$N/$n/llm"; ln -s "$W/conf.json" "$N/$n/llm/conf.json"
  A "$N/$n" ext add llm >/dev/null || die ext-llm "$n"
done
new "$R" user fsm-text; new "$R" coder fsm-text
A "$R" kernel exec --stopped --name dead "$H/src/fsm-text" >/dev/null || die exec-dead failed
U=$P/user; C=$P/coder

. "$HERE/srv_tool.sh"
. "$HERE/srv_link.sh"
. "$HERE/srv_move.sh"
. "$HERE/srv_life.sh"
. "$HERE/srv_role.sh"
. "$HERE/srv_near.sh"
finish
