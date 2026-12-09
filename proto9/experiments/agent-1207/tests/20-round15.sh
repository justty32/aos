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

# --- an llm that answers 3 (taken, no answer yet), then fails, then answers (agent rules 14, 30, 31: a parked round, retry
# while the llm fails, more words join it) ---
cat > "$W/llm20" <<EOF
#!/bin/sh
# llm20: an llm for section 20: exits 3 while $W/llm20.park is there, 1 while $W/llm20.fail is there, else is fake-llm
[ -e "$W/llm20.park" ] && { cat > /dev/null; echo "llm20: taken, no answer yet"; exit 3; }
[ -e "$W/llm20.fail" ] && { cat > /dev/null; echo "llm20: failing"; exit 1; }
exec "$ME/fake-llm"
EOF
chmod +x "$W/llm20"; touch "$W/llm20.park"
newagent; A20=$P; waitfor '[ -S "$A20/.sock" ]' 200
"$C" "$A20" agent llm set "$W/llm20" > /dev/null
x "$C" "$A20" agent ask --from /some/asker 'first part'; IA20=$(printf '%s\n' "$OUT" | tail -1)
t "20.7 agent rule 30: an llm that exits 3 -> the round is parked, ask ends with 3" T '^llm20: taken, no answer yet$'
rm "$W/llm20.park"; touch "$W/llm20.fail"
xt "20.7 ... ctl retry while the llm fails -> 0 (put back, not waited for)" 0 '' "$C" "$A20" agent ctl retry
waitfor '"$C" "$A20" agent status | grep -q "^waiting: $IA20"' 200
xt "20.7 agent rule 14: the llm failed: the round stopped, idle, its words wait (waiting: <id>)" 0 "^waiting: $IA20" "$C" "$A20" agent status
xt "20.7 ... say more: it goes with the stopped round" 0 '^m[0-9]+$' "$C" "$A20" agent say --from /some/asker 'second part'
IB20=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$A20" agent status | grep -q "^waiting: .*$IB20"' 200
c "20.7 ... (waiting: both ids; history keeps both, no answer)" bash -c '"$0" "$1" agent status | grep -q "^waiting: .*$2" && "$0" "$1" agent history ls -a | grep -q "first part" && ! "$0" "$1" agent history ls -a -j | tail -1 | grep -q assistant' "$C" "$A20" "$IA20"
rm "$W/llm20.fail"
xt "20.7 ... the llm answers again: ctl retry -> 0" 0 '' "$C" "$A20" agent ctl retry
xt "20.7 ... one answer for the whole round: listen <the second id>" 0 '^echo: first part \| second part$' "$C" "$A20" agent listen "$IB20"
xt "20.7 ... listen <the first id> too (agent rule 3)" 0 '^echo: first part \| second part$' "$C" "$A20" agent listen "$IA20"

# --- hole 173: words starting with -- in ask / say (round 16, hole 179: after "--", or one quoted argument) ---
# round 16, hole 179 (choice a) replaces hole 173's reading: words starting with -- go after "--" or in one quoted argument
xt "20.8 agent ask -- <words with --model in them> -> the words as they are (hole 173; since round 16 after --)" 0 '^echo: tell it to use --model haiku$' "$C" "$A20" agent ask -- tell it to use --model haiku
xt "20.8 ... flags before the words still count (-t 5)" 0 '^echo: -k is a word here$' "$C" "$A20" agent ask -t 5 -- -k is a word here
xt "20.8 ... a flag after the first word is a flag (hole 179; round 15 took it as words)" 0 '^echo: hi$' "$C" "$A20" agent ask hi -t 5
xt "20.8 ... say too, after --" 0 '^m[0-9]+$' "$C" "$A20" agent say -- note --queue is a word
SD20=$(printf '%s\n' "$OUT" | tail -1)
xt "20.8 ... (its answer)" 0 '^echo: note --queue is a word$' "$C" "$A20" agent listen "$SD20"
xt "20.8 ... aoscall adds --from when a --from is only in the words after -- (agent rule 36)" 0 '^echo: tell --from x$' env AOS_AGENT_SELF=/some/self "$C" "$A20" agent ask -- tell --from x
"$C" "$A20" agent history ls > "$W/h20.txt" 2>&1
c "20.8 ... (in the history: from /some/self, the words as they are)" grep -q "user (from /some/self)${TAB}tell --from x" "$W/h20.txt"

