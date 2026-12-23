#!/usr/bin/env bash
# mv.sh: harness aos-mv: wf/tools/aos-mv moves agents and sub-kernels on a scratch root (fake models): letters, cuts, refusals, --dry.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init aos-mv "$1" "$2"
rm -rf "$W"; mkdir -p "$W/outside"; W=$(realpath "$W")
R=$W/r; MV=$HERE/../../../wf/tools/aos-mv; exec </dev/null
trap 'touch "$W/stop"; wait; aos-shutdown "$R" >/dev/null 2>&1' EXIT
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
M() { timeout 300 "$MV" --outside "$W/outside" "$@" 2>&1; }
up() { local i; for i in $(seq 150); do A "$1" state >/dev/null && return 0; sleep 0.1; done; die up "$1 does not answer"; }
new_agent() {   # new_agent KERNEL NAME [exec flags...]: a fsm-text agent on the fake llm
  local k=$1 n=$2; shift 2
  A "$k" kernel exec --name "$n" "$@" "$H/src/fsm-text" >/dev/null || die "exec-$n" failed
  up "$k/kernel/procs/$n"; A "$k/kernel/procs/$n" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null || die "llm-$n" failed
}
# Waiting for idle alone would be wrong: the round for the letter may not have begun yet, so its answer is waited for too.
settled() {   # settled AGENT TITLE: the agent answered the notice of the letter TITLE and is idle
  local i t=$'\t'
  for i in $(seq 600); do
    A "$1" agent history ls -a | grep -Eq -- "${t}assistant${t}.*: $2\. Read:" && [ "$(A "$1" agent status | head -1)" = idle ] && return 0
    sleep 0.1
  done
  die settled "$1 never settled on $2: $(A "$1" agent status; A "$1" agent history ls -a)"
}
snapshot() { cat "$R/kernel/registry.json" "$KN/kernel/registry.json"; ls -A "$P" "$N"; }
has() { [ -e "$1" ] || [ -L "$1" ] && echo there || echo gone; }
ids() { A "$1" kernel ls | tr '\n' ' '; }
entry() { python3 -I -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]+"/kernel/registry.json"))[sys.argv[2]].get(sys.argv[3])))' "$@"; }
letters() {   # letters AGENT TITLE-REGEX: the titles of that form in its mailbox, one a line
  python3 -I - "$1/agent/save.json" "$2" <<'P'
import json, re, sys
for r in json.load(open(sys.argv[1]))['mail']['box']:
    t = r['letter'].get('title', '')
    if r['dir'] == 'in' and re.fullmatch(sys.argv[2], t):
        print(t)
P
}

out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R"); P=$R/kernel/procs
A "$R" kernel exec --name kn "$H/src/kernel" >/dev/null || die exec-kn failed
KN=$P/kn; N=$KN/kernel/procs; up "$KN"
new_agent "$R" s

. "$HERE/mv_move.sh"
. "$HERE/mv_cuts.sh"
. "$HERE/mv_more.sh"
. "$HERE/mv_args.sh"
. "$HERE/mv_role.sh"
finish
