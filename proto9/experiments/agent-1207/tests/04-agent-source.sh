# tests/04-agent-source.sh: run.sh section 4 (agent source v0.1.0-0.1.3); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 4. agent source v0.1.0-0.1.3"
newagent; P4=$P
waitfor '[ -S "$P4/.sock" ]' 200      # kernel exec does not wait for the .sock (a busy machine: round 15)
xt "4.0 kernel exec S starts one; src points back to S" 0 "^$S\$" "$C" "$P4" src
xt "4.1 S agent ask: one-shot answer" 0 '^echo: one shot$' "$C" "$S" agent ask one shot
xt "4.1 ... with S's tools" 0 '^tool results: 5$' "$C" "$S" agent ask 'use add {"a": 2, "b": 3}'
xt "4.1 ... with S's hooks (blockable before_tool in the folder)" 0 'blocked: deny-danger' "$C" "$S" agent ask 'use echo {"text": "danger"}'
c "4.1 ... nothing left running" [ -z "$(pgrep -f "$S/.exec agent ask")" ]
s0=$(date +%s%N); x "$C" "$S" agent ask -t 1 'slow 4 too slow'; MS=$(ms $s0)
t "4.1 S agent ask -t 1 (our own here): times out -> exit 124 and error: ; a one-shot cannot answer later" E124 'one-shot agent .* will not answer'
c "4.1 ... after about 1 s ($MS ms)" [ "$MS" -lt 2500 ]
c "4.1 ... the one-shot and its llm are gone" waitfor '[ -z "$(pgrep -f "$S/.exec agent ask|$ME/fake-llm")" ]' 60
xt "4.1 S agent ask -t 0 -> 2" E2 'more than 0' "$C" "$S" agent ask -t 0 x
xt "4.2 S agent llm" 0 '^\.\./\.\./\.\./fake-llm --model alice-1$' "$C" "$S" agent llm
xt "4.2 S agent system" 0 '^You are alice, a test agent\.$' "$C" "$S" agent system
xt "4.2 S agent tools ls" 0 "^add${TAB}Add two numbers\.\$" "$C" "$S" agent tools ls
c "4.2 ... two tools" [ "$(lines)" = 2 ]
xt "4.2 S agent tools get echo" 0 '"description": "Say the text back."' "$C" "$S" agent tools get echo
xt "4.2 S agent hook ls (events and counts)" 0 "^before_tool${TAB}1\$" "$C" "$S" agent hook ls
xt "4.2 S agent hook ls -a" 0 "^before_tool${TAB}deny-danger${TAB}blockable${TAB}" "$C" "$S" agent hook ls -a
xt "4.2 S agent hook before_tool ls" 0 "^deny-danger${TAB}blockable${TAB}" "$C" "$S" agent hook before_tool ls
xt "4.2 read-only: S agent system set -> 2" E2 'read-only' "$C" "$S" agent system set
xt "4.2 read-only: S agent tools add -> 2 (S/.aosm says shallow: the source answers before its tool named add, ours, round 15)" E2 'read-only' "$C" "$S" agent tools add "$ME/tools/fail"
# base 0.3.0 rule 4 with no .aosm: the same folder without it (its agent/ is S's): the tool named add is called first
SN=$W/src-noaosm; mkdir -p "$SN"; ln -s "$ME/agent-src" "$SN/.exec"; ln -s "$S/agent" "$SN/agent"
x "$C" "$SN" agent tools add "$ME/tools/fail"; c "4.2 base 0.3.0 rule 4: a source folder with no .aosm: S agent tools add -> the tool named add is called first (exit 1), not read-only" bash -c '[ "$0" = 1 ] && ! printf "%s" "$1" | grep -q read-only' "$RC" "$OUT"
xt "4.2 ... a file that is not callable is not called first (agent llm: the source answers)" 0 'fake-llm' "$C" "$SN" agent llm
mkdir -p "$W/src-empty"; ln -s "$ME/agent-src" "$W/src-empty/.exec"
x "$C" "$W/src-empty" agent llm; c "4.2 nothing there -> llm prints empty" [ "$RC" = 0 -a -z "$OUT" ]
x "$C" "$W/src-empty" agent system; c "4.2 ... system prints empty" [ "$RC" = 0 -a -z "$OUT" ]
x "$C" "$W/src-empty" agent tools ls; c "4.2 ... tools ls prints empty" [ "$RC" = 0 -a -z "$OUT" ]
x "$C" "$W/src-empty" agent hook ls; c "4.2 ... hook ls prints empty" [ "$RC" = 0 -a -z "$OUT" ]
xt "4.3 S/agent/system.md is the same text, read directly" 0 '^You are alice' cat "$S/agent/system.md"
xt "4.3 the running one starts with S's llm (path resolved from S/agent/)" 0 "^$ME/fake-llm --model alice-1\$" "$C" "$P4" agent llm
xt "4.3 ... and S's tools" 0 "^echo${TAB}" "$C" "$P4" agent tools ls
xt "4.3 ... and S's hooks" 0 "^before_tool${TAB}1\$" "$C" "$P4" agent hook ls
F=$W/src-f; mkdir -p "$F/agent"; ln -s "$ME/agent-src" "$F/.exec"; echo "$ME/fake-llm --model from-txt" > "$F/agent/llm.txt"
echo "from b" > "$F/agent/system.b"; echo "from a" > "$F/agent/system.a"
xt "4.3 find rule: other extensions, sorted (system.a before system.b)" 0 '^from a$' "$C" "$F" agent system
echo "from txt" > "$F/agent/system.txt"
xt "4.3 find rule: .txt before others" 0 '^from txt$' "$C" "$F" agent system
echo "from md" > "$F/agent/system.md"
xt "4.3 find rule: .md before .txt" 0 '^from md$' "$C" "$F" agent system
echo '{"not": "a role"}' > "$F/agent/system.json"
xt "4.3 find rule: .json before .md; not role-shaped -> plain text" 0 '^\{"not": "a role"\}$' "$C" "$F" agent system
echo '[{"role": "system", "text": "SYS from json"}, {"role": "user", "text": "seeded hello"}]' > "$F/agent/system.json"
xt "4.3 .json with role entries: role system -> the system text" 0 '^SYS from json$' "$C" "$F" agent system
newagent "$F"; PF=$P
xt "4.3 ... the other entries start the history (our reading)" 0 "^1${TAB}user${TAB}seeded hello\$" "$C" "$PF" agent history ls
echo '{"role": "system", "text": "one entry"}' > "$F/agent/system.json"
xt "4.3 .json with one entry" 0 '^one entry$' "$C" "$F" agent system
echo "exact" > "$F/agent/system"
xt "4.3 find rule: N itself first" 0 '^exact$' "$C" "$F" agent system
xt "4.3 llm is found by the same rule (llm.txt)" 0 'fake-llm --model from-txt$' "$C" "$F" agent llm
F2=$W/src-f2; mkdir -p "$F2/agent"; ln -s "$ME/agent-src" "$F2/.exec"; printf '{"lookup": "shallow"}\n' > "$F2/.aosm"; mkfifo "$F2/agent/system.in" "$F2/agent/system.out"
echo "plain sock-named" > "$F2/agent/system.sock"; ln -s "$K/.sock" "$F2/agent/llm.sock"
xt "4.3 find rule x .sock/.in/.out names (user-advice 12-07, part 69), F2/.aosm shallow: a plain system.sock is content; the FIFOs system.in/.out are not" 0 '^plain sock-named$' "$C" "$F2" agent system
x "$C" "$F2" agent llm; c "4.3 ... a real socket llm.sock is not content (skipped): llm prints empty" [ "$RC" = 0 -a -z "$OUT" ]
# base 0.3.0 rule 4 with no .aosm: the FIFOs and the real socket are called first (deep first)
rm "$F2/.aosm"
xt "4.3 base 0.3.0 rule 4: no .aosm: FIFOs system.in/.out are called first (nobody reads them) -> 126" E126 'cannot use' "$C" "$F2" agent system
xt "4.3 ... a real socket llm.sock is called first (here the kernel: unknown call) -> 2" E2 'unknown call' "$C" "$F2" agent llm
printf '{"lookup": "shallow"}\n' > "$F2/.aosm"
mkdir -p "$F/agent/hooks/received/notify" "$F/agent/hooks/done/blockable" "$F/agent/hooks/before_received/blockable"
ln -s "$W/h/log-ev" "$F/agent/hooks/received/notify/log-ev"; ln -s "$W/h/always-no" "$F/agent/hooks/done/blockable/always-no"
ln -s "$W/h/deny-word" "$F/agent/hooks/before_received/blockable/deny-word"
xt "4.3 hooks/<ev>/notify and blockable; blockable on a non-before_ event is skipped" 0 "^received${TAB}log-ev${TAB}notify" "$C" "$F" agent hook ls -a
c "4.3 ... (done/blockable not listed)" [ -z "$(printf '%s\n' "$OUT" | grep '^done')" ]
c "4.3 ... and no warning line in the output (only the 2 hooks)" [ "$(lines)" = 2 ]
"$F/.exec" agent hook ls -a > "$W/out4" 2> "$W/err4"
c "4.3 S agent hook ls succeeds with nothing on stderr" [ $? = 0 -a ! -s "$W/err4" -a -s "$W/out4" ]
newagent "$F"; PF=$P
xt "4.3 the running one puts the warning in status, line 2 on (first line still idle)" 0 '^warning: source hooks skipped: .*/done/blockable: only before_ events' "$C" "$PF" agent status
c "4.3 ... first line idle; the file agent/status says the same" [ "$(printf '%s\n' "$OUT" | head -1)" = idle -a "$(cat "$PF/agent/status")" = "$OUT" ]
: > "$W/hooklog"
xt "4.3 a folder blockable hook blocks in the running one" E 'deny-word' "$C" "$PF" agent say forbidden words
xt "4.3 a folder notify hook fires" 0 '^m' "$C" "$PF" agent say fine words
c "4.3 ... (received logged)" waitfor 'grep -q "\"received\".*fine words" "$W/hooklog"'

