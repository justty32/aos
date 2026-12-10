# tests/32-ext-meta.sh: run.sh section 32 (12-09, user paragraphs 321-323, 333, 335, ext-common rule 6, line p9-ext-switch-1209): the lists an agent carries are kept in its own meta.json a level -- X/meta.json (X's own, paragraph 333), X/agent/meta.json, X/eca/meta.json (only while it is an eca, paragraph 335) -- keys "ext" (all it carries now: what counts), "ext-original" (copied from the source on the first start), "ext-added" (taken on by add), "ext-deleted" (taken away: no command writes it); not in save.json any more. A hand edit of "ext" while stopped counts at the next start, the other keys left as they are; an old save.json's doms / exts / eca_exts are moved in.
echo; echo "# 32. ext lists in the agent's own meta.json (ext, ext-original, ext-added, ext-deleted)"
EA=(agent ext)
sv32() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); print(" ".join(k for k in ("doms", "exts", "eca_exts") if k in d) or "none")' "$X30/agent/save.json"; }
re32() { "$C" "$K" kernel kill "$I30" > /dev/null; "$@"; "$C" "$K" kernel start "$I30" > /dev/null; waitfor '[ "$(ast "$X30")" = idle ]' 200; }
pm32() { printf '%s\n' "$2" > "$X30/$1"; }

