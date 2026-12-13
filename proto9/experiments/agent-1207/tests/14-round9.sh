# tests/14-round9.sh: run.sh section 14 (round 9 (user-advice 12-07, parts 99-115): kernel v0.1.3-0.1.5, proc v0.1.2, agent v0.1.8-0.1.11, layout-check); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 14. round 9 (user-advice 12-07, parts 99-115): kernel v0.1.3-0.1.5, proc v0.1.2, agent v0.1.8-0.1.11, layout-check"
cat > "$W/dies" <<'EOF'
#!/bin/sh
# dies: a target that ends at once and says why (stdout and stderr)
echo "starting up"; echo "dies: cannot read its config (no such file)" >&2; exit 3
EOF
chmod +x "$W/dies"
xt "14.1 exec a target that ends at once -> 1; the failure says who failed (the kernel) and the last lines of its log (kernel rule 27)" E1 "^error: kernel $K: dies ended at once \\(exit 3\\); the last lines of its log \\($K/kernel/procs/dies/log\\):\$" "$C" "$K" kernel exec "$W/dies"
c "14.1 ... with what it printed on stdout and on stderr" eval 'has "starting up" && has "dies: cannot read its config (no such file)"'
c "14.1 ... kernel rule 27: it does not count as started: no id, not in ls, its root not kept" eval '! "$C" "$K" kernel ls | grep -qx dies && [ ! -e "$K/kernel/procs/dies" ]'
xt "14.1 ... start dies -> 1 (no such proc)" E1 'no proc "dies"' "$C" "$K" kernel start dies
cat > "$W/dies-later" <<EOF
#!/bin/sh
# dies-later: a target that runs while $W/dies.flag is not there, and ends at once (exit 3) when it is
[ -e "$W/dies.flag" ] && { echo "starting up"; echo "dies: cannot read its config (no such file)" >&2; exit 3; }
exec sleep 120
EOF
chmod +x "$W/dies-later"; rm -f "$W/dies.flag"
x "$C" "$K" kernel exec "$W/dies-later"; "$C" "$K" kernel kill dies-later; touch "$W/dies.flag"
xt "14.1 ... a kept one that ends at once on start -> 1 (kernel rule 22: as exec)" E1 'dies-later ended at once \(exit 3\)' "$C" "$K" kernel start dies-later
c "14.1 ... it says it is kept, stopped" bash -c 'printf "%s\n" "$0" | grep -q "It is kept, stopped"' "$OUT"
c "14.1 ... the failure has this start's lines only (kernel rule 28: after the separator)" [ "$(printf '%s\n' "$OUT" | grep -cx 'starting up')" = 1 ]
xt "14.1 ... start again: the same failure" E1 'dies-later ended at once' "$C" "$K" kernel start dies-later
c "14.1 ... still this start's lines only (one 'starting up'; two in the log)" [ "$(printf '%s\n' "$OUT" | grep -cx 'starting up')" = 1 -a "$(grep -cx 'starting up' "$K/kernel/procs/dies-later/log")" = 2 ]
xt "14.1 ... rm --kill deletes it" 0 '' "$C" "$K" kernel rm --kill dies-later
c "14.1 ... root and all" [ ! -e "$K/kernel/procs/dies-later" ]
cat > "$W/stubborn" <<'EOF'
#!/bin/sh
# stubborn: a bare proc that ignores SIGTERM (kernel kill has to wait 5 s, then SIGKILL)
trap '' TERM
while :; do sleep 0.2; done
EOF
chmod +x "$W/stubborn"
x "$C" "$K" kernel exec "$W/stubborn"; STP=$(procof "$K/kernel/procs/stubborn")
t "14.2 exec a proc that ignores SIGTERM" 0 '^stubborn$'
s0=$(date +%s%N); xt "14.2 kill it -> 0" 0 '' "$C" "$K" kernel kill stubborn; MS=$(ms $s0)
c "14.2 ... kill waited 5 s after SIGTERM, then SIGKILL (user-advice 12-07): $MS ms" [ "$MS" -ge 4800 -a "$MS" -lt 9000 ]
c "14.2 ... gone, kept as stopped" eval '[ -n "$STP" ] && gone "$STP" && lsl "$K" "stubborn${TAB}stopped${TAB}$W/stubborn"'
xt "14.2 kill a stopped one -> 1" E1 "^error: kernel $K: stubborn is stopped already\$" "$C" "$K" kernel kill stubborn
"$C" "$K" kernel rm --kill stubborn

