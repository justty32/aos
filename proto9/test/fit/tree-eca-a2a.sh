#!/usr/bin/env bash
# tree-eca-a2a.sh: variant eca without eca-a2a (src/eca-claude after `eca ext rm eca-a2a`), the negative object of the eca-a2a spec (line decl-eca-1220).
# Its llm line is on a stub `claude` (writes a marker, exits 1) behind a two-line wrapper like tree-eca.sh's, so nothing here can reach a real CLI; it names no eca kernel (no `slot:` line).
EA_STUB=$W/ea-stub
mkdir -p "$EA_STUB/bin"
printf '#!/bin/sh\necho called >> "%s/claude-called"\nexit 1\n' "$EA_STUB" > "$EA_STUB/bin/claude"
printf '#!/bin/sh\nPATH="%s/bin:$PATH" exec "%s/lib/agent/eca/eca-llm" "$@"\n' "$EA_STUB" "$H" > "$EA_STUB/eca-llm"
chmod +x "$EA_STUB/bin/claude" "$EA_STUB/eca-llm"
EA_X=$(aos req "$R" kernel exec --log eca-noa2a.log "$H/src/eca-claude") && obj eca-noa2a "$R/kernel/procs/$EA_X"
waitfor 10 aos req "$R/kernel/procs/$EA_X" agent status
aos req "$R/kernel/procs/$EA_X" agent llm set "$EA_STUB/eca-llm" claude --dangerously-skip-permissions >/dev/null 2>&1
aos req "$R/kernel/procs/$EA_X" eca ext rm eca-a2a >/dev/null 2>&1
need eca-noa2a aos req "$R/kernel/procs/$EA_X" eca help
need eca-noa2a sh -c 'aos req "$1" agent llm | grep -qF -- "$2/eca-llm claude"' x "$R/kernel/procs/$EA_X" "$EA_STUB"
need eca-noa2a sh -c 'aos req "$1" eca ext ls | grep -qx claude' x "$R/kernel/procs/$EA_X"
need eca-noa2a sh -c '! aos req "$1" eca ext ls | grep -qx eca-a2a' x "$R/kernel/procs/$EA_X"
need eca-noa2a sh -c '! aos req "$1" eca peek status | grep -q "^slot:"' x "$R/kernel/procs/$EA_X"
