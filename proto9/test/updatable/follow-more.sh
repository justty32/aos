#!/usr/bin/env bash
# follow-more.sh: the rest of harness updatable-follow, sourced by follow.sh (it uses its helpers): no base, an unreadable save.json, procs that are not agents, a new install.
sleepw() { aos req "$R" kernel sleep "$1" >/dev/null 2>&1; waitfor 10 test ! -S "$R/kernel/procs/$1/.sock"; }   # sleepw NAME: sleep it, wait for it to be gone
wakew() { aos req "$R" kernel wake "$1" >/dev/null 2>&1; waitfor 10 aos req "$R/kernel/procs/$1" agent status; }

# 8: no base: what differs from S is a conflict; a merge writes the base
cps c8; up c8
sysset "$X" 'ADMIN TEXT'
sleepw c8
python3 -c 'import json,sys; p=sys.argv[1]; d=json.load(open(p)); d.pop("original", None); json.dump(d, open(p, "w"))' "$X/agent/save.json"
wakew c8 || die c8-wake "c8 did not wake without a base"
chk c8-diff-conflict sh -c 'o=$(aos req "$1" src diff); printf "%s\n" "$o" | grep -qx "conflict agent system" &&
  printf "%s\n" "$o" | grep -qx "conflict agent llm" && ! printf "%s\n" "$o" | grep -q "^take\|^keep"' x "$X"
chk c8-merge-rc sh -c 'aos req "$1" src merge >/dev/null' x "$X"
chk c8-base-written python3 -c 'import json,sys; assert "original" in json.load(open(sys.argv[1]))' "$X/agent/save.json"
chk c8-merge-keeps-x test "$(sysget "$X")" = 'ADMIN TEXT'

# 9: read or refuse: an unreadable save.json -> the agent does not start, says which file, leaves it as it was
cps c9; up c9
sleepw c9
printf '{not json' > "$X/agent/save.json"; cp "$X/agent/save.json" "$W/save.bad"
aos req "$R" kernel wake c9 >/dev/null 2>&1; sleep 4
chk c9-agent-down sh -c '! timeout 5 aos req "$1" agent status'  x "$X"
chk c9-log-names-file sh -c 'grep -q "save.json" "$1/log"' x "$X"
chk c9-file-same cmp "$X/agent/save.json" "$W/save.bad"

# 11: procs that are not agents: diff prints nothing, merge does nothing, both exit 0
for k in kernel:$H0/src/kernel llm:$H0/src/llm; do
  n=u-${k%%:*}; aos req "$R" kernel exec --name "$n" "${k#*:}" >/dev/null 2>&1; waitfor 10 aos req "$R/kernel/procs/$n" state
  t "c11-$n-diff" 0 '' '' aos req "$R/kernel/procs/$n" src diff
  chk "c11-$n-merge" sh -c 'o=$(aos req "$1" src merge) && [ -z "$o" ]' x "$R/kernel/procs/$n"
done

# 12: a new install: the same tree is stopped, $AOS_HOME is removed and put back at the same path, the tree starts: every proc carries on
cp -a "$H0" "$W/h1" || die copy-home "cp -a failed"
use "$W/h1"; FAKE=$AOS_HOME/lib/llm/fake-llm; R1=$W/t1/r
out=$(aos-boot "$R1" 2>&1) || die boot-t1 "$out"
R1=$(realpath "$R1"); rec "$R1"
for n in a z; do
  aos req "$R1" kernel exec --name $n "$AOS_HOME/src/fsm-text" >/dev/null 2>&1; waitfor 10 aos req "$R1/kernel/procs/$n" agent status
  aos req "$R1/kernel/procs/$n" agent llm set "$FAKE" fake >/dev/null 2>&1
done
aos req "$R1" kernel exec --name kk "$AOS_HOME/src/kernel" >/dev/null 2>&1; waitfor 10 aos req "$R1/kernel/procs/kk" state
aos req "$R1" kernel exec --name ll "$AOS_HOME/src/llm" >/dev/null 2>&1; waitfor 10 aos req "$R1/kernel/procs/ll" state
aos req "$R1/kernel/procs/a" agent ask hello >/dev/null 2>&1
hist() { aos req "$R1/kernel/procs/a" agent history ls 2>&1 | wc -l; }
h0=$(hist)
aos req "$R1" kernel sleep z >/dev/null 2>&1; waitfor 10 test ! -S "$R1/kernel/procs/z/.sock"
lsl() { aos req "$R1" kernel ls -l | awk -F'\t' -v OFS='\t' '$2=="sleeping"{$2="running"} 1' | sort; }
lsl > "$W/ls.1"
aos-shutdown "$R1" >/dev/null 2>&1 || die shutdown-t1 "aos-shutdown failed"
rm -rf "$W/h1"; cp -a "$H0" "$W/h1" || die reinstall "cp -a failed"
out=$(aos-boot "$R1" 2>&1) || die boot-again "$out"
rec "$R1"
waitfor 20 sh -c '! aos req "$1" kernel ls -l | grep -q sleeping && aos req "$1/kernel/procs/z" agent status' x "$R1"
lsl > "$W/ls.2"
chk c12-ls-same diff "$W/ls.1" "$W/ls.2"
chk c12-all-running sh -c '[ "$(wc -l < "$1")" -ge 4 ] && ! grep -v "	running	" "$1"' x "$W/ls.2"
waitfor 10 aos req "$R1/kernel/procs/a" agent status
chk c12-history-same test "$(hist)" = "$h0"
chk c12-ask sh -c 'aos req "$1" agent ask hello | grep -q .' x "$R1/kernel/procs/a"
chk c12-slept-woke aos req "$R1/kernel/procs/z" agent status
