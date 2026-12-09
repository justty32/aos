# tests/02-kernel.sh: run.sh section 2 (kernel v0.1.0-0.1.2); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 2. kernel v0.1.0-0.1.2"
s0=$(date +%s%N); x "$C" "$K" kernel exec "$S"; s1=$(date +%s%N); ID=$(printf '%s\n' "$OUT" | tail -1); P=$K/kernel/procs/$ID
t "2.1 exec <S> -> 0, last line is the proc id" 0 '^alice'
c "2.1 ... stdout is just the id (nothing else printed on success)" [ "$(lines)" = 1 ]
c "2.1 exec answered within 1 s ($(( (s1-s0)/1000000 )) ms, aoscall start included)" [ $(( (s1-s0)/1000000 )) -lt 1000 ]
c "2.1 the id is a new one (not $A0)" [ "$ID" != "$A0" ]
APID=$(procof "$K/kernel/procs/$ID")
c "2.1 the agent runs with AOS_PROC_SELF = PROC = K/kernel/procs/<id> (pid $APID)" [ -n "$APID" ]
c "2.1 ... run with no argv (cmdline: the interpreter, then S/.exec, nothing more)" [ "$(tr '\0' '\n' < /proc/$APID/cmdline | tail -n +2 | tr '\n' ' ')" = "$S/.exec " ]
c "2.1 ... PROC is a real folder there, not a link (user-advice 12-07, part 101); no K/bodies/" [ -d "$P" -a ! -L "$P" -a ! -e "$K/bodies" ]
c "2.1 ... the agent opened .sock and wrote the proc's state there (running) and its own status (agent/status: idle)" [ -S "$P/.sock" -a "$(first "$P/state")" = running -a "$(first "$P/agent/status")" = idle ]
c "2.1 ... and writes its own log lines on its stderr, which the kernel joined to PROC/log (proc rules 11, 12, 14: '<time> agent: ...'; the line comes once its other sockets are open, after PROC/.sock, so wait for it)" waitfor 'grep -qE "^$TS agent: up: $P \(src $S, cwd $P\)\$" "$P/log"'
xt "2.1 exec a non-runnable target -> 1" E 'cannot start' "$C" "$K" kernel exec "$W/t"
x sh -c "cd \"$ME\" && \"$C\" \"$K\" kernel exec defs/alice"
t "2.1 exec a relative path -> error, English, says use an absolute path" E '"defs/alice" is a relative path; only absolute paths are taken.*\$\(realpath defs/alice\)'
xt "2.1 exec a URL-like target -> 1 (not a unix path; this kernel takes paths only)" E 'not a unix path' "$C" "$K" kernel exec 'http://x/y'
xt "2.1 ... not starting with / and having :// anywhere is not a unix path (user-advice 12-07, part 97): 9p://x" E1 '^error: kernel .*: kernel exec: "9p://x" is not a unix path \(it does not start with "/" and has "://"\)' "$C" "$K" kernel exec '9p://x'
mkdir -p "$W/a:"; printf '#!/bin/sh\n# b: a bare proc that only sleeps (its folder is named "a:")\nexec sleep 120\n' > "$W/a:/b"; chmod +x "$W/a:/b"
c "2.1 starting with / is an absolute unix path, :// or not (decide page question 12 a): kernel exec W/a://b answers in full within 1 s: the id, then the trailer (kernel v0.1.0)" rawchk "$K/.sock" "kernel exec $W/a://b" 'b == b"b\n\0exit 0\n" and t < 1'
xt "2.1 ... it runs (listed)" 0 '^b$' "$C" "$K" kernel ls
c "2.1 ... kill: nothing printed on success, the raw reply is just the trailer (kernel v0.1.0 #2, part 4)" rawchk "$K/.sock" 'kernel kill b' 'b == b"\0exit 0\n"'
c "2.1 ... kept, stopped (kernel v0.1.4: ls -l = id TAB running|stopped|sleeping TAB target)" waitfor '"$C" "$K" kernel ls -l | grep -qx "b${TAB}stopped${TAB}$W/a:/b"'
xt "2.5 ... add the same: x://y is not a unix path" E '^error: kernel .*: kernel add: "x://y" is not a unix path' "$C" "$K" kernel add 'x://y'
x "$C" "$K" kernel exec "$W/envproc"; EID=$(printf '%s\n' "$OUT" | tail -1)
t "2.1 exec a bare proc (a shell script)" 0 '^envproc$'
c "2.1 ... it got no argv, AOS_PROC_SELF = K/kernel/procs/envproc (absolute), AOS_KERNEL = K (kernel v0.1.5), cwd there" waitfor '[ "$(cat "$W/envproc.out" 2>/dev/null)" = "argc=0 self=$K/kernel/procs/envproc kernel=$K cwd=$K/kernel/procs/envproc" ]'
c "2.1 ... and wrote its state there (running: proc 0.4.x, the first line is running or stopping)" [ "$(first "$K/kernel/procs/$EID/state")" = running ]
c "2.1 ... what it printed (stdout and stderr) is in its log, PROC/log (kernel v0.1.3), nowhere else" bash -c 'grep -qx envproc-said-this-on-stdout "$0/kernel/procs/envproc/log" && grep -qx envproc-said-this-on-stderr "$0/kernel/procs/envproc/log" && [ "$(grep -rls -D skip envproc-said-this "$0" "$1" | wc -l)" = 1 ]' "$K" "$W/kernel.log"
c "2.1 the kernel writes its own log into K/log (kernel rule 29; no K/kernel/log any more); what it was started with gets nothing" bash -c 'grep -qE "^$2 kernel: up: $0\$" "$0/log" && [ ! -e "$0/kernel/log" ] && [ ! -s "$1" ]' "$K" "$W/kernel.log" "$TS"
xt "2.1 ... kill it (through the root K/kernel/kill: the kernel serves K/kernel/kill.sock)" 0 '' "$C" "$K/kernel/kill" "$EID"
c "2.1 ... stopped (kept)" waitfor '"$C" "$K" kernel ls -l | grep -q "^envproc${TAB}stopped${TAB}"'
env AOS_AGENT_SELF=/some/agent AOS_HOOK_EVENT=some_event AOS_PROC_SELF=/some/proc AOS_KERNEL=/some/kernel "$ME/kernel" "$W/K2" > "$W/kernel2.log" 2>&1 & K2P=$!; BG+=("$K2P")
waitfor '[ -S "$W/K2/.sock" ]'
c "1.6 an empty success is not empty bytes: kernel ls on an empty kernel is just \\0exit 0\\n" rawchk "$W/K2/.sock" 'kernel ls' 'b == b"\0exit 0\n"'
x "$C" "$W/K2" kernel exec "$W/envproc2"
c "2.1 a kernel started with inherited AOS_AGENT_SELF / AOS_HOOK_EVENT / AOS_PROC_SELF passes none of them on (user-advice 12-07)" waitfor '[ "$(cat "$W/envproc2.out" 2>/dev/null)" = "agent=none hook=none proc=$W/K2/kernel/procs/envproc2 kernel=$W/K2" ]'
c "2.1 ... (the kernel itself was started with them)" bash -c 'tr "\0" "\n" < /proc/$0/environ | grep -q "^AOS_HOOK_EVENT=some_event$"' "$K2P"
kill "$K2P"; wait "$K2P" 2>/dev/null; waitfor '[ -z "$(procof "$W/K2/kernel/procs/.*")" ]'
xt "2.1 ... errors still go to stdout line 1" E '^error: kernel .*/K: no proc "x"$' "$C" "$K/kernel/kill" x
xt "2.2 ls lists both, one per line" 0 "^$ID\$" "$C" "$K" kernel ls
c "2.2 ... ls lists the stopped ones too (kept); ls -l: two running" [ "$("$C" "$K" kernel ls -l | grep -c "${TAB}running${TAB}")" = 2 ]
xt "2.3 procs <id> <argv> calls the proc's body" 0 '^echo: hi there$' "$C" "$K" kernel procs "$ID" agent ask hi there
xt "2.3 X/kernel/procs/<id> is the body, usable as a root" 0 '^echo: direct$' "$C" "$P" agent ask direct
xt "2.3 X/kernel/procs <id> ...: procs cannot be called, so down to procs/<id> (the body)" 0 '^echo: via$' "$C" "$K/kernel/procs" "$ID" agent ask via
xt "2.3 procs passes the proc's exit code on (v0.1.2): agent listen nosuch -> 1" E1 '^error: unknown id "nosuch"$' "$C" "$K" kernel procs "$ID" agent listen nosuch
c "2.3 ... the proc's trailer is swapped for the kernel's: one trailer in the raw reply" rawchk "$K/.sock" "kernel procs $ID agent listen nosuch" 'b == b"error: unknown id \"nosuch\"\n\0exit 1\n"'
xt "2.3 ... a readable file through procs: state -> 0" 0 '^running$' "$C" "$K" kernel procs "$ID" state
xt "2.3 procs on an id the kernel does not have -> 127 (v0.1.2)" E127 '^error: kernel .*/K: no proc "nosuch"$' "$C" "$K" kernel procs nosuch agent status
xt "2.3 a proc that answers with no trailer (added: W/sk/notr, a .sock that cuts its reply)" 0 '^notr$' "$C" "$K" kernel add "$W/sk/notr"
xt "2.3 ... procs notr state -> 125, the note names the proc's root and its log" 125 "^half a reply\$" "$C" "$K" kernel procs notr state
c "2.3 ... (the note: see its log, \"K/kernel/procs/notr log\": the root the kernel called)" bash -c 'printf "%s\n" "$0" | grep -qF "see its log (\"$1 log\""' "$OUT" "$K/kernel/procs/notr"
c "2.3 ... the kernel's raw reply has one trailer: 125" rawchk "$K/.sock" 'kernel procs notr state' 'b.endswith(b"\0exit 125\n") and b.count(b"\0") == 1'
xt "2.3 ... rm --kill notr: it asks ctl stop, gets no trailer -> did not stop (1)" E1 '^error: kernel .*: notr did not stop: it did not answer in full: half a reply' "$C" "$K" kernel rm --kill notr
x "$C" "$K" kernel ls; c "2.3 ... and it is out of the kernel's hands anyway" [ -z "$(printf '%s\n' "$OUT" | grep -x notr)" ]
xt "2.4 kill <id> -> 0" 0 '' "$C" "$K" kernel kill "$ID"
c "2.4 ... prints nothing on success" [ -z "$OUT" ]
c "2.4 ... the process is gone" waitfor '! kill -0 $APID 2>/dev/null'
x "$C" "$K" kernel ls -l; c "2.4 ... kept, stopped (kernel v0.1.4)" bash -c 'printf "%s\n" "$0" | grep -qx "$1"' "$OUT" "$ID${TAB}stopped${TAB}$S"
c "2.4 ... its root X/kernel/procs/<id> is kept, log and all" [ -d "$P" -a -s "$P/log" ]
AOS_PROC_SELF="$W/solo" "$S/.exec" > "$W/solo.log" 2>&1 & SOLO=$!; BG+=("$SOLO")
waitfor '[ -S "$W/solo/.sock" ]'
xt "2.5 add <body> -> last line is its id" 0 '^solo$' "$C" "$K" kernel add "$W/solo"
xt "2.5 ... listed" 0 '^solo$' "$C" "$K" kernel ls
xt "2.5 ... procs solo works" 0 '^echo: s1$' "$C" "$K" kernel procs solo agent ask s1
xt "2.5 add a non-proc -> 1" E 'cannot add' "$C" "$K" kernel add "$W/h"
x sh -c "cd \"$W\" && \"$C\" \"$K\" kernel add solo"
t "2.5 add a relative path -> error, says use an absolute path" E '"solo" is a relative path; only absolute paths.*realpath solo'
xt "2.1 S/.exec with no argv and no AOS_PROC_SELF -> 2" E2 'no argv and no absolute AOS_PROC_SELF' "$S/.exec"
"$S/.exec" agent frobnicate > "$W/out2" 2> "$W/err2"; R=$?
c "2.1 a failing self-exec agent command: exit 2, line 1 'error: ', nothing on stderr" [ "$R" = 2 -a ! -s "$W/err2" -a "$(head -c 7 "$W/out2")" = "error: " ]
xt "2.6 rm <id> -> 0" 0 '' "$C" "$K" kernel rm solo
x "$C" "$K" kernel ls; c "2.6 ... no longer listed" [ -z "$(printf '%s\n' "$OUT" | grep -x solo)" ]
c "2.6 ... but still running (rm does nothing else)" bash -c "! { ! kill -0 $SOLO 2>/dev/null || grep -q '^State:.*Z' /proc/$SOLO/status; }"
xt "2.6 ... and still answers" 0 '^echo: s2$' "$C" "$W/solo" agent ask s2
x "$C" "$K" kernel add "$W/solo"; SID=$(printf '%s\n' "$OUT" | tail -1)
xt "2.6 rm --kill <id> -> 0" 0 '' "$C" "$K" kernel rm --kill "$SID"
c "2.6 ... the proc ended" waitfor 'gone $SOLO'
xt "2.6 rm unknown -> 1" E 'no proc' "$C" "$K" kernel rm nosuch
newagent; RID=$ID; RPID=$(procof "$K/kernel/procs/$RID")
xt "2.6 rm an exec'd one -> refused, 1 (kernel v0.1.3, part 102 a: its root lives here), says use rm --kill" E1 "^error: kernel .*: $RID was started by this kernel and its root lives here .*Use \"kernel rm --kill $RID\"" "$C" "$K" kernel rm "$RID"
c "2.6 ... still listed, running" eval 'lsl "$K" "$RID${TAB}running${TAB}$S" && kill -0 "$RPID"'
xt "2.6 ... rm --kill an exec'd one -> 0" 0 '' "$C" "$K" kernel rm --kill "$RID"
c "2.6 ... the process ended, its root PROC is deleted, not listed" bash -c 'waitfor() { local i; for i in $(seq 100); do eval "$1" && return 0; sleep 0.05; done; return 1; }; waitfor "! kill -0 $2 2>/dev/null" && [ ! -e "$1" ] && ! "$3" "$4" kernel ls | grep -qx "$0"' "$RID" "$K/kernel/procs/$RID" "$RPID" "$C" "$K"
