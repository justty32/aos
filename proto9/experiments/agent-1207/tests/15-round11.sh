# tests/15-round11.sh: run.sh section 15, first half (15.1-15.4; the rest is in tests/15b-round11-agent.sh) (round 11 (spec-1208, proto9/spec/aos/): base spec call rules, kernel 0.2.0, proc 0.2.0, hook 0.1.0, llm 0.1.0, agent source 0.2.0, agent 0.2.0 (not usage, timer, mail), goal, tools-call); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 15. round 11 (spec-1208, proto9/spec/aos/): base spec call rules, kernel 0.2.0, proc 0.2.0, hook 0.1.0, llm 0.1.0, agent source 0.2.0, agent 0.2.0 (not usage, timer, mail), goal, tools-call"

# --- kernel 0.2.0 ---
c "15.1 kernel rule 29: the kernel's own log is K/log, lines '<time> kernel: ...' (proc rule 14); no K/kernel/log any more" bash -c 'grep -qE "^$2 kernel: up: $0\$" "$0/log" && [ ! -e "$0/kernel/log" ] && [ ! -s "$1" ]' "$K" "$W/kernel.log" "$TS"
c "15.1 ... it opened K/log itself (the top kernel: nobody did it for it, proc rule 12): a separator line, mode 0600" bash -c 'grep -qE "^$1 kernel: starting $0\$" "$0/log" && [ "$(stat -c %a "$0/log")" = 600 ]' "$K" "$TS"
xt "15.1 K log (proc rules 4, 16): the last lines of K/log" 0 "^$TS kernel: " "$C" "$K" log
xt "15.1 K state: the top kernel's proc state (K/state)" 0 '^running$' "$C" "$K" state
xt "15.1 kernel rule 10: K kernel log is no kernel call now -> 2, nothing done" E2 'unknown command "log" \(nothing done\)' "$C" "$K" kernel log
xt "15.1 ... K kernel (no subcommand) -> 2" E2 'usage: kernel exec' "$C" "$K" kernel
xt "15.1 ... K frobnicate -> 2 (proc rule 6)" E2 'unknown call "frobnicate" \(nothing done\)' "$C" "$K" frobnicate
newagent; P15=$P; I15=$ID
c "15.1 kernel rule 28: PROC/log is opened by the kernel: mode 0600, the separator '<time> kernel: starting <target>' first" bash -c '[ "$(stat -c %a "$0/log")" = 600 ] && head -1 "$0/log" | grep -qE "^$2 kernel: starting $1\$"' "$P15" "$S" "$TS"
c "15.1 proc rule 14: the agent's own lines: '<time> agent: up: ...'" waitfor 'grep -qE "^$TS agent: up: $P15 " "$P15/log"'
c "15.1 ... and the kernel part of it (as-kernel rule 1) writes into the same X/log: '<time> kernel: up: ...' (kernel rule 29)" waitfor 'grep -qE "^$TS kernel: up: $P15 " "$P15/log"'
"$C" "$K" kernel kill "$I15"
python3 -c 'import sys; f=open(sys.argv[1], "ab"); [f.write(b"junk line %07d ................................................................................\n" % i) for i in range(15000)]' "$P15/log"
c "15.1 (a log over 1 MiB: $(stat -c %s "$P15/log") bytes)" [ "$(stat -c %s "$P15/log")" -gt 1048576 ]
xt "15.1 kernel rule 28 / proc rule 13: start trims it first" 0 '' "$C" "$K" kernel start "$I15"
c "15.1 ... to the last 64 KiB or less, from a whole line, then this start's separator ($(stat -c %s "$P15/log") bytes now)" bash -c 'n=$(stat -c %s "$0/log"); [ "$n" -le 70000 ] && head -1 "$0/log" | grep -qE "^junk line [0-9]{7} \.+$" && grep -qE "^$2 kernel: starting $1\$" "$0/log" && grep -q "junk line 0014999" "$0/log"' "$P15" "$S" "$TS"
cat > "$W/dies2" <<'EOF'
#!/bin/sh
# dies2: a target that ends at once
echo "dies2: no config"; exit 4
EOF
chmod +x "$W/dies2"
xt "15.1 kernel rule 27: a target that ends at once -> 1, the last lines of its log" E1 "dies2 ended at once \\(exit 4\\)" "$C" "$K" kernel exec "$W/dies2"
c "15.1 ... with what it printed (only this start's lines, after the separator)" has "dies2: no config"
c "15.1 ... it does not count as started: not in ls, no root kept" bash -c '! "$0" "$1" kernel ls | grep -qx dies2 && [ ! -e "$1/kernel/procs/dies2" ]' "$C" "$K"
x "$C" "$K" kernel add "$W/sk/notr"; NID15=$(printf '%s\n' "$OUT" | tail -1)
c "15.1 kernel rule 21: ls -l writes added for an added proc" lsl "$K" "$NID15${TAB}added${TAB}$W/sk/notr"
"$C" "$K" kernel rm "$NID15"
cat > "$W/sockproc" <<EOF
#!/usr/bin/env python3
# sockproc: a bare proc that opens call entries on its root (sockets and FIFOs on two levels, one on a third, plain files
# with the same names), says so in $W/sockproc.ready, then sleeps
import os, socket, time
X = os.environ['AOS_PROC_SELF']
keep = []
os.chdir(X)      # relative names: a long scratch path would pass the 107 bytes of a unix socket path (round 15)
def sk(p):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    s = socket.socket(socket.AF_UNIX); s.bind(p); s.listen(1); keep.append(s)
for p in ('.sock', 'dom.sock', 'dom/.sock', 'deep/x/.sock'):
    sk(p)
