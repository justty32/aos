# tests/09-tools.sh: run.sh section 9 (tooldef v0.1.0 and running agent v0.1.4: tools); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 9. tooldef v0.1.0 and running agent v0.1.4: tools"
x "$CX" "$ME/tools/echo" tooldef; c "9.0 tooldef of a file: X tooldef prints JSON" python3 -c 'import json,sys; d=json.loads(sys.argv[1]); assert set(d)=={"name","description","inputSchema"}' "$OUT"
c "9.0 tooldef of a folder: X/tooldef.json" python3 -c 'import json,sys; assert json.load(open(sys.argv[1]))["name"]=="add"' "$ME/tools/add/tooldef.json"
IN='{"a": 1, "b": 2}' xt "9.0 a folder tool is called with JSON on stdin" 0 '^3$' "$CX" "$ME/tools/add"
IN='{"text": "yo"}' xt "9.0 a file tool too" 0 '^yo$' "$CX" "$ME/tools/echo"
newagent; P9=$P
xt "9.1 tools add <folder> -> its name" 0 '^sleep$' "$C" "$P9" agent tools add "$ME/tools/sleep"
xt "9.1 tools add <file>" 0 '^touch$' "$C" "$P9" agent tools add "$W/t/touch"
xt "9.1 name taken -> 1" E 'taken' "$C" "$P9" agent tools add "$ME/tools/echo"
xt "9.1 --name N" 0 '^echo2$' "$C" "$P9" agent tools add --name echo2 "$ME/tools/echo"
xt "9.1 not a tool (no JSON from 'X tooldef') -> 1" E 'not a tool' "$C" "$P9" agent tools add "$ME/tools/notool"
xt "9.1 a folder with tooldef.json but nothing to call -> 1" E 'not a tool' "$C" "$P9" agent tools add "$W/t/nodef"
xt "9.1 nothing there -> 1" E 'not a tool' "$C" "$P9" agent tools add "$W/t/none"
x sh -c "cd \"$ME\" && \"$C\" \"$P9\" agent tools add --name rel tools/fail"
t "9.1 a relative path -> error, English, says use an absolute path" E '"tools/fail" is a relative path; only absolute paths are taken here.*e\.g\. \$\(realpath tools/fail\)'
c "9.1 ... not added" bash -c '! "$0" "$1" agent tools ls | grep -q "^rel"' "$C" "$P9"
xt "9.1 a target with :// -> error: not a unix path (user-advice 12-07)" E '^error: agent tools add: "file:///x/y" is not a unix path' "$C" "$P9" agent tools add file:///x/y
xt "9.2 tools ls: name TAB description" 0 "^touch${TAB}first description\$" "$C" "$P9" agent tools ls
c "9.2 ... 5 tools (echo add sleep touch echo2)" [ "$(lines)" = 5 ]
echo "second description" > "$W/t/desc.txt"
xt "9.2 the path is kept, not a copy: a changed tooldef shows" 0 "^touch${TAB}second description\$" "$C" "$P9" agent tools ls
xt "9.2 tools get echo2 (name as registered)" 0 '"name": "echo2"' "$C" "$P9" agent tools get echo2
xt "9.2 tools get unknown -> 1" E 'no tool' "$C" "$P9" agent tools get nope
xt "9.2 tools rm echo2" 0 '' "$C" "$P9" agent tools rm echo2
xt "9.2 tools rm again -> 1" E 'no tool' "$C" "$P9" agent tools rm echo2
xt "9.3 the model calls a tool" 0 '^tool results: 42$' "$C" "$P9" agent ask 'use add {"a": 2, "b": 40}'
xt "9.4 schema: missing required -> error to the model" 0 'invalid arguments: \$: missing required "b"' "$C" "$P9" agent ask 'use add {"a": 2}'
xt "9.4 schema: additionalProperties false" 0 'unexpected "c"' "$C" "$P9" agent ask 'use add {"a": 1, "b": 2, "c": 3}'
xt "9.4 schema: type" 0 '\$\.a: expected number' "$C" "$P9" agent ask 'use add {"a": "x", "b": 1}'
xt "9.4 schema: enum" 0 '\$\.mode: must be one of' "$C" "$P9" agent ask 'use touch {"name": "m2", "mode": "z"}'
xt "9.4 schema: minLength" 0 'shorter than 1' "$C" "$P9" agent ask 'use touch {"name": ""}'
xt "9.4 schema: maximum" 0 'more than 30' "$C" "$P9" agent ask 'use sleep {"seconds": 99}'
c "9.4 ... and the tool was not run" [ ! -e "$W/t/m2" ]
xt "9.4 valid args -> run" 0 'made m1' "$C" "$P9" agent ask 'use touch {"name": "m1", "mode": "a"}'
c "9.4 ... it ran" [ -e "$W/t/m1" ]
xt "9.3 an unknown tool name -> error to the model" 0 'no tool named "ghost"' "$C" "$P9" agent ask 'use ghost {}'
xt "9.3 two calls in one reply" 0 '^tool results: 3 ; x$' "$C" "$P9" agent ask 'use add {"a": 1, "b": 2} use echo {"text": "x"}'
xt "9.5 tools add --desc TEXT" 0 '^sleep2$' "$C" "$P9" agent tools add --name sleep2 --desc Trusted "$ME/tools/sleep"
xt "9.5 ... tools ls shows it" 0 "^sleep2${TAB}Trusted\$" "$C" "$P9" agent tools ls
xt "9.5 ... tools get shows it" 0 '"description": "Trusted"' "$C" "$P9" agent tools get sleep2
xt "9.5 ... the model gets it" 0 '(^| \| )sleep2: Trusted( \||$)' "$C" "$P9" agent ask show descs
c "9.5 ... without --desc, the tooldef's own as is" bash -c "printf '%s\n' \"\$0\" | grep -qF '| sleep: Wait some seconds. |'" "$OUT"
IN='Do not trust its own words.' xt "9.5 --desc - reads it from stdin (our own)" 0 '^echo3$' "$C" "$P9" agent tools add --name echo3 --desc - "$ME/tools/echo"
xt "9.5 ... ls" 0 "^echo3${TAB}Do not trust its own words\.\$" "$C" "$P9" agent tools ls
# round 17 (base spec 0.4.0 call rule 3a): an argument with a blank goes over .sock as one (until round 16: 2, split)
xt "9.5 --desc 'two words' over .sock -> one argument (round 17, rule 3a)" 0 '^echo4$' "$C" "$P9" agent tools add --name echo4 --desc "two words" "$ME/tools/echo"
xt "9.5 ... ls" 0 "^echo4${TAB}two words\$" "$C" "$P9" agent tools ls
"$C" "$P9" agent tools rm echo4 > /dev/null
"$C" "$P9" agent tools rm sleep2; "$C" "$P9" agent tools add --name sleep2 "$ME/tools/sleep" >/dev/null
xt "9.5 rm and add again without --desc: back to the tooldef's" 0 "^sleep2${TAB}Wait some seconds\.\$" "$C" "$P9" agent tools ls
AB9=$P9
"$C" "$P9" agent tools add "$W/t/selfenv" >/dev/null
"$C" "$P9" agent hook tool add "$W/h/env-hook" >/dev/null; "$C" "$P9" agent hook before_tool add -b "$W/h/env-hook" >/dev/null; : > "$W/hookenv"
xt "9.6 a tool gets AOS_AGENT_SELF = the agent's root, absolute ($AB9)" 0 "^tool results: self=$AB9 " "$C" "$P9" agent ask 'use selfenv {}'
c "9.6 ... the old name AGENT_BODY is gone" bash -c "printf '%s\n' \"\$0\" | grep -q ' old=none '" "$OUT"
c "9.6 ... and the kernel's AOS_PROC_SELF does not reach the tool (the agent drops it)" bash -c "printf '%s\n' \"\$0\" | grep -q ' proc=none '" "$OUT"
c "9.6 ... nor AOS_HOOK_EVENT (that is for hooks)" bash -c "printf '%s\n' \"\$0\" | grep -q ' hook=none\$'" "$OUT"
xt "9.6 ... usable as a root" 0 '^(idle|busy)$' "$C" "$AB9" agent status
c "9.6 hooks do not get it, they get AOS_HOOK_EVENT = the event (blockable on before_tool, notify on tool)" waitfor '[ "$(sort "$W/hookenv" | tr "\n" "|")" = "self=none event=before_tool|self=none event=tool|" ]'
xt "9.6 the llm gets it too (擴充llm-self 第1條; before round 14 it did not)" 0 "^self=$AB9\$" "$C" "$P9" agent ask show self
"$C" "$P9" agent hook tool rm env-hook; "$C" "$P9" agent hook before_tool rm env-hook
SX=$W/src-x; mkdir -p "$SX/agent/tools"; ln -s "$ME/agent-src" "$SX/.exec"; echo "$ME/fake-llm" > "$SX/agent/llm"; ln -s "$W/t/selfenv" "$SX/agent/tools/selfenv"
x env AOS_AGENT_SELF=/some/other/agent AOS_HOOK_EVENT=some_event AOS_PROC_SELF=/some/proc "$CX" "$SX" agent ask 'use selfenv {}'
t "9.6 inherited ones are dropped (user-advice 12-07): a one-shot S agent ask run with someone's AOS_AGENT_SELF, AOS_HOOK_EVENT, AOS_PROC_SELF gives its tools none" 0 '^tool results: self=none old=none proc=none hook=none$'
"$C" "$P9" agent tools add "$W/t/touch" >/dev/null 2>&1; printf 'broken "quote' > "$W/t/desc.txt"
xt "9.7 a tooldef that breaks: the ask answer has no warning in it" 0 '^tools=add,echo,sleep,echo3,sleep2,selfenv$' "$C" "$P9" agent ask show tools
c "9.7 ... (one line)" [ "$(lines)" = 1 ]
xt "9.7 ... the warning is in status, line 2 on" 0 '^warning: tool "touch" left out of the model call' "$C" "$P9" agent status
echo "first description" > "$W/t/desc.txt"
newagent; PT=$P
xt "9.8 a tool over .sock (a socket file): tools add reads its tooldef through the socket" 0 '^sk_tool_ok$' "$C" "$PT" agent tools add "$(sockprog "$W/sk/tool-ok.sock")"
for m in tool-fail tool-errok notrailer; do "$C" "$PT" agent tools add "$(sockprog "$W/sk/$m.sock")" >/dev/null; done
xt "9.8 ... called: trailer 0 -> ok (tooldef v0.1.0 #2 over .sock: the exit code comes back)" 0 '^tool results: sock tool got \{\}$' "$C" "$PT" agent ask 'use sk_tool_ok {}'
xt "9.8 trailer 1 -> failed; the result still goes to the model" 0 '^tool results: error \(exit 1\): nope$' "$C" "$PT" agent ask 'use sk_tool_fail {}'
xt "9.8 'error: ...' on line 1 with trailer 0 -> ok (no first-line rule any more)" 0 '^tool results: error: file not found \(said with exit 0\)$' "$C" "$PT" agent ask 'use sk_tool_errok {}'
xt "9.8 no trailer -> failed (exit 125), the note in the result" 0 '^tool results: error \(exit 125\): half a reply$' "$C" "$PT" agent ask 'use sk_notrailer {}'
c "9.8 ... (the aos note is on the shell's stderr: not given to the model, hole 181)" bash -c '! printf "%s\n" "$0" | grep -q "ended without its closing"' "$OUT"
x "$C" "$PT" agent history ls -a
c "9.8 ... history: sk_tool_ok ok, sk_tool_fail failed, sk_tool_errok ok, sk_notrailer failed" [ "$(printf '%s\n' "$OUT" | grep -o "${TAB}tool${TAB}.*" | cut -f3 | tr '\n' '|')" = "sk_tool_ok: ok|sk_tool_fail: failed|sk_tool_errok: ok|sk_notrailer: failed|" ]
"$C" "$PT" ctl stop >/dev/null