# stopped procs are kept; start keeps history and settings (kernel v0.1.4, agent v0.1.9)
newagent; P14=$P; I14=$ID; PP=$(procof "$P14")
"$C" "$P14" agent say first words >/dev/null
xt "14.3 an agent: ask" 0 '^echo: first words \| second words$|^echo: second words$' "$C" "$P14" agent ask second words
printf 'You are alice, kept.\n' | "$C" "$P14" agent system set
"$C" "$P14" agent llm set "$ME/fake-llm" --model kept-1; "$C" "$P14" agent tools add --name add2 "$ME/tools/add" >/dev/null
"$C" "$P14" agent hook received add "$W/h/log-ev" >/dev/null
x "$C" "$P14" agent history ls -a; H14=$OUT
xt "14.3 kernel kill -> 0" 0 '' "$C" "$K" kernel kill "$I14"
c "14.3 ... the process ended; ls -l says stopped (id TAB stopped TAB target)" eval 'waitfor "gone $PP" && lsl "$K" "$I14${TAB}stopped${TAB}$S"'
xt "14.3 kernel start <id> -> 0" 0 '' "$C" "$K" kernel start "$I14"
PP2=$(procof "$P14")
c "14.3 ... a new process on the same root, running" eval '[ -n "$PP2" -a "$PP2" != "$PP" ] && lsl "$K" "$I14${TAB}running${TAB}$S"'
xt "14.3 ... it keeps its history (agent v0.1.9; PROC/agent/save.json)" 0 'first words' "$C" "$P14" agent history ls -a
c "14.3 ... (the same lines)" [ "$OUT" = "$H14" ]
xt "14.3 ... its system" 0 '^You are alice, kept\.$' "$C" "$P14" agent system
xt "14.3 ... its llm" 0 "^$ME/fake-llm --model kept-1\$" "$C" "$P14" agent llm
xt "14.3 ... its tools" 0 "^add2${TAB}" "$C" "$P14" agent tools ls
xt "14.3 ... its hooks" 0 "^received${TAB}log-ev${TAB}notify" "$C" "$P14" agent hook ls -a
xt "14.3 ... the ids go on (m3, not m1 again)" 0 '^m3$' "$C" "$P14" agent say third
xt "14.3 start a running one -> 1" E1 "is running, not stopped" "$C" "$K" kernel start "$I14"
xt "14.3 start an unknown id -> 1" E1 "^error: kernel $K: no proc \"nosuch\"\$" "$C" "$K" kernel start nosuch
x "$C" "$K" kernel add "$W/sk/notr"; NID=$(printf '%s\n' "$OUT" | tail -1)
xt "14.3 start an added one -> 1 (nothing here to run)" E1 'was added, not started by this kernel' "$C" "$K" kernel start "$NID"
waitfor '[ "$(first "$P14/agent/status")" = idle ]'
xt "14.4 kernel sleep <id> (by hand) -> 0" 0 '' "$C" "$K" kernel sleep "$I14"
c "14.4 ... the process ended; ls -l says sleeping" eval 'gone "$PP2" && lsl "$K" "$I14${TAB}sleeping${TAB}$S"'
xt "14.4 kernel rule 22: start takes a sleeping one too -> 0" 0 '' "$C" "$K" kernel start "$I14"
c "14.4 ... running again" lsl "$K" "$I14${TAB}running${TAB}$S"
"$C" "$K" kernel sleep "$I14"
x "$C" "$K" kernel procs "$I14" agent ask hi
t "14.4 kernel procs on a sleeping one -> 127, says it is sleeping and how to start it" E127 "^\\($I14 is sleeping: nothing of it answers now; \"kernel start $I14\" runs it again\\)\$"
xt "14.4 kernel wake <id> -> 0" 0 '' "$C" "$K" kernel wake "$I14"
c "14.4 ... running again, history kept" eval 'lsl "$K" "$I14${TAB}running${TAB}$S" && "$C" "$P14" agent history ls -a | grep -q third'
xt "14.4 wake a running one -> 1" E1 'is running, not sleeping' "$C" "$K" kernel wake "$I14"
xt "14.4 sleep an added one -> 1" E1 'cannot be put to sleep' "$C" "$K" kernel sleep "$NID"
xt "14.4 rm an added one: only its link goes -> 0" 0 '' "$C" "$K" kernel rm "$NID"
c "14.4 ... (the link is gone, the target is there)" [ ! -e "$K/kernel/procs/$NID" -a -S "$W/sk/notr/.sock" ]

