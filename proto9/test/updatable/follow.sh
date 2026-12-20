#!/usr/bin/env bash
# follow.sh: harness updatable-follow: `src diff` and `src merge` on agents against a copy of a source, one case per row of the three-way rule (proc/updatable main.md "The three-way rule").
# Cases 1-7 and 10 here; follow-more.sh (sourced at the end) has the cases of no base, an unreadable save.json, non-agent procs and a new install. Agents use the fake llm, no model is named.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init updatable-follow "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
H0=$H; PATH0=$(printf '%s' "$PATH" | tr ':' '\n' | grep -vxF "$H0/bin" | paste -sd:)
use() { export AOS_HOME=$1; export PATH=$1/bin:$PATH0; }       # use HOME: the install this shell runs
: > "$W/pids"
down() {      # down HOME ROOT: shut ROOT down with HOME's tools, then kill a recorded kernel pid that is still there
  [ -d "$2/kernel" ] || return 0
  AOS_HOME=$1 PATH=$1/bin:$PATH0 aos-shutdown "$2" >/dev/null 2>&1
  local p; for p in $(cat "$W/pids"); do kill -0 "$p" 2>/dev/null && kill "$p" 2>/dev/null; done; return 0
}
trap 'down "$H0" "$W/r"; down "$W/h1" "$W/t1/r"' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
waitfor() { local n=$(( $1 * 10 )) i; shift; for i in $(seq "$n"); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
rec() { cat "$1/kernel/pid" >> "$W/pids" 2>/dev/null; echo >> "$W/pids"; }
chk() {   # chk NAME CMD...: CMD must exit 0
  local n=$1 o; shift
  if o=$("$@" 2>&1 </dev/null); then pass=$((pass+1)); echo "PASS $n"; else fail=$((fail+1)); echo "FAIL $n"; printf '%s\n' "$o" | tail -6 | sed 's/^/  | /'; fi
}
FAKE=$H0/lib/llm/fake-llm
out=$(aos-boot "$W/r" 2>&1) || die boot "$out"
R=$(realpath "$W/r"); rec "$R"

cps() { S=$W/s-$1; rm -rf "$S"; cp -r "$H0/src/fsm-text" "$S"; }   # cps NAME: S = a copy of the shipped source (set S2's files, then up)
up() {   # up NAME: an agent from S, llm = the fake; sets X
  X=$R/kernel/procs/$1
  aos req "$R" kernel exec --name "$1" --log log "$S" >/dev/null 2>&1 || die "exec-$1" "kernel exec $1 failed"
  waitfor 10 aos req "$X" agent status || die "up-$1" "$1 does not answer agent status"
  aos req "$X" agent llm set "$FAKE" fake >/dev/null 2>&1
}
sysset() { printf '%s' "$2" | aos req "$1" agent system set; }
sysget() { aos req "$1" agent system | sed -e :a -e '/^\n*$/{$d;N;ba' -e '}'; }
dif() { aos req "$X" src diff 2>&1; }
meta() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); exec(sys.argv[2])' "$@"; }   # meta FILE 'STATEMENTS using d'
tool_new() {   # tool_new S NAME: a tool file in S whose tooldef name is NAME
  local def='{"name":"'$2'","description":"d","inputSchema":{"type":"object","properties":{},"additionalProperties":false}}'
  printf '%s\n' '#!/bin/sh' "[ \"\$1\" = tooldef ] && { echo '$def'; exit 0; }" 'echo hi' > "$1/agent/tools/$2"
  chmod +x "$1/agent/tools/$2"
}

# 1: the admin set llm -> keep
cps c1; up c1
t c1-keep-llm 0 'keep agent llm' '' aos req "$X" src diff

# 2: S2's system changed, X untouched -> take; merge does it; a second diff has no take
cps c2; printf 'BASE TEXT' > "$S/agent/system"; up c2
printf 'NEW TEXT' > "$S/agent/system"
chk c2-diff-take sh -c '[ "$(aos req "$1" src diff | grep -c "^take agent system$")" = 1 ]' x "$X"
chk c2-merge-rc sh -c 'aos req "$1" src merge >/dev/null' x "$X"
chk c2-system-new test "$(sysget "$X")" = 'NEW TEXT'
chk c2-diff-no-take sh -c '! aos req "$1" src diff | grep -q "^take"' x "$X"