for p in ('.in', '.out', 'io.in', 'io.out', 'dom/.in', 'dom/.out'):
    os.mkfifo(os.path.join(X, p))
open(os.path.join(X, 'plain.sock'), 'w').write('a plain file\n')
os.makedirs(os.path.join(X, 'pd'), exist_ok=True); open(os.path.join(X, 'pd', '.sock'), 'w').write('plain\n')
os.symlink(os.path.join(X, 'dom.sock'), os.path.join(X, 'link.sock'))
open('$W/sockproc.ready', 'w').write('ok')
time.sleep(120)
EOF
chmod +x "$W/sockproc"
ENTRIES='.sock .in .out dom.sock io.in io.out dom/.sock dom/.in dom/.out'
left() { local X=$1 n out=; for n in $ENTRIES; do [ -S "$X/$n" -o -p "$X/$n" ] && out="$out $n"; done; echo "${out# }"; }
rm -f "$W/sockproc.ready"; x "$C" "$K" kernel exec "$W/sockproc"; SPX=$K/kernel/procs/sockproc
waitfor '[ -e "$W/sockproc.ready" ]'
c "15.1 a bare proc left sockets and FIFOs on its root (two levels): $(left "$SPX")" [ "$(left "$SPX")" = "$ENTRIES" ]
xt "15.1 kernel rule 30: kernel kill -> 0" 0 '' "$C" "$K" kernel kill sockproc
c "15.1 ... when it answers, the entries it left are gone already (taken away before it is marked stopped)" [ -z "$(left "$SPX")" ]
c "15.1 ... only sockets and FIFOs: the plain file plain.sock, pd/.sock (a plain file) and the link link.sock stay" [ -f "$SPX/plain.sock" -a -f "$SPX/pd/.sock" -a -L "$SPX/link.sock" ]
c "15.1 ... only two levels: deep/x/.sock (a third level) stays" [ -S "$SPX/deep/x/.sock" ]
c "15.1 ... ls -l: stopped" lsl "$K" "sockproc${TAB}stopped${TAB}$W/sockproc"
c "15.1 ... the kernel's log says it took them away" grep -qE "^$TS kernel: sockproc ended .*took away 9 call entries" "$K/log"
rm -f "$W/sockproc.ready" "$SPX/plain.sock" "$SPX/link.sock"; rm -rf "$SPX/deep" "$SPX/pd"
xt "15.1 start it again" 0 '' "$C" "$K" kernel start sockproc
waitfor '[ -e "$W/sockproc.ready" ]'
SPP=$(procof "$SPX")
kill -9 $SPP
c "15.1 kernel rule 30: killed by someone else (SIGKILL) -> the kernel still takes away what it left" waitfor '[ -z "$(left "$SPX")" ] && lsl "$K" "sockproc${TAB}stopped${TAB}$W/sockproc"'
"$C" "$K" kernel rm --kill sockproc

