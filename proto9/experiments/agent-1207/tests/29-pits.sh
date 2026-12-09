# tests/29-pits.sh: run.sh section 29 (12-09, user paragraph 297, line p9-kernlib-split-1209): three pits a first-time user fell into -- a proc that ended leaves no X/state (nor X/agent/status) saying it is still there, so "X state" is not answered (127); a tool or hook link to nothing in a source folder is warned about (S commands on stderr, the running agent in its status and log); aoscall on a file with the execute bit that is no program says one line, no traceback. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 29. pits: a stopped proc's state, broken links in a source, a text file with the execute bit"

# --- an ended proc's state ---
newagent; X29=$P; waitfor '[ -S "$X29/.sock" ]' 200
xt "29.1 (running: X state -> running)" 0 '^running$' "$C" "$X29" state
xt "29.1 X ctl stop -> 0" 0 '' "$C" "$X29" ctl stop
c "29.1 ... it ends; X/state and X/agent/status are gone" waitfor '[ ! -e "$X29/state" ] && [ ! -e "$X29/agent/status" ] && [ -z "$(procof "$X29")" ]' 200
xt "29.1 ... X state -> 127 (nothing answers: not an old 'stopping')" 127 '' "$C" "$X29" state
xt "29.1 ... X agent status -> 127 too" 127 '' "$C" "$X29" agent status
xt "29.1 ... kernel ls -l still keeps it, stopped (that is where to look)" 0 "^$ID${TAB}stopped${TAB}" "$C" "$K" kernel ls -l
xt "29.2 kernel start -> 0; X state -> running again" 0 '' "$C" "$K" kernel start "$ID"
c "29.2 ... (running)" waitfor '[ "$("$C" "$X29" state 2>/dev/null)" = running ]' 200
P29=$(procof "$X29"); kill -9 $P29
c "29.2 kill -9 of the agent: the kernel takes its X/state away with its .sock (no stale 'running')" waitfor '[ ! -e "$X29/state" ] && [ ! -e "$X29/.sock" ]' 200
xt "29.2 ... X state -> 127" 127 '' "$C" "$X29" state
"$C" "$K" kernel rm --kill "$ID" > /dev/null
K29=$W/K29; "$ME/kernel" "$K29" > /dev/null 2>&1 & K29P=$!; BG+=("$K29P"); waitfor '[ -S "$K29/.sock" ]' 200
xt "29.3 a top kernel: K ctl stop -> 0" 0 '' "$C" "$K29" ctl stop
c "29.3 ... it ends, K/state gone" waitfor "gone $K29P && [ ! -e '$K29/state' ]" 200
xt "29.3 ... K state -> 127" 127 '' "$C" "$K29" state

# --- links to nothing in a source folder ---
S29=$W/s29; mkdir -p "$S29/agent/tools" "$S29/agent/hooks/done/notify"
ln -s "$ME/agent-src" "$S29/.exec"; echo "$ME/fake-llm --model s29" > "$S29/agent/llm"
ln -s "$ME/tools/echo" "$S29/agent/tools/echo"; ln -s "$W/nowhere/tool" "$S29/agent/tools/gone"
ln -s "$W/nowhere/hook" "$S29/agent/hooks/done/notify/gonehook"
x "$S29/.exec" agent tools ls
t "29.4 S agent tools ls: the good tool listed" 0 "^echo${TAB}"
c "29.4 ... and one warning line for the tool link to nothing (stderr)" has "warning: source tool skipped: $S29/agent/tools/gone: a link to nothing ($W/nowhere/tool)"
x "$S29/.exec" agent hook ls -a
c "29.4 S agent hook ls -a: a warning for the hook link to nothing (it stays listed)" eval 'has "warning: source hook $S29/agent/hooks/done/notify/gonehook: a link to nothing ($W/nowhere/hook); it is kept and fails when called" && printf "%s\n" "$OUT" | grep -q "^done${TAB}gonehook${TAB}notify${TAB}"'
xt "29.4 S agent ask: answers, with the warnings on stderr" 0 '^warning: source tool skipped: .*: a link to nothing' "$S29/.exec" agent ask hi
x "$C" "$K" kernel exec "$S29"; I29=$(printf '%s\n' "$OUT" | tail -1); X29=$K/kernel/procs/$I29
t "29.5 kernel exec of that source -> 0 (it starts all the same)" 0 ''
waitfor '[ -S "$X29/.sock" ]' 200
xt "29.5 ... X agent status: a warning line for each" 0 "^warning: source tool skipped: $S29/agent/tools/gone: a link to nothing" "$C" "$X29" agent status
c "29.5 ... (the hook one too)" has "warning: source hook $S29/agent/hooks/done/notify/gonehook: a link to nothing ($W/nowhere/hook); it is kept and fails when called"
c "29.5 ... X/log has them from the start" eval 'grep -q "agent: warning: source tool skipped: .*gone: a link to nothing" "$X29/log" && grep -q "agent: warning: source hook .*gonehook: a link to nothing" "$X29/log"'
"$C" "$K" kernel rm --kill "$I29" > /dev/null

# --- aoscall on a text file with the execute bit ---
printf 'just text\n' > "$W/text29"; chmod +x "$W/text29"
xt "29.6 aoscall <a text file with the execute bit> -> 126, one line in English" 126 "^error: aoscall: cannot run $W/text29: Exec format error" "$C" "$W/text29"
c "29.6 ... no Python traceback, one line" eval '! printf "%s\n" "$OUT" | grep -q Traceback && [ "$(lines)" = 1 ]'
