#!/usr/bin/env bash
# tree-eca.sh: eca fixture (line decl-eca-1220): eca-kernel (src/eca-kernel) and eca (src/eca-claude, its llm line on a stub `claude`, naming that eca kernel).
# eca-llm's own flags come before the CLI's. The llm line names $W/eca-stub/eca-llm: a two-line wrapper that puts a stub `claude` (writes a marker, exits 1) first on PATH and runs the real eca-llm,
# so nothing this fixture or a require starts can reach a real CLI. Rounds with a model wait for a tree-real-eca.sh (haiku).
ECA_STUB=$W/eca-stub
mkdir -p "$ECA_STUB/bin"
printf '#!/bin/sh\necho called >> "%s/claude-called"\nexit 1\n' "$ECA_STUB" > "$ECA_STUB/bin/claude"
printf '#!/bin/sh\nPATH="%s/bin:$PATH" exec "%s/lib/agent/eca/eca-llm" "$@"\n' "$ECA_STUB" "$H" > "$ECA_STUB/eca-llm"
chmod +x "$ECA_STUB/bin/claude" "$ECA_STUB/eca-llm"
ECA_K=$(aos req "$R" kernel exec --log eca-kernel.log "$H/src/eca-kernel") && obj eca-kernel "$R/kernel/procs/$ECA_K"
ECA_X=$(aos req "$R" kernel exec --log eca.log "$H/src/eca-claude") && obj eca "$R/kernel/procs/$ECA_X"
waitfor 10 aos req "$R/kernel/procs/$ECA_K" eca-kernel status
waitfor 10 aos req "$R/kernel/procs/$ECA_X" agent status
aos req "$R/kernel/procs/$ECA_X" agent llm set "$ECA_STUB/eca-llm" claude --eca-kernel "$R/kernel/procs/$ECA_K" --dangerously-skip-permissions >/dev/null 2>&1
need eca-kernel aos req "$R/kernel/procs/$ECA_K" eca-kernel status
need eca-kernel aos req "$R/kernel/procs/$ECA_K" eca-kernel queue
need eca aos req "$R/kernel/procs/$ECA_X" eca help
need eca sh -c 'aos req "$1" agent llm | grep -qF -- "$2/eca-llm claude"' x "$R/kernel/procs/$ECA_X" "$ECA_STUB"
need eca sh -c 'aos req "$1" eca peek status | grep -qx "slot: none"' x "$R/kernel/procs/$ECA_X"
need eca sh -c 'aos req "$1" eca ext ls | grep -qx eca-a2a' x "$R/kernel/procs/$ECA_X"
