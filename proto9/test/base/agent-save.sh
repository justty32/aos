#!/usr/bin/env bash
# agent-save.sh: harness agent-save: what an agent keeps in X/agent/save.json across a kill -9 ("Cut off" in aos-spec/agent/main/restart).
# a message accepted but not yet taken in (say --queue while a round is busy) survives kill -9 and is answered after kernel start;
# Boots a root of its own at <work>/r; the agents use the fake llm ("slow N" keeps a round busy N s).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init agent-save "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME CMD...: CMD must exit 0
  local n=$1 o; shift
  if o=$("$@" 2>&1 </dev/null); then pass=$((pass+1)); echo "PASS $n"; else fail=$((fail+1)); echo "FAIL $n"; printf '%s\n' "$o" | tail -6 | sed 's/^/  | /'; fi
}
waitfor() { local n=$(( $1 * 10 )) i; shift; for i in $(seq "$n"); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
FAKE=$H/lib/llm/fake-llm
out=$(aos-boot "$R" 2>&1) || die boot "$out"
R=$(realpath "$R")
pid_of() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]+"/kernel/registry.json"))[sys.argv[2]]["pid"])' "$R" "$1"; }
up() {   # up NAME: an agent from the shipped source, llm = the fake; sets X
  X=$R/kernel/procs/$1
  aos req "$R" kernel exec --name "$1" --log log.txt "$H/src/fsm-text" >/dev/null 2>&1 || die "exec-$1" "kernel exec $1 failed"
  waitfor 10 aos req "$X" agent status || die "up-$1" "$1 does not answer agent status"
  aos req "$X" agent llm set "$FAKE" fake >/dev/null 2>&1
}
cut() {   # cut NAME: kill -9 the agent, then wait until its pid is gone
  local p; p=$(pid_of "$1"); kill -9 "$p"; waitfor 10 sh -c '! kill -0 "$1"' x "$p"
}

# (a) a queued message not yet taken in survives kill -9
up q1
aos req "$X" agent say 'slow 6 first' >/dev/null
waitfor 10 sh -c 'aos req "$1" agent status | grep -qi "running\|working\|busy\|round"' x "$X"
M2=$(aos req "$X" agent say --queue 'second one' ) || die say-queue "$M2"
chk q1-in-save sh -c 'grep -q "second one" "$1/agent/save.json"' x "$X"
cut q1
aos req "$R" kernel start q1 >/dev/null 2>&1
chk q1-up waitfor 10 aos req "$X" agent status
chk q1-listen-returns-after-next-message sh -c 'aos req "$1" agent say third >/dev/null; timeout 20 aos req "$1" agent listen "$2" | grep -q .' x "$X" "$M2"
chk q1-history-has-second sh -c 'aos req "$1" agent history ls -a | grep -q "second one"' x "$X"

finish
