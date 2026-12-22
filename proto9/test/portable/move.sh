#!/usr/bin/env bash
# move.sh: harness portable-move: a running tree and its install are moved with mv, booted again, and everything still works (proc/portable main.md "How to move").
# All under <work>: h1 (a copy of the home) with a root t1/r holding agents, a kernel with a proc, an llm kernel and human; stopped, mv h1 h2, mv t1 t2, booted with AOS_HOME=h2.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init portable-move "$1" "$2"
rm -rf "$W"; mkdir -p "$W"; W=$(realpath "$W")
H0=$H; PATH0=$(printf '%s' "$PATH" | tr ':' '\n' | grep -vxF "$H0/bin" | paste -sd:)
use() { export AOS_HOME=$1; export PATH=$1/bin:$PATH0; }       # use HOME: the install this shell runs
: > "$W/pids"
down() {      # down HOME ROOT: shut ROOT down with HOME's tools, then kill a recorded kernel pid that is still there
  [ -d "$2/kernel" ] || return 0
  AOS_HOME=$1 PATH=$1/bin:$PATH0 aos-shutdown "$2" >/dev/null 2>&1
  local p; for p in $(cat "$W/pids"); do kill -0 "$p" 2>/dev/null && kill "$p" 2>/dev/null; done; return 0
}
trap 'down "$W/h1" "$W/t1/r"; down "$W/h2" "$W/t2/r"' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
chk() {   # chk NAME CMD...: CMD must exit 0
  local n=$1 o; shift
  if o=$("$@" 2>&1 </dev/null); then pass=$((pass+1)); echo "PASS $n"; else fail=$((fail+1)); echo "FAIL $n"; printf '%s\n' "$o" | tail -6 | sed 's/^/  | /'; fi
}
waitfor() { local n=$(( $1 * 10 )) i; shift; for i in $(seq "$n"); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
rec() { cat "$1/kernel/pid" >> "$W/pids" 2>/dev/null; echo >> "$W/pids"; }
req() { aos req "$@"; }

# ---- before: h1 and t1/r
cp -a "$H0" "$W/h1" || die copy-home "cp -a failed"
use "$W/h1"; R=$W/t1/r
out=$(aos-boot "$R" 2>&1) || die boot-1 "$out"
R=$(realpath "$R"); rec "$R"
FAKE=$AOS_HOME/lib/llm/fake-llm
start() {   # start KERNEL NAME SRC: kernel exec --name NAME SRC; waits for it to answer state
  req "$1" kernel exec --name "$2" "$3" >/dev/null 2>&1 || die "exec-$2" "kernel exec $2 failed"
  waitfor 10 req "$1/kernel/procs/$2" state || die "up-$2" "$2 does not answer state"
}
agent_up() {   # agent_up X: llm = the fake, a timer and a hook that name the install
  waitfor 10 req "$1" agent status
  req "$1" agent llm set "$FAKE" fake >/dev/null 2>&1
  req "$1" agent timer add --name mv-t --after 1h -- "$AOS_HOME/tool/base/now/.exec" >/dev/null 2>&1
  req "$1" agent hook new_mail add --name mv-h -- "$AOS_HOME/tool/base/now/.exec" >/dev/null 2>&1
}
start "$R" a "$AOS_HOME/src/fsm-text"; agent_up "$R/kernel/procs/a"
start "$R" z "$AOS_HOME/src/fsm-text"; agent_up "$R/kernel/procs/z"
start "$R" kk "$AOS_HOME/src/kernel"
start "$R/kernel/procs/kk" ua "$AOS_HOME/src/fsm-text"; agent_up "$R/kernel/procs/kk/kernel/procs/ua"
start "$R" llm "$AOS_HOME/src/llm"
start "$R" hum "$AOS_HOME/src/human"
req "$R" kernel sleep a >/dev/null 2>&1 || die sleep-a "kernel sleep a failed"
req "$R/kernel/procs/z" ctl stop >/dev/null 2>&1; waitfor 10 test ! -S "$R/kernel/procs/z/.sock"
lsl() { req "$1" kernel ls -l | sort; }
z_stopped() { lsl "$R" | grep -q "^z.stopped"; }      # its .sock goes a moment before the kernel marks it
waitfor 10 z_stopped
lsl "$R" > "$W/ls-top.1"; lsl "$R/kernel/procs/kk" > "$W/ls-kk.1"
chk before-states sh -c 'grep -q "^a.sleeping" "$1" && grep -q "^z.stopped" "$1" && grep -q "^kk.running" "$1" && grep -q "^ua.running" "$2"' x "$W/ls-top.1" "$W/ls-kk.1"
aos-shutdown "$R" >/dev/null 2>&1 || die shutdown-1 "aos-shutdown failed"

# ---- move: h1 -> h2, t1 -> t2
mv "$W/h1" "$W/h2" && mv "$W/t1" "$W/t2" || die mv "mv failed"
use "$W/h2"; R=$W/t2/r
out=$(aos-boot "$R" 2>&1) || die boot-2 "$out"
R=$(realpath "$R"); rec "$R"; K=$R/kernel/procs/kk
up() { ! req "$R" kernel ls -l | grep -q 'sleeping' && req "$K" kernel ls -l | grep -q '^ua.running'; }
waitfor 20 up
want() { sed "s#$W/h1#$W/h2#g" "$1" | awk -F'\t' -v OFS='\t' '$2=="sleeping"{$2="running"} 1' | sort; }
lsl "$R" > "$W/ls-top.2"; lsl "$K" > "$W/ls-kk.2"
chk ls-top-as-it-was diff <(want "$W/ls-top.1") "$W/ls-top.2"
chk ls-kk-as-it-was diff <(want "$W/ls-kk.1") "$W/ls-kk.2"
chk ls-targets-in-h2 sh -c '! grep -q "$1/h1" "$2" "$3" && grep -q "$1/h2/src" "$2"' x "$W" "$W/ls-top.2" "$W/ls-kk.2"

A=$R/kernel/procs/a; Z=$R/kernel/procs/z; UA=$K/kernel/procs/ua
waitfor 10 req "$A" agent status
chk woken-tools-ls sh -c 'o=$(aos req "$1" agent tools ls) && [ "$(printf "%s\n" "$o" | grep -c "^[a-z_]*	.")" = "$(ls "$2/src/fsm-text/agent/tools" | wc -l)" ]' x "$A" "$W/h2"
chk woken-tools-run sh -c 'aos req "$1" agent tools ls | grep -q "^now"' x "$A"
chk woken-timer-h2 sh -c 'aos req "$1" agent timer ls | grep -q "mv-t" && aos req "$1" agent timer ls | grep -qF "$2/h2/tool/base/now/.exec"' x "$A" "$W"
chk woken-hook-h2 sh -c 'aos req "$1" agent hook new_mail ls | grep -qF "$2/h2/tool/base/now/.exec"' x "$A" "$W"
chk woken-llm-h2 sh -c 'aos req "$1" agent llm | grep -qF "$2/h2/lib/llm/fake-llm"' x "$A" "$W"
chk woken-ask sh -c 'aos req "$1" agent ask hello | grep -q .' x "$A"
chk under-kernel-ask sh -c 'aos req "$1" agent ask hello | grep -q .' x "$UA"
chk llm-up req "$R/kernel/procs/llm" llm status
chk human-up req "$R/kernel/procs/hum" state

# a letter to the stopped agent z by the path of its delivery program, then z starts and has it
chk z-stopped test ! -S "$Z/.sock"
chk letter-put sh -c 'printf "%s" "{\"id\":71,\"from\":\"/x/y\",\"to\":\"$1\",\"title\":\"moved letter\",\"text\":\"b\"}" | "$1/agent/mail/.exec" put' x "$Z"
req "$R" kernel start z >/dev/null 2>&1; waitfor 10 req "$Z" agent status
chk letter-landed sh -c 'aos req "$1" agent mail ls | grep -q "moved letter"' x "$Z"
chk z-timer-h2 sh -c 'aos req "$1" agent timer ls | grep -qF "$2/h2/tool/base/now/.exec"' x "$Z" "$W"

# nothing of the old place in the kept files, no link to it anywhere in the tree
chk no-h1-in-kept-files sh -c '! grep -rlF --include=registry.json --include=save.json --include=list.json --include=hooks.json "$1/h1" "$1/t2"' x "$W"
chk no-link-to-h1 sh -c 'o=$(find "$1/t2" -type l \( -lname "$1/h1/*" -o -lname "$1/t1/*" \)); [ -z "$o" ] || { echo "$o"; exit 1; }' x "$W"

# blocker 3: a copy of a shipped source folder, outside the install, runs
mkdir -p "$W/mine"; cp -r "$W/h2/src/human" "$W/h2/src/fsm-text" "$W/mine/"
req "$R" kernel exec --name mine-fsm "$W/mine/fsm-text" >/dev/null 2>&1; waitfor 10 req "$R/kernel/procs/mine-fsm" agent status
req "$R" kernel exec --name mine-hum "$W/mine/human" >/dev/null 2>&1; waitfor 10 req "$R/kernel/procs/mine-hum" agent status
req "$R/kernel/procs/mine-fsm" agent llm set "$AOS_HOME/lib/llm/fake-llm" fake >/dev/null 2>&1
chk mine-fsm-ask sh -c 'aos req "$1" agent ask hello | grep -q .' x "$R/kernel/procs/mine-fsm"
chk mine-human-ask sh -c 'aos req "$1" agent ask hello | grep -q .' x "$R/kernel/procs/mine-hum"
chk mine-no-link sh -c '[ -z "$(find "$1" -type l -lname "/*")" ]' x "$W/mine"

# AOS_HOME unset: a kernel that reads $AOS_HOME/ refuses and leaves its registry as it was
aos-shutdown "$R" >/dev/null 2>&1 || die shutdown-2 "aos-shutdown failed"
chk registry-keeps-var grep -qF '$AOS_HOME/' "$R/kernel/registry.json"
cp "$R/kernel/registry.json" "$W/reg.before"
out=$(env -u AOS_HOME timeout 15 "$W/h2/bin/aos-kernel" "$R" 2>&1); rc=$?
chk unset-refuses sh -c '[ "$1" != 0 ] && [ "$1" != 124 ] && printf "%s" "$2" | grep -q AOS_HOME' x "$rc" "$out"
chk unset-registry-same cmp "$W/reg.before" "$R/kernel/registry.json"
chk unset-no-kernel test ! -S "$R/.sock"
finish
