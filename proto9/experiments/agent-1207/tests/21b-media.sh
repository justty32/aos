# tests/21b-media.sh: the part of run.sh section 21 for pictures (12-11, line p9-media-impl-1211 step 5: eca rule 5, eca-a2a rule 8, llm interface rule 8): eca-llm hands the paths of a round's pictures to Claude Code -- on -p and into the open screen -- with the stand-in claude, the kernel K21 and the agent X21E of tests/21-round16.sh; sourced from the end of it (not by run.sh). Not a script of its own.
# --- step 5 of p9-media-impl-1211 (eca rule 5, eca-a2a rule 8): pictures are given to the CLI as paths after the sentence ---
P21=$W/pic21; mkdir -p "$P21"
for n in red blue; do printf '\x89PNG\r\n\x1a\nstand-in %s' "$n" > "$P21/$n.png"; done
R21=$P21/red.png; B21=$P21/blue.png; MD21=$X21E/agent/media
IMG21='"type": "image", "mime": "image/png"'
rd21() { printf '%s' "$(cat "$E21/last-stdin")"; }
same21() { python3 -c 'import sys; sys.exit(0 if open(sys.argv[1]).read() == sys.argv[2] else 1)' "$E21/last-stdin" "$1"; }
printf '#!/bin/sh\nAOS_AGENT_SELF="%s" PATH="%s/bin:$PATH" exec "%s/eca-llm" "$@"\n' "$X21E" "$E21" "$ME" > "$E21/ec21"; chmod +x "$E21/ec21"; ec21=$E21/ec21     # eca-llm called as the llm of the agent, with the stand-in claude on PATH
lastpic21() { "$C" "$X21E" agent history ls -a -j | python3 -c 'import json,sys; print([m for m in (json.loads(l) for l in sys.stdin) if m.get("media")][-1]["media"][0]["path"])'; }
READ21='[aos] Read each image file above with your file tool before you answer.'
xt "21.14 (an eca with eca-a2a, the screen not open)" 0 '' "$C" "$X21E" agent llm set "$ME/eca-llm" claude --a2a-wait 2
xt "21.14 a round without pictures: -p as always" 0 '^cli -p: plain words$' "$C" "$X21E" agent ask plain words
c "21.14 ... the prompt on stdin is the words as they are; no --add-dir in the argv" bash -c 'printf "%s" "$(cat "$0/last-stdin")" | grep -qx "plain words" && ! tail -1 "$0/ran-argv.log" | grep -q add-dir' "$E21"
tail -1 "$E21/ran-argv.log" > "$E21/argv-plain.json"
xt "21.14 ask --image: the CLI -p got the words, then one line a picture, then the request" 0 '^cli -p: 這張圖是什麼顏色$' "$C" "$X21E" agent ask --image "$R21" 這張圖是什麼顏色
PR21=$(lastpic21)
printf -v EXP '這張圖是什麼顏色\n[aos image 1/1] %s (image/png, "red.png")\n%s' "$PR21" "$READ21"
c "21.14 ... stdin is exactly that (the path is the agent's own copy in X/agent/media)" same21 "$EXP"
c "21.14 ... the copy is in $MD21" bash -c '[ "$(dirname "$0")" = "$1" ]' "$PR21" "$MD21"
c "21.14 ... argv: --add-dir <X/agent/media> after the CLI's flags; without those two the argv is the one of the round without pictures" python3 -c '
import json,sys
a=json.loads(open(sys.argv[1]).read().splitlines()[-1]); p=json.loads(open(sys.argv[2]).read())
i=a.index("--add-dir"); assert a[i+1] == sys.argv[3] and a[i+2].startswith("--")
del a[i:i+2]; sys.exit(0 if a == p else 1)' "$E21/ran-argv.log" "$E21/argv-plain.json" "$MD21"
# the llm line of the shipped eca-claude carries --dangerously-skip-permissions: the argv keeps it and still has --add-dir
# (whether the real CLI then reads the picture is not checked here: no real claude in run.sh)
xt "21.14b llm line with --dangerously-skip-permissions" 0 '' "$C" "$X21E" agent llm set "$ME/eca-llm" claude --a2a-wait 2 --dangerously-skip-permissions
xt "21.14b ask --image -> 0" 0 '^cli -p: 什麼顏色$' "$C" "$X21E" agent ask --image "$R21" 什麼顏色
c "21.14b ... argv: the flag kept, then --add-dir <X/agent/media> with a flag after it" python3 -c '
import json,sys
a=json.loads(open(sys.argv[1]).read().splitlines()[-1])
i=a.index("--add-dir"); sys.exit(0 if "--dangerously-skip-permissions" in a[:i] and a[i+1] == sys.argv[2] and a[i+2].startswith("--") else 1)' "$E21/ran-argv.log" "$MD21"
xt "21.14b (the llm line back)" 0 '' "$C" "$X21E" agent llm set "$ME/eca-llm" claude --a2a-wait 2
N0=$(grep -c . "$E21/ran.log")
# two sentences in one round: the first from alice with two pictures, the second words only
HX='"history": [{"role": "user", "text": "q1", "from": "alice", "media": [{'"$IMG21"', "path": "'"$R21"'", "name": "red.png"}, {'"$IMG21"', "path": "'"$B21"'", "name": "b.png"}]}, {"role": "user", "text": "q2"}]'
RX='"round": [{"id": "m1", "text": "q1", "from": "alice", "media": [{'"$IMG21"', "path": "'"$R21"'", "name": "red.png"}, {'"$IMG21"', "path": "'"$B21"'", "name": "b.png"}]}, {"id": "m2", "text": "q2"}]'
IN='{"system": "", '"$HX"', "tools": [], '"$RX"'}' xt "21.15 a round of two sentences (one with two pictures) -> 0" 0 '"text": "cli -p: ' "$ec21" claude
printf -v EXP '[from alice] q1\n[aos image 1/2] %s (image/png, "red.png")\n[aos image 2/2] %s (image/png, "b.png")\n%s\n\nq2' "$R21" "$B21" "$READ21"
c "21.15 ... the blocks: a sentence is followed at once by its lines, sentences are a blank line apart" same21 "$EXP"
c "21.15 ... argv: --add-dir with the folder once (both pictures are in it)" bash -c 'tail -1 "$0/ran-argv.log" | python3 -c "import json,sys; a=json.loads(sys.stdin.read()); i=a.index(\"--add-dir\"); sys.exit(0 if a[i+1] == sys.argv[1] and a[i+2].startswith(\"--\") else 1)" "$1"' "$E21" "$P21"
IN='{"system": "", "history": [{"role": "user", "text": "", "media": [{'"$IMG21"', "path": "'"$R21"'"}]}], "tools": [], "round": [{"id": "m1", "text": "", "media": [{'"$IMG21"', "path": "'"$R21"'"}]}]}' xt "21.15 only a picture, no words, no from -> 0 (not nothing to say)" 0 '"text": "cli -p: ' "$ec21" claude
printf -v EXP '[aos image 1/1] %s (image/png)\n%s' "$R21" "$READ21"
c "21.15 ... it starts with the picture line (no name: just the mime)" same21 "$EXP"
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "", "from": "alice", "media": [{'"$IMG21"', "path": "'"$R21"'", "name": "r\"x.png"}]}]}' xt "21.15 only a picture, with a from -> 0" 0 '"text": "cli -p: ' "$ec21" claude
printf -v EXP '[from alice]\n[aos image 1/1] %s (image/png, "r\\"x.png")\n%s' "$R21" "$READ21"
c "21.15 ... the first line is only [from alice]; the name is JSON-quoted" same21 "$EXP"
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "  "}]}' xt "21.15 no words and no picture -> 2, nothing to say" E2 'nothing to say' "$ec21" claude
IN='{"system": "", "history": [{"role": "user", "text": "old", "media": [{'"$IMG21"', "path": "'"$B21"'"}]}, {"role": "assistant", "text": "a"}, {"role": "user", "text": "new", "media": [{'"$IMG21"', "path": "'"$R21"'", "name": "red.png"}]}], "tools": []}' xt "21.15 ... no round: only the tail after the last assistant line" 0 '"text": "cli -p: ' "$ec21" claude
printf -v EXP 'new\n[aos image 1/1] %s (image/png, "red.png")\n%s' "$R21" "$READ21"
c "21.15 ... (the older picture is not given again)" same21 "$EXP"

