#!/usr/bin/env bash
# tree-eca-claude.sh: claude fixture (line decl-eca-1220): eca-codex (an eca on codex, so no claude) and eca-claude-mem (a copy of src/eca-claude
# whose source lists memory and holds a skill and hooks.json); llm lines on a stub wrapper, never a real CLI.
# Independent of tree-eca.sh (it sorts after this file): its own stub dir, nothing from ECA_*. Neither eca is started with an eca kernel: no round is made.
# The copy of the source has its relative links made absolute (a copy elsewhere breaks them).
EC_STUB=$W/ec-stub
mkdir -p "$EC_STUB/bin"
for EC_C in claude codex; do printf '#!/bin/sh\necho called >> "%s/%s-called"\nexit 1\n' "$EC_STUB" "$EC_C" > "$EC_STUB/bin/$EC_C"; chmod +x "$EC_STUB/bin/$EC_C"; done
printf '#!/bin/sh\nPATH="%s/bin:$PATH" exec "%s/lib/agent/eca/eca-llm" "$@"\n' "$EC_STUB" "$H" > "$EC_STUB/eca-llm"
chmod +x "$EC_STUB/eca-llm"
EC_SRC=$W/ec-src/eca-claude-mem
mkdir -p "$W/ec-src" && cp -r "$H/src/eca-claude" "$EC_SRC"
while IFS= read -r -d "" EC_L; do ln -sfn "$(readlink -f "$EC_L")" "$EC_SRC${EC_L#"$H/src/eca-claude"}"; done < <(find "$H/src/eca-claude" -type l -print0)
mkdir -p "$EC_SRC/eca/claude/skills/ec-skill"
printf '{"ext": ["memory"]}\n' > "$EC_SRC/eca/claude/meta.json"
printf -- '---\nname: ec-skill\ndescription: a skill for the fixture\n---\nSay nothing.\n' > "$EC_SRC/eca/claude/skills/ec-skill/SKILL.md"
printf '{"PreToolUse": []}\n' > "$EC_SRC/eca/claude/hooks.json"
EC_A=$(aos req "$R" kernel exec --log eca-codex.log "$H/src/eca-claude") && obj eca-codex "$R/kernel/procs/$EC_A"
EC_B=$(aos req "$R" kernel exec --log eca-claude-mem.log "$EC_SRC") && obj eca-claude-mem "$R/kernel/procs/$EC_B"
waitfor 10 aos req "$R/kernel/procs/$EC_A" agent status
waitfor 10 aos req "$R/kernel/procs/$EC_B" agent status
aos req "$R/kernel/procs/$EC_A" agent llm set "$EC_STUB/eca-llm" codex --dangerously-skip-permissions >/dev/null 2>&1
aos req "$R/kernel/procs/$EC_B" agent llm set "$EC_STUB/eca-llm" claude --dangerously-skip-permissions >/dev/null 2>&1
need eca-codex sh -c 'aos req "$1" agent llm | grep -qF -- "$2/eca-llm codex"' x "$R/kernel/procs/$EC_A" "$EC_STUB"
need eca-codex aos req "$R/kernel/procs/$EC_A" eca help
need eca-codex sh -c '! aos req "$1" eca ext ls | grep -qx claude' x "$R/kernel/procs/$EC_A"
need eca-claude-mem sh -c 'aos req "$1" agent llm | grep -qF -- "$2/eca-llm claude"' x "$R/kernel/procs/$EC_B" "$EC_STUB"
need eca-claude-mem sh -c 'aos req "$1" eca ext ls | grep -qx claude' x "$R/kernel/procs/$EC_B"
need eca-claude-mem sh -c 'aos req "$1" eca claude ext ls | grep -qx memory' x "$R/kernel/procs/$EC_B"