# cwd replaces ws (kernel v0.1.5 exec --cwd, proc v0.1.2 cwd / cwd set); only kernel and proc have a cwd, the agent has
# none of its own (part 126: source v0.1.5 retires S/agent/cwd, running agent v0.1.13: its tools, hooks, llm run in the proc's cwd)
mkdir -p "$W/wd1" "$W/wd2" "$W/wd3"
cat > "$W/t/pwdtool" <<'EOF'
#!/bin/sh
# pwdtool: tool (one file): prints the cwd it runs in and the AOS_KERNEL it got
if [ "$1" = tooldef ]; then
  echo '{"name": "pwdtool", "description": "Show the cwd.", "inputSchema": {"type": "object"}}'; exit 0
fi
cat >/dev/null; echo "cwd=$(pwd) kernel=${AOS_KERNEL:-none}"
EOF
chmod +x "$W/t/pwdtool"
xt "14.5 a proc with no --cwd: cwd = its root (PROC)" 0 "^$P14\$" "$C" "$P14" cwd
x "$C" "$K" kernel exec --cwd "$W/wd1" "$S"; IC=$(printf '%s\n' "$OUT" | tail -1); PC=$K/kernel/procs/$IC
t "14.5 kernel exec --cwd <abs> <target> -> 0" 0 '^alice'
xt "14.5 ... X cwd prints it (proc v0.1.2)" 0 "^$W/wd1\$" "$C" "$PC" cwd
"$C" "$PC" agent tools add "$W/t/pwdtool" >/dev/null
xt "14.5 ... its tools run there; AOS_KERNEL for a tool = the agent itself (it is the kernel of its subagents)" 0 "^tool results: cwd=$W/wd1 kernel=$PC\$" "$C" "$PC" agent ask 'use pwdtool {}'
xt "14.5 cwd set <abs> -> 0" 0 '' "$C" "$PC" cwd set "$W/wd2"
xt "14.5 ... cwd" 0 "^$W/wd2\$" "$C" "$PC" cwd
xt "14.5 ... the tools follow" 0 "^tool results: cwd=$W/wd2 " "$C" "$PC" agent ask 'use pwdtool {}'
x sh -c "cd \"$W\" && \"$C\" \"$PC\" cwd set wd1"; t "14.5 cwd set <relative> -> 2" E2 'is a relative path'
xt "14.5 cwd set <not a folder> -> 1" E1 'is not a folder' "$C" "$PC" cwd set "$W/nosuch"
xt "14.5 kernel exec --cwd <not a folder> -> 1" E1 'kernel exec --cwd: .* is not a folder' "$C" "$K" kernel exec --cwd "$W/nosuch" "$S"
x sh -c "cd \"$W\" && \"$C\" \"$K\" kernel exec --cwd wd1 \"$S\""; t "14.5 kernel exec --cwd <relative> -> 2" E2 'is a relative path'
"$C" "$K" kernel kill "$IC"; "$C" "$K" kernel start "$IC"
xt "14.5 after kill and start: the cwd set is kept (it beats the --cwd it was started with)" 0 "^$W/wd2\$" "$C" "$PC" cwd
SC=$W/src-cwd; mkdir -p "$SC/agent"; ln -s "$ME/agent-src" "$SC/.exec"; echo "$ME/fake-llm" > "$SC/agent/llm"; echo "$W/wd3" > "$SC/agent/cwd"
newagent "$SC"; PSC=$P
xt "14.5 a leftover S/agent/cwd is not read (source v0.1.5): no --cwd -> PROC" 0 "^$PSC\$" "$C" "$PSC" cwd
xt "14.5 ... and S agent cwd is no source call any more -> 2" E2 'usage' "$CX" "$SC" agent cwd
printf '#!/bin/sh\n# pwdhook: notify hook: notes the cwd it runs in\ncat >/dev/null; pwd > "%s/pwdhook.out"\n' "$W" > "$W/h/pwdhook"
printf '#!/bin/sh\n# pwdllm: llm: notes the cwd it runs in, then is the fake llm\npwd > "%s/pwdllm.out"; exec "%s/fake-llm" "$@"\n' "$W" "$ME" > "$W/pwdllm"
chmod +x "$W/h/pwdhook" "$W/pwdllm"
"$C" "$PSC" agent tools add "$W/t/pwdtool" >/dev/null; "$C" "$PSC" agent hook done add "$W/h/pwdhook" >/dev/null
"$C" "$PSC" agent llm set "$W/pwdllm" >/dev/null
xt "14.5 ... cwd set <abs> on it -> 0" 0 '' "$C" "$PSC" cwd set "$W/wd3"
xt "14.5 ... then its tool runs in the proc's cwd (running agent v0.1.13); AOS_KERNEL = the kernel over it (its source lists no as-kernel, paragraph 299)" 0 "^tool results: cwd=$W/wd3 kernel=$K\$" "$C" "$PSC" agent ask 'use pwdtool {}'
c "14.5 ... and so do its llm and hooks" waitfor '[ "$(cat "$W/pwdllm.out" 2>/dev/null)" = "$W/wd3" -a "$(cat "$W/pwdhook.out" 2>/dev/null)" = "$W/wd3" ]'