# --- eca 0.4.0 rule 6: while the screen is open, the llm path is blocked (no CLI started), non-0 not 3 ---
mkdir -p "$W/eca20/bin"
cat > "$W/eca20/bin/claude" <<'EOF'
#!/bin/sh
# claude: a stand-in for section 20 (no model): logs that it ran, answers "cli: <the prompt>"
echo ran >> "$(dirname "$0")/../ran.log"
prompt=$(cat); [ -z "$prompt" ] && for a; do prompt=$a; done
printf '%s' "$prompt" | python3 -c 'import json,sys; print(json.dumps({"type": "result", "is_error": False, "result": "cli: " + sys.stdin.read()}))'
EOF
cat > "$W/eca20/eca-llm" <<EOF
#!/bin/sh
# eca-llm with the stand-in claude on PATH (the kernel's PATH has none); named eca-llm so the agent is an eca
PATH="$W/eca20/bin:\$PATH" exec "$ME/eca-llm" "\$@"
EOF
chmod +x "$W/eca20/bin/claude" "$W/eca20/eca-llm"
newagent; E20=$P; waitfor '[ -S "$E20/.sock" ]' 200
"$C" "$E20" agent llm set "$W/eca20/eca-llm" claude --no-a2a > /dev/null     # round 17: eca-a2a is on by default; this part is the screen without it
xt "20.9 an eca (its llm is eca-llm claude, a stand-in claude): ask with no screen -> the CLI answers" 0 'cli: .*before the screen' "$C" "$E20" agent ask before the screen
SN20=aos-eca-$(printf '%s' "$E20" | sha1sum | cut -c1-10)
tmux -L "$SN20" new-session -d -s "$SN20" sleep 300      # the screen of eca rule 1 (same name, on its own server tmux -L <name>; under run.sh's TMUX_TMPDIR)
xt "20.9 ... peek status: screen open (the same tmux session name, its own server: the whole attach command)" 0 "^screen: open \\(tmux -L $SN20 attach -t $SN20\\)" "$C" "$E20" eca peek status
: > "$W/eca20/ran.log"
IN='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "hi"}]}' xt "20.9 eca 0.4.0 rule 6: eca-llm while the screen is open -> 1 (not 3), one English line, says the screen is open" E1 '^error: eca-llm: the eca screen is open' env AOS_AGENT_SELF="$E20" "$W/eca20/eca-llm" claude --no-a2a
c "20.9 ... (one line; no CLI started)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = 1 ] && [ ! -s "$1" ]' "$OUT" "$W/eca20/ran.log"
x "$C" "$E20" agent ask while the screen is open; IE20=$(printf '%s\n' "$OUT" | tail -1)
t "20.9 ... agent ask while it is open: one llm call that failed (agent rule 14: the round stops, 3)" T 'llm failed: .*the eca screen is open'
c "20.9 ... no CLI started" [ ! -s "$W/eca20/ran.log" ]
waitfor '"$C" "$E20" agent status | grep -q "^waiting: "' 200
xt "20.9 ... the words are kept (waiting: <id>)" 0 '^waiting: ' "$C" "$E20" agent status
LET20='{"id": 1, "from": "/some/sender", "to": "/elsewhere", "at": "2026-12-09T01:02:03Z", "status": "REQUEST", "title": "mail while the screen is open", "text": "body"}'
IN=$LET20 xt "20.9 ... mail still goes into the mailbox (put -> 0)" 0 '' "$C" "$E20" agent mail put
xt "20.9 ... (mail ls lists it)" 0 'mail while the screen is open' "$C" "$E20" agent mail ls
c "20.9 ... the new-mail notice (the source's notify hook says it) goes with the stopped round and is blocked too: waiting: 2 ids" waitfor '"$C" "$E20" agent status | grep -qE "^waiting: m[0-9]+ m[0-9]+ "' 200
tmux -L "$SN20" kill-session -t "=$SN20"
xt "20.9 ... screen closed: peek status says closed" 0 '^screen: closed$' "$C" "$E20" eca peek status
# round 16, hole 180 (choice a): the agent sees the screen go and runs the stopped round again by itself (no ctl retry)
xt "20.9 ... the CLI answers the stopped round by itself (hole 180): listen <id> -> the CLI's answer" 0 '^cli: ' "$C" "$E20" agent listen "$IE20"
c "20.9 ... (the CLI ran)" [ -s "$W/eca20/ran.log" ]
"$C" "$K" kernel rm --kill "$(basename "$E20")" > /dev/null