# --- the pictures are checked first: a file that is not there -> 2, the CLI not started ---
N0=$(grep -c . "$E21/ran.log"); ln -sf "$P21/none.png" "$P21/dangling.png"; mkdir -p "$P21/adir"
HG='"history": [{"role": "user", "text": "x", "media": [{'"$IMG21"', "path": "%s", "name": "gone.png"}]}, {"role": "user", "text": "y"}, {"role": "user", "text": "z", "media": [{'"$IMG21"', "path": "%s", "name": "gone.png"}]}]'
RG='"round": [{"id": "m1", "text": "z", "media": [{'"$IMG21"', "path": "%s", "name": "gone.png"}]}]'
for want in "$P21/none.png|No such file or directory" "$P21/adir|not a regular file" "gone.png|not an absolute path"; do
  pth=${want%%|*}; why=${want#*|}
  IN="{\"system\": \"\", $(printf "$HG" "$pth" "$pth"), \"tools\": [], $(printf "$RG" "$pth")}" xt "21.16 a picture that cannot be handed over ($why) -> 2, the last user entry with it is named" E2 "^error: eca-llm: cannot hand over an image \(history entry 3: image/png \"gone.png\"\): .*$why\$" "$ec21" claude
done
c "21.16 ... the CLI was not started" [ "$(grep -c . "$E21/ran.log")" = "$N0" ]
c "21.16 ... the message does not have 'the eca screen' (a round stopped by it would run again when the screen goes)" bash -c '! printf "%s" "$0" | grep -q "the eca screen"' "$OUT"
PIN21='{"system": "", "history": [{"role": "user", "text": "x", "media": [{'"$IMG21"', "path": "'"$R21"'", "name": "red.png"}]}], "tools": [], "round": [{"id": "m1", "text": "x", "media": [{'"$IMG21"', "path": "'"$R21"'", "name": "red.png"}]}]}'
IN="$PIN21" xt "21.16 codex with a picture -> 2, even before it is looked for" E2 '^error: eca-llm: codex does not take images yet \(history entry 1: image/png "red.png"\)$' "$ec21" codex
IN="$PIN21" xt "21.16 pi too" E2 '^error: eca-llm: pi does not take images yet \(history entry 1: image/png "red.png"\)$' "$ec21" pi

# --- Claude Code says it was not let read a picture of this round (permission_denials) ---
printf '[{"tool_name": "Read", "tool_use_id": "t1", "tool_input": {"file_path": "%s"}}]\n' "$R21" > "$E21/denials"
IN="$PIN21" xt "21.17 the JSON has permission_denials with a Read of this round's picture -> 1 (not 2)" E1 '^error: eca-llm: claude was not allowed to read an image \(history entry 1\)$' "$ec21" claude
printf '[{"tool_name": "Read", "tool_input": {"file_path": "/etc/other"}}, {"tool_name": "Bash", "tool_input": {"file_path": "%s"}}]\n' "$R21" > "$E21/denials"
IN="$PIN21" xt "21.17 ... a refusal of another file, or of another tool: not ours -> 0" 0 '"text": "cli -p: ' "$ec21" claude
rm -f "$E21/denials"

# --- the screen open: the pictures go in the message too (eca-a2a rule 8); argv lets Read the media folder ---
mode21 normal
xt "21.18 eca open (eca-a2a on)" 0 '' "$C" "$X21E" eca open
N0=$(grep -c . "$E21/ran.log")
c "21.18 ... the screen's claude got --allowedTools Read(/<X/agent/media>/**) and no --add-dir (the folder is made)" waitfor 'grep -qF -- "--allowedTools Read(/$MD21/**) --" "$E21/screen-argv.log" && ! grep -q -- "--add-dir" "$E21/screen-argv.log" && [ -d "$MD21" ]' 200
waitfor 'tail -1 "$EV21" | grep -q "\"ev\": \"start\""' 200
HX='"history": [{"role": "user", "text": "look", "from": "alice", "media": [{'"$IMG21"', "path": "'"$R21"'", "name": "red.png"}]}, {"role": "user", "text": "", "media": [{'"$IMG21"', "path": "'"$B21"'", "name": "b.png"}]}]'
RX='"round": [{"id": "m1", "text": "look", "from": "alice", "media": [{'"$IMG21"', "path": "'"$R21"'", "name": "red.png"}]}, {"id": "m2", "text": "", "media": [{'"$IMG21"', "path": "'"$B21"'", "name": "b.png"}]}]'
IN='{"system": "", '"$HX"', "tools": [], '"$RX"'}' xt "21.18 a round with a picture each, the second one only a picture -> 0, put in" 0 '"text": "cli: ' "$ec21" claude --a2a-wait 2
c "21.18 ... two messages: the sender alice, then aos-notify; the words (no [from ..]) then the picture lines" python3 -c '
import json,sys
L=[json.loads(l) for l in open(sys.argv[1])][-2:]; r,b,rd=sys.argv[2:5]
ok = L[0] == ["alice", "look\n[aos image 1/1] %s (image/png, \"red.png\")\n%s" % (r, rd)] and L[1] == ["aos-notify", "[aos image 1/1] %s (image/png, \"b.png\")\n%s" % (b, rd)]
sys.exit(0 if ok else 1)' "$E21/gotj.log" "$R21" "$B21" "$READ21"
c "21.18 ... (no claude -p ran for it)" [ "$(grep -c . "$E21/ran.log")" = "$N0" ]
G=$(grep -c . "$E21/gotj.log")
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "/compact now", "media": [{'"$IMG21"', "path": "'"$R21"'"}]}]}' xt "21.18 a sentence starting with / that has a picture: blocked as before -> 1" E1 'starts with "/" \(eca-a2a rule 8' "$ec21" claude
c "21.18 ... nothing was put in" [ "$(grep -c . "$E21/gotj.log")" = "$G" ]
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "now", "media": [{'"$IMG21"', "path": "'"$P21"'/none.png"}]}]}' xt "21.18 a picture that is gone, the screen open -> 2 (checked before the screen), nothing put in" E2 'cannot hand over an image .*No such file' "$ec21" claude
c "21.18 ... nothing was put in" [ "$(grep -c . "$E21/gotj.log")" = "$G" ]
xt "21.18 through the agent: ask --image while the screen is open -> the answer of the screen's CLI" 0 '^cli: aos-notify: ' "$C" "$X21E" agent ask --image "$B21" see it
c "21.18 ... the inbox got the words and a line for the agent's own copy" bash -c 'tail -1 "$0/gotj.log" | grep -q "see it\\\\n\[aos image 1/1\] .*/agent/media/.*(image/png, \\\\\"blue.png\\\\\")"' "$E21"