# a running agent is a kernel for its subagents (agent v0.1.10); AOS_KERNEL (kernel v0.1.5); the kernel stops -> sleeping
"$ME/kernel" "$W/K3" > "$W/kernel3.log" 2>&1 & K3P=$!; BG+=("$K3P")
waitfor '[ -S "$W/K3/.sock" ]'
x "$C" "$W/K3" kernel exec "$S"; P3=$W/K3/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
"$C" "$P3" agent say before the kernel stops >/dev/null
x "$C" "$P3" kernel exec "$S"; SUB=$(printf '%s\n' "$OUT" | tail -1); PSUB=$P3/kernel/procs/$SUB
t "14.6 X kernel exec S on an agent -> 0 (it is a kernel too)" 0 '^alice$'
SUBP=$(procof "$PSUB")
c "14.6 ... the subagent runs with AOS_PROC_SELF = X/kernel/procs/<id> and AOS_KERNEL = X (the agent)" bash -c '[ -n "$0" ] && tr "\0" "\n" < /proc/$0/environ | grep -qx "AOS_KERNEL=$1"' "$SUBP" "$P3"
x "$C" "$P3" kernel ls; A1=$OUT; x "$C" "$P3/kernel" ls; A2=$OUT
c "14.6 ... two cuts: X kernel ls == X/kernel ls" [ "$A1" = "$SUB" -a "$A2" = "$A1" ]
c "14.6 ... the agent as a kernel: the only socket under X/kernel/ is X/kernel/.sock (user 12-13)" [ "$(find "$P3/kernel" -maxdepth 1 -type s -printf '%f\n')" = .sock ]
xt "14.6 ... the subagent answers (its socket path is over 107 bytes: bound and reached through /proc/self/fd)" 0 '^echo: sub hi$' "$C" "$PSUB" agent ask sub hi
xt "14.6 ... through the agent: X kernel procs <id> ..." 0 '^echo: via the agent$' "$C" "$P3" kernel procs "$SUB" agent ask via the agent
xt "14.7 a proc with .sock answers state itself (= the file X/state)" 0 '^running$' "$C" "$PSUB" state
c "14.7 ... and log (= the file X/log)" eval 'x "$C" "$PSUB" log; [ "$RC" = 0 -a "$OUT" = "$(cat "$PSUB/log")" ]'
xt "14.8 layout-check on a kernel with an agent and its subagent: ok (request spec rule 9)" 0 '^ok$' "$ME/layout-check" "$W/K3"
c "14.8 ... (the tops: K has .sock ext/ kernel/ log state; the agent .aosm .sock state log meta.json agent/ ext/ kernel/; ext/: 12-09 paragraphs 310-314; meta.json its X ext list: 333, .aosm pointing at it: 339; no eca/, it is no eca: 335)" bash -c '[ "$(ls -A "$0" | tr "\n" " ")" = ".sock ext kernel log state " -a "$(ls -A "$1" | tr "\n" " ")" = ".aosm .sock agent ext kernel log meta.json state " ]' "$W/K3" "$P3"
kill "$K3P"; waitfor '! kill -0 $K3P 2>/dev/null' 300
c "14.9 the kernel stops (SIGTERM): its agent and the agent's subagent end too" waitfor '[ -z "$(procof "$W/K3/kernel/procs/.*")" ]' 200
c "14.9 ... marked sleeping (kernel v0.1.4), the subagent too (in the agent's kernel)" bash -c 'grep -q "\"status\": \"sleeping\"" "$0/kernel/registry.json" && grep -q "\"status\": \"sleeping\"" "$1/kernel/registry.json"' "$W/K3" "$P3"
"$ME/kernel" "$W/K3" >> "$W/kernel3.log" 2>&1 & K3P=$!; BG+=("$K3P")
c "14.9 the kernel starts again: the agent wakes" waitfor '"$C" "$W/K3" kernel ls -l | grep -q "^alice${TAB}running${TAB}"' 200
c "14.9 ... and wakes its subagent" waitfor '"$C" "$P3" kernel ls -l | grep -q "^alice${TAB}running${TAB}"' 200
xt "14.9 ... the agent kept its history" 0 'before the kernel stops' "$C" "$P3" agent history ls -a
waitfor '[ -S "$PSUB/.sock" ]' 200     # running in its kernel's list does not mean its .sock is open yet
xt "14.9 ... the subagent kept its" 0 'sub hi' "$C" "$PSUB" agent history ls -a
kill "$K3P"; waitfor '! kill -0 $K3P 2>/dev/null' 300; waitfor '[ -z "$(procof "$W/K3/kernel/procs/.*")" ]' 200