# 3: conflict: both changed it, differently; merge keeps X's; the base moved to S's -> keep
cps c3; printf 'BASE TEXT' > "$S/agent/system"; up c3
sysset "$X" 'ADMIN TEXT'; printf 'S2 TEXT' > "$S/agent/system"
chk c3-diff-conflict sh -c 'aos req "$1" src diff | grep -qx "conflict agent system"' x "$X"
chk c3-merge-rc sh -c 'aos req "$1" src merge >/dev/null' x "$X"
chk c3-merge-keeps-x test "$(sysget "$X")" = 'ADMIN TEXT'
chk c3-diff-keep sh -c 'aos req "$1" src diff | grep -qx "keep agent system"' x "$X"

# 4: the admin removed a source tool, S unchanged -> keep; merge leaves it removed
cps c4; up c4
aos req "$X" agent tools rm now >/dev/null 2>&1
chk c4-diff-keep-tool sh -c 'aos req "$1" src diff | grep -qx "keep agent tools now"' x "$X"
chk c4-merge-rc sh -c 'aos req "$1" src merge >/dev/null' x "$X"
chk c4-stays-removed sh -c '! aos req "$1" agent tools ls | grep -q "^now	" && aos req "$1" src diff | grep -qx "keep agent tools now"' x "$X"

# 5: a tool added to S2 -> take; merge adds it
cps c5; up c5; tool_new "$S" wcnew
chk c5-diff-take-tool sh -c 'aos req "$1" src diff | grep -qx "take agent tools wcnew"' x "$X"
chk c5-merge-rc sh -c 'aos req "$1" src merge >/dev/null' x "$X"
chk c5-tool-added sh -c 'aos req "$1" agent tools ls | grep -q "^wcnew	"' x "$X"
chk c5-diff-no-take sh -c '! aos req "$1" src diff | grep -q "^take"' x "$X"

# 6: image added to S2's ext -> take agent ext image; the admin removed goal -> keep
cps c6; up c6
aos req "$X" agent ext rm goal >/dev/null 2>&1
meta "$S/agent/meta.json" 'd["ext"].append("image"); json.dump(d, open(sys.argv[1], "w"))'
chk c6-diff-lines sh -c 'o=$(aos req "$1" src diff | sort); [ "$o" = "$(printf "%s\n" "keep agent ext goal" "keep agent llm" "take agent ext image")" ]' x "$X"
chk c6-merge-rc sh -c 'aos req "$1" src merge >/dev/null' x "$X"
chk c6-ext-ls sh -c 'o=$(aos req "$1" agent ext ls); printf "%s\n" "$o" | grep -qx image && ! printf "%s\n" "$o" | grep -qx goal' x "$X"
chk c6-meta-lists meta "$X/agent/meta.json" 'e=set(d["ext"]); o=set(d["ext-original"]); a=set(d.get("ext-added", [])); r=set(d.get("ext-deleted", []))
assert "image" in e and "image" in o and "goal" in o and "goal" not in e and e == (o | a) - r, d'

# 7: the same change on both sides -> no line
cps c7; printf 'BASE TEXT' > "$S/agent/system"; up c7
sysset "$X" 'SAME TEXT'; printf 'SAME TEXT' > "$S/agent/system"
chk c7-no-system-line sh -c '! aos req "$1" src diff | grep -q "agent system"' x "$X"

# 10: an unknown flag is "Unknown calls": exit 2
chk c10-merge-flag sh -c 'aos req "$1" src merge --x >/dev/null 2>&1; [ $? = 2 ]' x "$X"
chk c10-diff-flag sh -c 'aos req "$1" src diff --x >/dev/null 2>&1; [ $? = 2 ]' x "$X"

. "$HERE/follow-more.sh"
finish