# --- proc 0.2.0 ---
for i in $(seq 30); do echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) test: filler line $i" >> "$P15/log"; done
xt "15.2 proc rule 16: X log prints the last 20 lines only" 0 'filler line 30$' "$C" "$P15" log
c "15.2 ... (20 lines, the first is filler line 11)" [ "$(lines)" = 20 -a "$(printf '%s\n' "$OUT" | head -1 | sed 's/.*: //')" = "filler line 11" ]
for i in $(seq 20); do echo "long line $i $(printf '%080d' 0)" >> "$P15/log"; done
x "$C" "$P15" log
c "15.2 ... over 1 KB: only the last 1 KB, from a whole line ($(printf '%s\n' "$OUT" | wc -c) bytes, the first: $(printf '%s\n' "$OUT" | head -1 | cut -c1-14))" bash -c '[ "$1" = 0 ] && [ "$(printf "%s\n" "$0" | wc -c)" -le 1024 ] && printf "%s\n" "$0" | head -1 | grep -qE "^long line [0-9]+ 0{80}$" && printf "%s\n" "$0" | tail -1 | grep -q "^long line 20 "' "$OUT" "$RC"
python3 -c 'import sys; open(sys.argv[1], "a").write("x" * 3000 + "END\n")' "$P15/log"
x "$C" "$P15" log
c "15.2 ... the last line alone is over 1 KB: its last 1 KB" bash -c '[ "$(printf "%s\n" "$0" | wc -c)" = 1024 ] && printf "%s\n" "$0" | grep -q "xxxEND$"' "$OUT"
c "15.2 ... cat X/log still has all of it" grep -q 'filler line 1$' "$P15/log"
AOS_PROC_SELF="$W/solo15" "$S/.exec" > /dev/null 2>&1 & SOLO15=$!; BG+=("$SOLO15")
waitfor '[ -S "$W/solo15/.sock" ]'
xt "15.2 proc rule 4: a proc with no X/log (started by hand: nobody joined a log for it) -> X log is non-0, English" E1 'keeps no log' "$C" "$W/solo15" log
xt "15.2 proc rule 6: an unknown call -> 2, nothing done" E2 'unknown call "frobnicate x" \(nothing done\)' "$C" "$W/solo15" frobnicate x
xt "15.2 ... X kernel frob (a call of another domain) -> 2, nothing done" E2 'unknown command "frob" \(nothing done\)' "$C" "$W/solo15" kernel frob
xt "15.2 ... no argv -> 2" E2 'usage' "$C" "$W/solo15/.sock"
"$C" "$W/solo15" agent say the secret words are zebra-quartz-17 >/dev/null; waitfor '[ "$("$C" "$P15" agent status | head -1)" = idle ]'
"$C" "$P15" agent ask the secret words are zebra-quartz-17 >/dev/null
c "15.2 proc rule 15: what is said is not in the log" bash -c '! grep -q zebra-quartz "$0/log"' "$P15"
xt "15.3 request spec rule 3: ctl stop -> 0" 0 '' "$C" "$W/solo15" ctl stop
c "15.3 ... it took away the call entries it had opened: .sock, agent/.sock, kernel/.sock, kernel/exec.sock" waitfor 'gone $SOLO15 && [ ! -e "$W/solo15/.sock" -a ! -e "$W/solo15/agent/.sock" -a ! -e "$W/solo15/kernel/.sock" -a ! -e "$W/solo15/kernel/exec.sock" ]'
"$ME/kernel" "$W/K15" > /dev/null 2>&1 & K15P=$!; BG+=("$K15P")
waitfor '[ -S "$W/K15/.sock" ]'
xt "15.3 ... a kernel: K ctl stop -> 0 (proc rule 1)" 0 '' "$C" "$W/K15" ctl stop
c "15.3 ... it ends and takes its sockets away (K/.sock, K/kernel/*.sock)" waitfor 'gone $K15P && [ -z "$(find "$W/K15" -type s)" ]'