# cancel (agent v0.1.8): the event cancelled {"ids"}; ctl cancel <id> drops just one
newagent; PX=$P
"$C" "$PX" agent hook cancelled add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
x "$C" "$PX" agent ask -t 10 an answered one; x "$C" "$PX" agent history ls -n 1 -j
IOK=$(printf '%s\n' "$OUT" | python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["ids"][0])')
x "$C" "$PX" agent ask llmfail; IA=$(printf '%s\n' "$OUT" | tail -1); t "14.10 a round that stops (llmfail) -> 3" T '^llm failed'
x "$C" "$PX" agent ask more words; IB=$(printf '%s\n' "$OUT" | tail -1); t "14.10 ... the next one rides along and stops too -> 3" T '^llm failed'
xt "14.10 ... both wait" 0 "^waiting: $IA $IB " "$C" "$PX" agent status
xt "14.10 ctl cancel <id> -> 0, drops just that one (user-advice 12-07, part 101 b)" 0 '' "$C" "$PX" agent ctl cancel "$IA"
xt "14.10 ... listen on it -> 1 cancelled" E1 '^error: cancelled$' "$C" "$PX" agent listen "$IA"
xt "14.10 ... the other still waits" 0 "^waiting: $IB \\(their round" "$C" "$PX" agent status
x "$C" "$PX" agent history ls -a
c "14.10 ... its line left the history; the other's stays" eval '! printf "%s\n" "$OUT" | grep -q "${TAB}user${TAB}llmfail$" && printf "%s\n" "$OUT" | grep -q "${TAB}user${TAB}more words$"'
c "14.10 ... the event cancelled carries the ids dropped (part 101 a)" waitfor "jl 'any(e.get(\"event\") == \"cancelled\" and e.get(\"ids\") == [\"$IA\"] for e in L)'"
xt "14.10 cancel <an answered id> -> 1" E1 "$IOK is not waiting in a stopped round" "$C" "$PX" agent ctl cancel "$IOK"
xt "14.10 cancel <unknown id> -> 1" E1 'unknown id "m99"' "$C" "$PX" agent ctl cancel m99
xt "14.10 ctl cancel (no id): drops what is left" 0 '' "$C" "$PX" agent ctl cancel
c "14.10 ... cancelled with [$IB]" waitfor "jl 'any(e.get(\"event\") == \"cancelled\" and e.get(\"ids\") == [\"$IB\"] for e in L)'"
xt "14.10 ... nothing waits" 0 '^idle$' "$C" "$PX" agent status
c "14.10 ... (one line)" [ "$(lines)" = 1 ]
x "$C" "$PX" agent say slow 3; IR=$OUT; waitfor '[ "$(first "$PX/agent/status")" = busy ]'
xt "14.10 cancel <id of the round running> -> 1, says use cancel with no id" E1 "$IR is in the round running now" "$C" "$PX" agent ctl cancel "$IR"
xt "14.10 cancel the round running -> 0" 0 '' "$C" "$PX" agent ctl cancel
c "14.10 ... cancelled with its ids once the round ended" waitfor "jl 'any(e.get(\"event\") == \"cancelled\" and e.get(\"ids\") == [\"$IR\"] for e in L)'"
xt "14.10 emit cancelled -> 1 (a built-in event now)" E1 'cannot emit "cancelled"' "$C" "$PX" agent emit cancelled

