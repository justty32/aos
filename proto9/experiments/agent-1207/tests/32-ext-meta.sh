# tests/32-ext-meta.sh: run.sh section 32 (12-09, user paragraphs 321-323, 333, 335, 339, 340, ext-common rules 6, 7, line p9-ext-switch-1209): what an agent took on is registered in its own meta.json a level -- X/meta.json (X's own, paragraph 333: agent, kernel, ...), X/agent/meta.json, X/eca/meta.json (only while it is an eca, paragraph 335), each with the level's .aosm ("meta": "meta.json") beside it (paragraph 339) -- keys "ext" (all it carries now; a start takes on what it says), "ext-original" (what it had on its first start), "ext-added", "ext-deleted"; not in save.json. A hand edit of "ext" while stopped counts at the next start; a register the same as what came up is left as written.
echo; echo "# 32. the register: the agent's own meta.json a level (ext, ext-original, ext-added, ext-deleted) and its .aosm"
EA=(agent ext)
sv32() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); print(" ".join(k for k in ("doms", "exts", "eca_exts") if k in d) or "none")' "$X30/agent/save.json"; }
re32() { "$C" "$K" kernel kill "$I30" > /dev/null; "$@"; "$C" "$K" kernel start "$I30" > /dev/null; waitfor '[ "$(ast "$X30")" = idle ]' 200; }
pm32() { printf '%s\n' "$2" > "$X30/$1"; }

