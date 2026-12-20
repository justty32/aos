#!/usr/bin/env bash
# peek-llm.sh: harness eca-peek-llm: `eca peek status` must not say "a2a: on" while the llm line points at a missing eca-llm.
# Boots a kernel of its own at <work>/r and starts src/eca-claude with a stub `claude` first on PATH (writes a marker, exits 1; never a real CLI).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init eca-peek-llm "$1" "$2"
rm -rf "$W"; mkdir -p "$W/stub"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT
printf '#!/bin/sh\necho called >> "%s/claude-called"\nexit 1\n' "$W" > "$W/stub/claude"; chmod +x "$W/stub/claude"
export PATH="$W/stub:$PATH"
if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; echo "$NAME: 0 pass, 1 fail"; exit 1; fi
if ! N=$(aos req "$R" kernel exec --log eca.log "$H/src/eca-claude" 2>&1); then echo "FAIL exec"; echo "$N" | sed 's/^/  | /'; echo "$NAME: 0 pass, 1 fail"; exit 1; fi
P=$R/kernel/procs/$N
for i in $(seq 100); do aos req "$P" agent status >/dev/null 2>&1 && break; sleep 0.1; done

peek() { aos req "$P" eca peek status 2>&1 | grep '^a2a:'; }
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
# `agent llm set` refuses a missing path, so set it through a folder link to the real eca-llm and remove the link (what 77ae12978 did)
ln -s "$H/lib/agent/eca" "$W/old"
aos req "$P" agent llm set "$W/old/eca-llm" claude >/dev/null 2>&1; rm "$W/old"
chk set-took "^$W/old/eca-llm claude" "$(aos req "$P" agent llm 2>&1)"
chk missing-off '^a2a: off \(.*cannot be called' "$(peek)"
aos req "$P" agent say hi >/dev/null 2>&1
w=
for i in $(seq 100); do w=$(aos req "$P" agent status 2>&1 | grep '^waiting:'); case "$w" in *"llm failed"*) break;; esac; sleep 0.1; done
chk missing-waiting 'llm failed' "$w"
chk missing-no-claude '^none$' "$([ -e "$W/claude-called" ] && echo called || echo none)"
aos req "$P" agent llm set "$H/lib/agent/eca/eca-llm" claude >/dev/null 2>&1
chk fixed-on '^a2a: on, wait 30 s$' "$(peek)"
finish