# --- a picture that cannot be read by the time the round runs: the round stops, and eca close does not run it again ---
xt "21.19 (a failing llm for one round; the screen is open)" 0 '' "$C" "$X21E" agent llm set "$E21/fail/eca-llm" claude
x "$C" "$X21E" agent ask --image "$R21" lost copy; I19=$(printf '%s\n' "$OUT" | tail -1)
t "21.19 ask --image -> 3 (the failing llm)" T 'failing on purpose'
PL19=$(lastpic21)
NL19=$("$C" "$X21E" agent history ls -a | tail -1 | cut -f1)
c "21.19 (the copy is there and is entry $NL19 of the history)" [ -f "$PL19" ]
rm -f "$PL19"
xt "21.19 (llm back to eca-llm)" 0 '' "$C" "$X21E" agent llm set "$ME/eca-llm" claude --a2a-wait 2
G=$(grep -c . "$E21/gotj.log"); N0=$(grep -c . "$E21/ran.log")
xt "21.19 ctl retry" 0 '' "$C" "$X21E" agent ctl retry
c "21.19 ... the round fails: the status has the English line with the history entry (the number history ls shows) and why" waitfor '{ "$C" "$X21E" agent status; "$C" "$X21E" agent history ls -a; } | grep -q "cannot hand over an image (history entry '"$NL19"': image/png \"red.png\"): .*No such file"' 200
xt "21.19 ... eca close -> 0" 0 '' "$C" "$X21E" eca close
sleep 1.5
xt "21.19 ... the round was not run again by it (still waiting)" 0 '^waiting: ' "$C" "$X21E" agent status
c "21.19 ... nothing put in, no claude -p ran" [ "$(grep -c . "$E21/gotj.log")" = "$G" ] && [ "$(grep -c . "$E21/ran.log")" = "$N0" ]
xt "21.19 ... (agent ctl cancel)" 0 '' "$C" "$X21E" agent ctl cancel

# --- the screen open and eca-a2a off: blocked (1); after eca close the round runs again and -p gets the picture lines ---
xt "21.20 (--no-a2a)" 0 '' "$C" "$X21E" agent llm set "$ME/eca-llm" claude --no-a2a
xt "21.20 ... eca open" 0 '' "$C" "$X21E" eca open
x "$C" "$X21E" agent ask --image "$B21" no inbox pictures; I20=$(printf '%s\n' "$OUT" | tail -1)
t "21.20 ask --image, the screen open, no eca-a2a -> 3, the same blocked line as ever" T 'the eca screen is open .*runs again by itself'
xt "21.20 eca close -> 0" 0 '' "$C" "$X21E" eca close
xt "21.20 ... the round runs by itself on the llm path: the answer has the words" 0 '^cli -p: no inbox pictures$' "$C" "$X21E" agent listen "$I20"
c "21.20 ... -p got the picture line and --add-dir" bash -c 'grep -q "^\[aos image 1/1\] .*/agent/media/.* (image/png, \"blue.png\")$" "$0/last-stdin" && tail -1 "$0/ran-argv.log" | grep -q -- "--add-dir"' "$E21"