SD=$W/src-dup; mkdir -p "$SD/agent/tools" "$SD/agent/hooks/before_custom/notify"; ln -s "$ME/agent-src" "$SD/.exec"; echo "$ME/fake-llm" > "$SD/agent/llm"
ln -s "$ME/tools/echo" "$SD/agent/tools/b-echo"; ln -s "$ME/tools/echo" "$SD/agent/tools/a-echo"; ln -s "$ME/tools/add" "$SD/agent/tools/c-add"
ln -s "$W/h/log-ev" "$SD/agent/hooks/before_custom/notify/log-ev"
xt "4.3 tools/ with two tooldefs named echo: only the first in sorted order is taken (user-advice 12-07)" 0 "^echo${TAB}Say the text back\.\$" "$C" "$SD" agent tools ls
c "4.3 ... two tools (echo, add)" [ "$(lines)" = 2 ]
x "$C" "$SD" agent hook ls; c "4.3 a source hook on a before_ event that does not exist is skipped" [ -z "$OUT" ]
newagent "$SD"; PD=$P
xt "4.3 ... the running one: status says which echo was skipped and why" 0 "^warning: source tool skipped: $SD/agent/tools/b-echo: name \"echo\" already taken by $SD/agent/tools/a-echo" "$C" "$PD" agent status
c "4.3 ... and the skipped before_custom hooks" bash -c "printf '%s\n' \"\$0\" | grep -q '^warning: source hooks skipped: .*/before_custom: \"before_custom\" is not a built-in before_ event'" "$OUT"
xt "4.3 ... the model gets echo once" 0 '^tools=echo,add$' "$C" "$PD" agent ask show tools
"$C" "$PD" ctl stop >/dev/null