# --- hook 0.1.0 (agent side) ---
newagent; PH=$P
cp "$W/h/always-no" "$W/h/gone-b"; cp "$W/h/log-ev" "$W/h/gone-n"; cp "$W/h/always-no" "$W/h/noexec-b"
"$C" "$PH" agent hook before_received add -b "$W/h/gone-b" >/dev/null; "$C" "$PH" agent hook received add "$W/h/gone-n" >/dev/null
"$C" "$PH" agent hook before_received add -b "$W/h/noexec-b" >/dev/null
rm "$W/h/gone-b" "$W/h/gone-n"; chmod -x "$W/h/noexec-b"
xt "15.4 hook rule 12: blockable hooks that cannot be started (removed; not executable) let it through" 0 '^m1$' "$C" "$PH" agent say through
c "15.4 ... a warning line each in X/log: '<time> agent: before_received hook gone-b could not be started (...: no such file); let it through'" waitfor 'grep -qE "^$TS agent: before_received hook gone-b could not be started \\($W/h/gone-b: no such file or folder\\); let it through\$" "$PH/log" && grep -qE "^$TS agent: before_received hook noexec-b could not be started \\($W/h/noexec-b is not executable \\(to see what is in it: aos read $W/h/noexec-b\\)\\); let it through\$" "$PH/log"'
c "15.4 ... a notify hook that cannot be started: the same line" waitfor 'grep -qE "^$TS agent: received hook gone-n could not be started \\($W/h/gone-n: no such file or folder\\); let it through\$" "$PH/log"'
"$C" "$PH" agent hook before_received add -b "$W/h/deny-word" >/dev/null
xt "15.4 ... the next blockable one runs and can still block (hook rule 12, rule 10)" E1 'deny-word' "$C" "$PH" agent say forbidden word
python3 -c 'import socket,sys; s=socket.socket(socket.AF_UNIX); s.bind(sys.argv[1])' "$W/h/dead.sock"
"$C" "$PH" agent hook before_llm add -b "$(sockprog "$W/h/dead.sock")" >/dev/null 2>&1 || true
"$C" "$PH" agent hook before_tool add -b --name deadb "$(sockprog "$W/h/dead.sock")" >/dev/null 2>&1 || true
xt "15.4 ... a hook whose request finds nobody listening (aos req: 126) ran and failed, so it blocks (hook rule 9)" 3 '' "$C" "$PH" agent ask hello there
"$C" "$PH" agent hook before_llm rm dead.sock >/dev/null || true; "$C" "$PH" agent hook before_tool rm deadb >/dev/null || true; "$C" "$PH" agent ctl cancel >/dev/null || true
c "15.4 hook rule 12: a hook that ran and failed still blocks (rule 9): crash on before_llm" bash -c '"$0" "$1" agent hook before_llm add -b "$2" >/dev/null && "$0" "$1" agent ask hi >/dev/null; r=$?; "$0" "$1" agent hook before_llm rm crash >/dev/null; [ "$r" = 3 ]' "$C" "$PH" "$W/h/crash"
"$C" "$PH" agent ctl cancel >/dev/null
