# tests/32-ext-meta.sh: run.sh section 32 (12-09, user paragraphs 321-323, ext-common 0.2.0 rule 6, line p9-ext-switch-1209): the lists an agent carries are kept in its own meta.json a level -- X/ext/meta.json (X's own), X/agent/meta.json, X/eca/meta.json -- keys "ext" (copied from the source on the first start), "ext-added" (taken on by add), "ext-deleted" (taken away: counted, no command writes it); not in save.json any more. A hand edit while stopped counts at the next start; an old save.json's doms / exts / eca_exts are moved in.
echo; echo "# 32. ext lists in the agent's own meta.json (ext, ext-added, ext-deleted)"
EA=(agent ext)
sv32() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); print(" ".join(k for k in ("doms", "exts", "eca_exts") if k in d) or "none")' "$X30/agent/save.json"; }
re32() { "$C" "$K" kernel kill "$I30" > /dev/null; "$@"; "$C" "$K" kernel start "$I30" > /dev/null; waitfor '[ "$(ast "$X30")" = idle ]' 200; }

mk30 "$W/s32" '{"ext": ["compact"]}' '{"ext": []}'; up30 "$W/s32"
c "32.1 first start: X/agent/meta.json = the source's list as \"ext\"" grep -qx '{"ext": \["compact"\]}' "$X30/agent/meta.json"
c "32.1 ... X/ext/meta.json (X's own) and X/eca/meta.json too" bash -c 'grep -qx "{\"ext\": \[\]}" "$0/ext/meta.json" && grep -qx "{\"ext\": \[\]}" "$0/eca/meta.json"' "$X30"
c "32.1 ... nothing at the top of X but proc entries (no X/meta.json)" [ ! -e "$X30/meta.json" ]
xt "32.2 X agent ext add goal -> 0" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
c "32.2 ... X/agent/meta.json: goal in \"ext-added\"" grep -qx '{"ext": \["compact"\], "ext-added": \["goal"\]}' "$X30/agent/meta.json"
c "32.2 ... the source's meta is not written" grep -qx '{"ext": \["compact"\]}' "$W/s32/agent/meta.json"
xt "32.2 X ext add kernel -> 0, in X/ext/meta.json's \"ext-added\"" 0 '^carries kernel now$' "$C" "$X30" ext add kernel
c "32.2 ... (written)" grep -qx '{"ext": \[\], "ext-added": \["kernel"\]}' "$X30/ext/meta.json"
c "32.3 save.json has no ext list" [ "$(sv32)" = none ]
re32 eval 'printf "%s\n" "{\"ext\": [\"compact\", \"goal\"], \"ext-added\": [\"tools-call\"], \"ext-deleted\": [\"goal\"]}" > "$X30/agent/meta.json"'
x "$C" "$X30" "${EA[@]}" ls
c "32.4 hand edit while stopped (ext-deleted goal, ext-added tools-call), kill + start: ls = compact, tools-call" [ "$OUT" = "compact
tools-call" ]
xt "32.4 ... agent goal -> 2 (taken away by ext-deleted)" E2 'extension goal' "$C" "$X30" agent goal
xt "32.4 ... X ext ls still has kernel (X/ext/meta.json)" 0 '^kernel$' "$C" "$X30" ext ls
xt "32.5 X agent ext add goal (deleted before) -> 0" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
c "32.5 ... out of \"ext-deleted\", and back in (it was in \"ext\")" grep -qx '{"ext": \["compact", "goal"\], "ext-added": \["tools-call"\], "ext-deleted": \[\]}' "$X30/agent/meta.json"
xt "32.5 ... agent goal -> 0" 0 '' "$C" "$X30" agent goal
mv32() {
  rm "$X30/agent/meta.json" "$X30/ext/meta.json"
  python3 -c 'import json, sys; p = sys.argv[1]; d = json.load(open(p)); d.update(exts=["llm-self"], doms=[]); json.dump(d, open(p, "w"))' "$X30/agent/save.json"
}
re32 mv32
x "$C" "$X30" "${EA[@]}" ls
c "32.6 an old save.json with exts / doms and no meta.json: moved in (agent ext ls = llm-self)" [ "$OUT" = llm-self ]
xt "32.6 ... X ext ls: agent only (doms [] moved in, not the source's)" 0 '^agent$' "$C" "$X30" ext ls
c "32.6 ... (one line)" [ "$(lines)" = 1 ]
c "32.6 ... X/agent/meta.json has it as \"ext\"" grep -qx '{"ext": \["llm-self"\]}' "$X30/agent/meta.json"
c "32.6 ... X/log says it was moved" grep -q 'moved the agent ext list from save.json to' "$X30/log"
c "32.6 ... and save.json has no ext list after its next write" [ "$(sv32)" = none ]
re32 eval 'printf "not json\n" > "$X30/agent/meta.json"'
xt "32.7 X/agent/meta.json not JSON: a warning in agent status" 0 'agent/meta.json: cannot read it as JSON' "$C" "$X30" agent status
x "$C" "$X30" "${EA[@]}" ls
c "32.7 ... it goes on with the source's list (compact)" [ "$OUT" = compact ]
xt "32.7 ... an add works for this run" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
c "32.7 ... and the file is left as it is (not written)" grep -qx 'not json' "$X30/agent/meta.json"
"$C" "$K" kernel rm --kill "$I30" > /dev/null
c "32.8 a plain kernel keeps no list file (K ext ls is fixed: kernel)" [ ! -e "$K/ext/meta.json" ]