mk30 "$W/s32" '{"ext": ["compact"]}' '{"ext": []}'
mkdir -p "$W/s32/eca"; echo '{"meta": "meta.json"}' > "$W/s32/eca/.aosm"; echo '{"ext": ["eca-a2a"]}' > "$W/s32/eca/meta.json"; up30 "$W/s32"
c "32.1 first start: X/agent/meta.json = what it took on, as \"ext\" and \"ext-original\"" grep -qx '{"ext": \["compact"\], "ext-original": \["compact"\]}' "$X30/agent/meta.json"
c "32.1 ... X/meta.json registers agent though the source's top list is empty (it is there: paragraph 340)" grep -qx '{"ext": \["agent"\], "ext-original": \["agent"\]}' "$X30/meta.json"
c "32.1 ... X/.aosm and X/agent/.aosm point at them (paragraph 339)" eval '[ "$(cat "$X30/.aosm")" = "{\"meta\": \"meta.json\"}" ] && [ "$(cat "$X30/agent/.aosm")" = "{\"meta\": \"meta.json\"}" ]'
c "32.1 ... no X/eca/ (no eca, paragraph 335), though the source lists eca-a2a; no X/ext/meta.json" eval '[ ! -e "$X30/eca" ] && [ ! -e "$X30/ext/meta.json" ]'
xt "32.2 X agent ext add goal -> 0" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
c "32.2 ... X/agent/meta.json: ext has it, ext-added too" grep -qx '{"ext": \["compact", "goal"\], "ext-original": \["compact"\], "ext-added": \["goal"\]}' "$X30/agent/meta.json"
c "32.2 ... the source's meta is not written" grep -qx '{"ext": \["compact"\]}' "$W/s32/agent/meta.json"
xt "32.2 X ext add kernel -> 0" 0 '^carries kernel now$' "$C" "$X30" ext add kernel
c "32.2 ... X/meta.json written" grep -qx '{"ext": \["agent", "kernel"\], "ext-original": \["agent"\], "ext-added": \["kernel"\]}' "$X30/meta.json"
c "32.2 ... no temp file left at the top of X" [ -z "$(ls -A "$X30" | grep tmp)" ]
c "32.3 save.json has no ext list" [ "$(sv32)" = none ]
H32='{"ext": ["compact", "tools-call"], "ext-original": ["compact", "goal"], "ext-deleted": ["goal"]}'
re32 pm32 agent/meta.json "$H32"
x "$C" "$X30" "${EA[@]}" ls
c "32.4 hand edit of \"ext\" while stopped (tools-call in, goal out), kill + start: ls = compact, tools-call" [ "$OUT" = "compact
tools-call" ]
xt "32.4 ... agent goal -> 2" E2 'extension goal' "$C" "$X30" agent goal
c "32.4 ... all of it came up: the file left as written" grep -qxF "$H32" "$X30/agent/meta.json"
xt "32.4 ... X ext ls still has kernel (X/meta.json)" 0 '^kernel$' "$C" "$X30" ext ls
xt "32.5 X agent ext add goal (deleted before) -> 0" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
c "32.5 ... written: the four keys agree (goal out of ext-deleted; tools-call, not there at first, in ext-added)" grep -qx '{"ext": \["compact", "tools-call", "goal"\], "ext-original": \["compact", "goal"\], "ext-added": \["tools-call"\], "ext-deleted": \[\]}' "$X30/agent/meta.json"
re32 pm32 agent/meta.json '{"ext-original": ["compact", "goal"], "ext-added": ["llm-self"], "ext-deleted": ["compact"]}'
x "$C" "$X30" "${EA[@]}" ls
c "32.6 no \"ext\" key: ext-original + ext-added - ext-deleted (goal, llm-self)" [ "$OUT" = "goal
llm-self" ]
re32 pm32 agent/meta.json '{"ext": ["goal", "nosuch"], "ext-original": ["goal", "nosuch"]}'
x "$C" "$X30" "${EA[@]}" ls
c "32.7 a name not known in the register: not taken on (ls = goal)" [ "$OUT" = goal ]
c "32.7 ... registered as it came up: nosuch out of ext, into ext-deleted" grep -qx '{"ext": \["goal"\], "ext-original": \["goal", "nosuch"\], "ext-deleted": \["nosuch"\]}' "$X30/agent/meta.json"
re32 pm32 agent/meta.json 'not json'
xt "32.8 X/agent/meta.json not JSON: a warning in agent status" 0 'agent/meta.json: cannot read it as JSON' "$C" "$X30" agent status
x "$C" "$X30" "${EA[@]}" ls
c "32.8 ... it goes on with the source's list (compact)" [ "$OUT" = compact ]
xt "32.8 ... an add works for this run" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
c "32.8 ... and the file is left as it is (not written)" grep -qx 'not json' "$X30/agent/meta.json"
re32 pm32 meta.json '{"note": "kept"}'
xt "32.9 X/meta.json with another key only: X ext ls -> agent (the source's [], nothing of ours there)" 0 '^agent$' "$C" "$X30" ext ls
xt "32.9 ... X ext add kernel -> 0" 0 '^carries kernel now$' "$C" "$X30" ext add kernel
c "32.9 ... the other key is left as it is, ours beside it" grep -qx '{"note": "kept", "ext": \["agent", "kernel"\], "ext-original": \["agent"\], "ext-added": \["kernel"\]}' "$X30/meta.json"
ec32() { python3 -c 'import json, sys; p = sys.argv[1]; d = json.load(open(p)); d["llm"] = [sys.argv[2] + "/eca-llm", "claude"]; json.dump(d, open(p, "w"))' "$X30/agent/save.json" "$ME"; }
re32 ec32
c "32.10 started again as an eca (llm eca-llm): the first start of the eca level, X/eca/meta.json from the source" grep -qx '{"ext": \["eca-a2a"\], "ext-original": \["eca-a2a"\]}' "$X30/eca/meta.json"
c "32.10 ... X/eca/.aosm beside it" grep -qx '{"meta": "meta.json"}' "$X30/eca/.aosm"
c "32.10 ... X/meta.json registers eca (the top list never named it: it is there, paragraph 340)" grep -qx '{"note": "kept", "ext": \["agent", "eca", "kernel"\], "ext-original": \["agent"\], "ext-added": \["kernel", "eca"\]}' "$X30/meta.json"
xt "32.10 ... X eca ext ls -> eca-a2a" 0 '^eca-a2a$' "$C" "$X30" eca ext ls
"$C" "$K" kernel rm --kill "$I30" > /dev/null
c "32.11 a plain kernel keeps no list file (K ext ls is fixed: kernel)" [ ! -e "$K/meta.json" ]