mk30 "$W/s32" '{"ext": ["compact"]}' '{"ext": []}'
python3 -c 'import json, sys; p = sys.argv[1] + "/.aosm"; d = json.load(open(p)); d["eca"] = "eca/meta.json"; json.dump(d, open(p, "w"))' "$W/s32"
mkdir -p "$W/s32/eca"; echo '{"ext": ["eca-a2a"]}' > "$W/s32/eca/meta.json"; up30 "$W/s32"
c "32.1 first start: X/agent/meta.json = the source's list as \"ext\" and \"ext-original\"" grep -qx '{"ext": \["compact"\], "ext-original": \["compact"\]}' "$X30/agent/meta.json"
c "32.1 ... X/meta.json (X's own, paragraph 333) too" grep -qx '{"ext": \[\], "ext-original": \[\]}' "$X30/meta.json"
c "32.1 ... no X/eca/ (no eca, paragraph 335), though the source lists eca-a2a; no X/ext/meta.json" eval '[ ! -e "$X30/eca" ] && [ ! -e "$X30/ext/meta.json" ]'
xt "32.2 X agent ext add goal -> 0" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
c "32.2 ... X/agent/meta.json: ext has it, ext-added too" grep -qx '{"ext": \["compact", "goal"\], "ext-original": \["compact"\], "ext-added": \["goal"\]}' "$X30/agent/meta.json"
c "32.2 ... the source's meta is not written" grep -qx '{"ext": \["compact"\]}' "$W/s32/agent/meta.json"
xt "32.2 X ext add kernel -> 0" 0 '^carries kernel now$' "$C" "$X30" ext add kernel
c "32.2 ... X/meta.json written" grep -qx '{"ext": \["kernel"\], "ext-original": \[\], "ext-added": \["kernel"\]}' "$X30/meta.json"
c "32.2 ... no temp file left at the top of X" [ -z "$(ls -A "$X30" | grep tmp)" ]
c "32.3 save.json has no ext list" [ "$(sv32)" = none ]
H32='{"ext": ["compact", "tools-call"], "ext-original": ["compact", "goal"], "ext-deleted": ["goal"]}'
re32 pm32 agent/meta.json "$H32"
x "$C" "$X30" "${EA[@]}" ls
c "32.4 hand edit of \"ext\" while stopped (tools-call in, goal out), kill + start: ls = compact, tools-call" [ "$OUT" = "compact
tools-call" ]
xt "32.4 ... agent goal -> 2" E2 'extension goal' "$C" "$X30" agent goal
c "32.4 ... the other keys not made to fit (the file as written)" grep -qxF "$H32" "$X30/agent/meta.json"
xt "32.4 ... X ext ls still has kernel (X/meta.json)" 0 '^kernel$' "$C" "$X30" ext ls
xt "32.5 X agent ext add goal (deleted before) -> 0" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
c "32.5 ... in ext, out of ext-deleted, not in ext-added (it is in ext-original)" grep -qx '{"ext": \["compact", "tools-call", "goal"\], "ext-original": \["compact", "goal"\], "ext-deleted": \[\]}' "$X30/agent/meta.json"
re32 pm32 agent/meta.json '{"ext-original": ["compact", "goal"], "ext-added": ["llm-self"], "ext-deleted": ["compact"]}'
x "$C" "$X30" "${EA[@]}" ls
c "32.6 no \"ext\" key: ext-original + ext-added - ext-deleted (goal, llm-self)" [ "$OUT" = "goal
llm-self" ]
mv32() {
  rm "$X30/agent/meta.json" "$X30/meta.json"
  python3 -c 'import json, sys; p = sys.argv[1]; d = json.load(open(p)); d.update(exts=["llm-self"], doms=[]); json.dump(d, open(p, "w"))' "$X30/agent/save.json"
}
re32 mv32
x "$C" "$X30" "${EA[@]}" ls
c "32.7 an old save.json with exts / doms and no meta.json: moved in (agent ext ls = llm-self)" [ "$OUT" = llm-self ]
xt "32.7 ... X ext ls: agent only (doms [] moved in, not the source's)" 0 '^agent$' "$C" "$X30" ext ls
c "32.7 ... (one line)" [ "$(lines)" = 1 ]
c "32.7 ... X/agent/meta.json has it as \"ext\" and \"ext-original\"" grep -qx '{"ext": \["llm-self"\], "ext-original": \["llm-self"\]}' "$X30/agent/meta.json"
c "32.7 ... X/log says it was moved" grep -q 'moved the agent ext list from save.json to' "$X30/log"
c "32.7 ... and save.json has no ext list after its next write" [ "$(sv32)" = none ]
re32 pm32 agent/meta.json 'not json'
xt "32.8 X/agent/meta.json not JSON: a warning in agent status" 0 'agent/meta.json: cannot read it as JSON' "$C" "$X30" agent status
x "$C" "$X30" "${EA[@]}" ls
c "32.8 ... it goes on with the source's list (compact)" [ "$OUT" = compact ]
xt "32.8 ... an add works for this run" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
c "32.8 ... and the file is left as it is (not written)" grep -qx 'not json' "$X30/agent/meta.json"
re32 pm32 meta.json '{"note": "kept"}'
xt "32.9 X/meta.json with another key only: X ext ls -> agent (the source's [], nothing of ours there)" 0 '^agent$' "$C" "$X30" ext ls
xt "32.9 ... X ext add kernel -> 0" 0 '^carries kernel now$' "$C" "$X30" ext add kernel
c "32.9 ... the other key is left as it is, ours beside it" grep -qx '{"note": "kept", "ext": \["kernel"\], "ext-original": \[\], "ext-added": \["kernel"\]}' "$X30/meta.json"
ec32() { python3 -c 'import json, sys; p = sys.argv[1]; d = json.load(open(p)); d["llm"] = [sys.argv[2] + "/eca-llm", "claude"]; json.dump(d, open(p, "w"))' "$X30/agent/save.json" "$ME"; }
re32 ec32
c "32.10 started again as an eca (llm eca-llm): the first start of the eca level, X/eca/meta.json from the source" grep -qx '{"ext": \["eca-a2a"\], "ext-original": \["eca-a2a"\]}' "$X30/eca/meta.json"
xt "32.10 ... X eca ext ls -> eca-a2a" 0 '^eca-a2a$' "$C" "$X30" eca ext ls
"$C" "$K" kernel rm --kill "$I30" > /dev/null
c "32.11 a plain kernel keeps no list file (K ext ls is fixed: kernel)" [ ! -e "$K/meta.json" ]