# --- llm kernel 0.3.2 rule 1: a relative path in S/llm/conf.json is from the folder of that file (hole 161) ---
LS20=$W/lk20; mkdir -p "$LS20/llm/keys" "$W/fl20"; ln -s "$ME/llm-kernel" "$LS20/.exec"; ln -s "$ME/fake-llm" "$W/fl20/fake-llm"
printf 'sk-rel-R15\n' > "$LS20/llm/keys/rel.key"; chmod 600 "$LS20/llm/keys/rel.key"
printf '{"models": [{"name": "rel", "about": "a relative llm and key", "llm": ["../../fl20/fake-llm", "--model", "rel-1"], "key_file": "keys/rel.key", "flags": []}]}\n' > "$LS20/llm/conf.json"
x "$C" "$K" kernel exec "$LS20"; L20=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ -S "$L20/.sock" ]' 200
xt "20.10 llm kernel 0.3.2 rule 1: the model with a relative llm and key_file is listed" 0 "^rel${TAB}a relative llm and key\$" "$C" "$L20" llm models
IN='{"system": "", "history": [{"role": "user", "text": "show args"}], "tools": [], "round": [{"id": "m1", "text": "show args"}]}' xt "20.10 ... llm call --model rel: the llm found from the folder of conf.json answers" 0 'args=--model rel-1' "$C" "$L20" llm call --model rel
"$C" "$K" kernel rm --kill "$(basename "$L20")" > /dev/null

# --- tooldef 0.3.0 rule 1: name 1-64 of A-Z a-z 0-9 _ -, description may be empty, stdout only, a plain file is no tool ---
td20() { printf '#!/bin/sh\nif [ "$1" = tooldef ]; then echo "noise on stderr" >&2; printf %%s %s; exit 0; fi\ncat > /dev/null; echo ran\n' "'$2'" > "$W/td20/$1"; chmod +x "$W/td20/$1"; }
mkdir -p "$W/td20"
td20 okname '{"name": "ok_name-1", "description": "", "inputSchema": {"type": "object"}}'
td20 badname '{"name": "bad name", "description": "x", "inputSchema": {"type": "object"}}'
td20 longname "{\"name\": \"$(printf 'a%.0s' $(seq 65))\", \"description\": \"x\", \"inputSchema\": {\"type\": \"object\"}}"
printf '{"name": "plain", "description": "x", "inputSchema": {"type": "object"}}\n' > "$W/td20/plain"
xt "20.11 tooldef 0.3.0 rule 1: tools add a tool whose description is empty and that writes on stderr too -> 0 (stdout only)" 0 '' "$C" "$A20" agent tools add "$W/td20/okname"
xt "20.11 ... it is listed" 0 "^ok_name-1${TAB}" "$C" "$A20" agent tools ls
xt "20.11 ... a name with a space -> non-0" E 'A-Z a-z 0-9' "$C" "$A20" agent tools add "$W/td20/badname"
xt "20.11 ... a name of 65 characters -> non-0" E 'A-Z a-z 0-9' "$C" "$A20" agent tools add "$W/td20/longname"
xt "20.11 ... a plain file that cannot be run is no tool -> non-0" E 'not executable' "$C" "$A20" agent tools add "$W/td20/plain"
"$C" "$K" kernel rm --kill "$(basename "$A20")" > /dev/null