# ctl stop: the calls in flight finish (user-advice 12-07)
newagent; PS=$P; PSP=$(procof "$PS")
x "$C" "$PS" agent ask llmfail; IS=$(printf '%s\n' "$OUT" | tail -1)
( "$C" "$PS" agent listen "$IS" > "$W/listen.out"; echo "rc=$?" >> "$W/listen.out" ) &
mkfifo "$W/chat.in"; ( "$C" "$PS" agent chat < "$W/chat.in" > "$W/chat.out"; echo "rc=$?" >> "$W/chat.out" ) &
exec 8> "$W/chat.in"; sleep 0.5
xt "14.11 ctl stop with a listen and a chat waiting -> 0" 0 '' "$C" "$PS" ctl stop
c "14.11 ... the listen ends: 'agent stopped', exit 1 with its trailer (not 125)" waitfor '[ "$(cat "$W/listen.out" 2>/dev/null)" = "$(printf "error: agent stopped\nrc=1")" ]' 100
c "14.11 ... the chat waiting for its next line sees its stdin end and ends: exit 0 with its trailer (not 125)" waitfor 'grep -qx "rc=0" "$W/chat.out"' 100
c "14.11 ... the agent ended" waitfor 'gone "$PSP"' 100
exec 8>&-

# wrappers strip the trailer and pass N on (user-advice 12-07); the root is itself a socket file
cat > "$W/t/wrapfail" <<EOF
#!/bin/sh
# wrapfail: tool (one file) that wraps a .sock tool with aos req (which strips the trailer and exits with its N)
if [ "\$1" = tooldef ]; then
  echo '{"name": "wrapfail", "description": "Wraps tool-fail.sock.", "inputSchema": {"type": "object"}}'; exit 0
fi
exec "$AOSD/aos" req "$W/sk/tool-fail"
EOF
chmod +x "$W/t/wrapfail"
"$W/t/wrapfail" < /dev/null > "$W/wrap.out"; R=$?
c "14.12 a wrapper that calls a .sock with aos req: exit 1 (the trailer's N), no NUL in what it prints" python3 -c 'import sys; b=open(sys.argv[2],"rb").read(); sys.exit(0 if sys.argv[1] == "1" and b == b"nope\n" else 1)' "$R" "$W/wrap.out"
"$C" "$PX" agent tools add "$W/t/wrapfail" >/dev/null
xt "14.12 ... as a tool: the call failed (ok false)" 0 '^tool results: error \(exit 1\): nope$' "$C" "$PX" agent ask 'use wrapfail {}'
c "14.12 ... our own wrappers (builtin/) go through aos req; none uses nc or socat" bash -c 'grep -q "aos" "$0/builtin/goal_remind" && grep -q "aos.*req" "$0/builtin/goal_done" && ! cat "$0"/builtin/* "$0"/tools/echo "$0"/tools/fail "$0"/tools/notool "$0"/tools/*/.exec | grep -qE "(^|[^a-z])(nc|socat) "' "$ME"
xt "14.13 a root that is itself a socket file, no trailer -> 125; no log path made up (user-advice 12-07)" 125 'the root is itself a socket file, so there is no <root>/log to point at' "$C" "$W/sk/fix.sock" none
c "14.13 ... (no 'see its log')" bash -c '! printf "%s\n" "$0" | grep -q "see its log"' "$OUT"

# layout-check (request spec rule 9, a recommendation)
xt "14.14 layout-check K -> ok, 0 (the kernel and every proc root it keeps)" 0 '^ok$' "$ME/layout-check" "$K"
xt "14.14 layout-check an agent root -> ok" 0 '^ok$' "$ME/layout-check" "$P14"
mkdir -p "$W/badroot/dom"; touch "$W/badroot/state" "$W/badroot/notes.txt"; ln -s dom "$W/badroot/link"
xt "14.14 a root with a stray file and a link at the top -> 0, a note for each (request spec rule 9: a recommendation; layout-check only notes, not an error)" 0 "^note: $W/badroot/link: a link at the top level of $W/badroot; the recommended layout keeps only .*best moved into $W/badroot/<domain>/ \\(request spec rule 9; a recommendation, not an error\\)\$" "$ME/layout-check" "$W/badroot"
c "14.14 ... one line each, both starting with note: (state and the folder dom are fine), notes.txt named" [ "$(lines)" = 2 -a "$(printf '%s\n' "$OUT" | grep -c '^note: ')" = 2 -a "$(printf '%s\n' "$OUT" | grep -c 'notes.txt: a file at the top level')" = 1 ]
xt "14.14 no root -> 2" E2 'usage: layout-check' "$ME/layout-check"
xt "14.14 a root that is not there -> 2" E2 'is not there' "$ME/layout-check" "$W/nosuch"
