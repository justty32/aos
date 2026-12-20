#!/usr/bin/env bash
# tree-proc-peer.sh: the peer fixture (line decl-proc-1220): `peer`, the attached program folder N/peer of a port, built by hand with no hub and no model.
PP_A=$(aos req "$R" kernel exec "$H/src/fsm-text") && PP_N="$R/kernel/procs/$PP_A"
waitfor 10 aos req "$PP_N" agent status
aos req "$PP_N" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1
mkdir -p "$PP_N/peer" "$W/pp-hub"
ln -s "$H/lib/peer/peer" "$PP_N/peer/.exec"
PP_STUB="$PP_N/root/repo-x/main/agent/mail"
mkdir -p "$PP_STUB/spool" "$PP_STUB/door/spool"
ln -s "$H/lib/agent/mail/mail-put" "$PP_STUB/.exec"
ln -s "$PP_N" "$W/pp-there"
printf '{"self": "pp-here", "addr": "%s/pp-there", "root": "%s", "repo": "%s/pp-hub"}\n' "$W" "$R" "$W" > "$PP_N/peer/conf.json"
obj peer "$PP_N/peer"
need peer aos exec "$PP_N/peer" help
need peer aos exec "$PP_N/peer" status
need peer sh -c 'aos exec "$1" ls | grep -q "	0$"' x "$PP_N/peer"
