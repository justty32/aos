# tests/20-round15.sh: run.sh section 20 (round 15: base spec 0.3.0 call rule 4, the lookup is deep first by default) -- a running agent grows a domain in its own folder (X/llm/call), an executable put in place of X/agent/status answers, a process killed hard with its .sock left is "cannot connect" (not its old file); sourced by run.sh in order (the kernel $K, newagent). Not a script of its own.
echo; echo "# 20. round 15: the lookup is deep first (base spec 0.3.0 call rule 4)"

# --- a running agent X grows X/llm/call in its own folder (user 12-09 paragraphs 246, 247, 252) ---
newagent; X20=$P; I20=$ID
waitfor '[ -S "$X20/.sock" ] && [ -S "$X20/agent/.sock" ]' 200
xt "20.1 before: X llm call hi goes to X's process, which does not know llm -> 2" 2 'unknown call' "$C" "$X20" llm call hi
mkdir -p "$X20/llm"
printf '#!/bin/sh\n# call: grown in a running agent'"'"'s own folder (base spec 0.3.0 rule 4): prints what it got and where it runs\necho "llm/call got: $*"\n' > "$X20/llm/call"
chmod +x "$X20/llm/call"
xt "20.1 X adds X/llm/call (an executable) to its own folder: X llm call hi -> X/llm/call answers (deep first)" 0 '^llm/call got: hi$' "$C" "$X20" llm call hi
xt "20.1 ... X/llm call hi -> the same" 0 '^llm/call got: hi$' "$C" "$X20/llm" call hi
xt "20.1 ... X/llm/call hi -> the same" 0 '^llm/call got: hi$' "$C" "$X20/llm/call" hi
xt "20.1 ... X's own calls still go to its process: X agent status -> idle (X/agent/status is a plain file, it counts last)" 0 '^idle$' "$C" "$X20" agent status
xt "20.1 ... X state -> running (X/.sock answers; X/state counts last)" 0 '^running$' "$C" "$X20" state
xt "20.1 ... X log -> X's process answers (proc rule 16; X/log counts last)" 0 "agent: up" "$C" "$X20" log
xt "20.2 X stopped (kernel kill): X llm call hi still runs X/llm/call (in the caller's process)" 0 '' "$C" "$K" kernel kill "$I20"
xt "20.2 ... X llm call hi -> llm/call got: hi" 0 '^llm/call got: hi$' "$C" "$X20" llm call hi
xt "20.2 ... X state -> the readable file X/state (nothing callable on the way; X/.sock was taken away)" 0 '^stopping$|^running$' "$C" "$X20" state
xt "20.3 X started again (kernel start): X/llm/call is still there" 0 '' "$C" "$K" kernel start "$I20"
waitfor '[ -S "$X20/.sock" ] && [ -S "$X20/agent/.sock" ]' 200
xt "20.3 ... X llm call hi -> llm/call got: hi" 0 '^llm/call got: hi$' "$C" "$X20" llm call hi
xt "20.3 ... X agent status -> idle (its process)" 0 '^idle$' "$C" "$X20" agent status
# an executable in place of X/agent/status: it answers X agent status (rule 4: who can write the folder can replace a sub-command)
mv "$X20/agent/status" "$W/status20.keep"
printf '#!/bin/sh\necho "replaced status: $*"\n' > "$X20/agent/status"; chmod +x "$X20/agent/status"
xt "20.4 X/agent/status replaced by an executable: X agent status -> it answers, not the agent (base spec 0.3.0 rule 4, .exec nothing apart)" 0 '^replaced status: $' "$C" "$X20" agent status
xt "20.4 ... X/agent status -> it too" 0 '^replaced status: $' "$C" "$X20/agent" status
xt "20.4 ... X agent status -j -> it gets -j" 0 '^replaced status: -j$' "$C" "$X20" agent status -j
rm -f "$X20/agent/status"; mv "$W/status20.keep" "$X20/agent/status"
xt "20.4 ... put back as the plain file: X agent status -> the agent again" 0 '^idle$' "$C" "$X20" agent status
xt "20.4 ... (stop X: rm --kill)" 0 '' "$C" "$K" kernel rm --kill "$I20"

# --- a kernel and its agent killed hard (SIGKILL, no one takes the .sock away): "cannot connect", not the old file ---
K20=$W/K20
"$ME/kernel" "$K20" > "$W/kernel20.log" 2>&1 & K20P=$!; BG+=("$K20P")
waitfor '[ -S "$K20/.sock" ]' 200
x "$C" "$K20" kernel exec "$S"; X21=$K20/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ -S "$X21/.sock" ] && [ -S "$X21/agent/.sock" ]' 200
XP21=$(procof "$X21")
c "20.5 a second kernel K20 and its agent X21 are up (the agent's pid is known)" [ -n "$XP21" ]
kill -9 "$K20P" $XP21 2>/dev/null
allgone() { local p; for p; do gone "$p" || return 1; done; }
waitfor 'allgone "$K20P" $XP21' 200
c "20.5 ... K20 and X21 killed with SIGKILL; their .sock files are left (no one took them away)" [ -S "$X21/.sock" -a -S "$X21/agent/.sock" -a "$(first "$X21/state")" = running ]
xt "20.5 ... X21 state -> 126 cannot connect (X21/.sock is callable, so X21/state is not printed: a plain file counts last)" E126 'connect' "$C" "$X21" state
xt "20.5 ... X21 agent status -> 126 cannot connect (X21/agent/.sock), not the old 'idle'" E126 'connect' "$C" "$X21" agent status
xt "20.5 ... K20 kernel ls -> 126 too" E126 'connect' "$C" "$K20" kernel ls
rm -f "$X21/.sock" "$X21/agent/.sock" "$X21"/kernel/*.sock "$X21/kernel/.sock" "$K20/.sock" "$K20"/kernel/*.sock "$K20/kernel/.sock"
xt "20.5 ... with the .sock files taken away by hand: X21 state prints the file (what the proc wrote last)" 0 '^running$' "$C" "$X21" state
