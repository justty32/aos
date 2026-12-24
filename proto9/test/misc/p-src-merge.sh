#!/usr/bin/env bash
# p-src-merge.sh checks `src merge "<item>" ...` of aos-spec/proc/updatable: only the named items; a named conflict takes the source's.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init src-merge "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
trap 'aos-shutdown "$W/r" >/dev/null 2>&1; true' EXIT
die() { echo "FAIL $1"; printf '%s\n' "$2" | sed 's/^/  | /'; fail=$((fail+1)); finish; exit 1; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eqz -- "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
out=$(aos-boot "$W/r" 2>&1) || die boot "$out"
R=$W/r; S=$W/s
up() {   # up NAME: an agent from a new copy S of the shipped source
  rm -rf "$S"; cp -r "$H/src/fsm-text" "$S"; printf 'BASE' >"$S/agent/system"; X=$R/kernel/procs/$1
  aos req "$R" kernel exec --name "$1" --log log "$S" >"$W/setup" 2>&1 || die "exec-$1" "$(cat "$W/setup")"
  local i; for i in {1..100}; do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
  aos req "$X" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1
}
tool_new() {   # tool_new NAME: a tool file in S
  local def='{"name":"'$1'","description":"d","inputSchema":{"type":"object","properties":{},"additionalProperties":false}}'
  printf '%s\n' '#!/bin/sh' "[ \"\$1\" = tooldef ] && { echo '$def'; exit 0; }" 'echo hi' >"$S/agent/tools/$1"; chmod +x "$S/agent/tools/$1"
}
eq() {   # eq NAME WANT GOT: exactly
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf 'want: %s\ngot: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
dif() { aos req "$X" src diff 2>&1 | sort; }
sys() { aos req "$X" agent system 2>&1; }

up a
printf 'ADMIN' | aos req "$X" agent system set >/dev/null 2>&1
printf 'NEW' >"$S/agent/system"; tool_new one; tool_new two
eq start 'conflict agent system
keep agent llm
take agent tools one
take agent tools two' "$(dif)"
got=$(aos req "$X" src merge "agent tools one" "no such" 2>&1); rc=$?
chk unknown-item '^2 .*no item "no such"' "$rc $got"
chk unknown-did-nothing 'take agent tools one' "$(dif)"
got=$(aos req "$X" src merge "agent tools one" 2>&1); rc=$?
eq named-take '0 take agent tools one' "$rc $got"
eq others-stay 'conflict agent system
keep agent llm
take agent tools two' "$(dif)"
got=$(aos req "$X" src merge "agent system" "agent llm" 2>&1); rc=$?
chk named-conflict '^0 ' "$rc $got"
chk conflict-took-source '^NEW' "$(sys)"
eq keep-still-keep 'keep agent llm
take agent tools two' "$(dif)"
aos req "$X" src merge >/dev/null 2>&1
eq all-as-before 'keep agent llm' "$(dif)"

# No base: a partial merge writes none, so what was not named is still a conflict.
up b
aos-shutdown "$R" >/dev/null 2>&1
python3 -I - "$X" <<'PY'
import json, sys
p = sys.argv[1] + '/agent/save.json'
d = json.load(open(p))
d.pop('original', None)
json.dump(d, open(p, 'w'))
PY
aos-boot "$R" >/dev/null 2>&1
for i in {1..100}; do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
printf 'NEW' >"$S/agent/system"; tool_new one
eq no-base-start 'conflict agent llm
conflict agent system
conflict agent tools one' "$(dif)"
aos req "$X" src merge "agent tools one" >/dev/null 2>&1
chk no-base-rest-stays 'conflict agent system' "$(dif)"
chk no-base-taken-gone '^0' "$(dif | grep -c 'tools one')"
finish
