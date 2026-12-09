# tests/15-round11.sh: run.sh section 15 (round 11 (spec-1208, proto9/spec/aos/): base spec call rules, kernel 0.2.0, proc 0.2.0, hook 0.1.0, llm 0.1.0, agent source 0.2.0, agent 0.2.0 (not usage, timer, mail), goal, tools-call); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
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
c "15.1 ... and the kernel part of it (agent rule 27) writes into the same X/log: '<time> kernel: up: ...' (kernel rule 29)" waitfor 'grep -qE "^$TS kernel: up: $P15 " "$P15/log"'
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
xt "15.3 base spec call rule 3: ctl stop -> 0" 0 '' "$C" "$W/solo15" ctl stop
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
c "15.4 ... a warning line each in X/log: '<time> agent: before_received hook gone-b could not be started (...: no such file); let it through'" waitfor 'grep -qE "^$TS agent: before_received hook gone-b could not be started \\($W/h/gone-b: no such file\\); let it through\$" "$PH/log" && grep -qE "^$TS agent: before_received hook noexec-b could not be started \\($W/h/noexec-b: not executable and not a socket\\); let it through\$" "$PH/log"'
c "15.4 ... a notify hook that cannot be started: the same line" waitfor 'grep -qE "^$TS agent: received hook gone-n could not be started \\($W/h/gone-n: no such file\\); let it through\$" "$PH/log"'
"$C" "$PH" agent hook before_received add -b "$W/h/deny-word" >/dev/null
xt "15.4 ... the next blockable one runs and can still block (hook rule 12, rule 10)" E1 'deny-word' "$C" "$PH" agent say forbidden word
python3 -c 'import socket,sys; s=socket.socket(socket.AF_UNIX); s.bind(sys.argv[1])' "$W/h/dead.sock"
"$C" "$PH" agent hook before_llm add -b "$W/h/dead.sock" >/dev/null 2>&1 || true
"$C" "$PH" agent hook before_tool add -b --name deadb "$W/h/dead.sock" >/dev/null 2>&1 || true
xt "15.4 ... a socket nobody answers (connection refused) lets it through too" 0 '^echo: ' "$C" "$PH" agent ask hello there
c "15.4 ... (logged: before_llm hook dead.sock could not be started)" grep -qE "agent: before_llm hook dead.sock could not be started \\($W/h/dead.sock: " "$PH/log"
c "15.4 hook rule 12: a hook that ran and failed still blocks (rule 9): crash on before_llm" bash -c '"$0" "$1" agent hook before_llm add -b "$2" >/dev/null && "$0" "$1" agent ask hi >/dev/null; r=$?; "$0" "$1" agent hook before_llm rm crash >/dev/null; [ "$r" = 3 ]' "$C" "$PH" "$W/h/crash"
"$C" "$PH" agent ctl cancel >/dev/null

# --- agent 0.2.0 ---
xt "15.5 agent rule 12: X ctl pause -> 2, one line of English, nothing done" E2 '^error: ctl pause is not supported by this agent; "agent ctl pause" is a different thing$' "$C" "$PH" ctl pause
xt "15.5 ... X ctl resume -> 2" E2 'ctl resume is not supported by this agent' "$C" "$PH" ctl resume
c "15.5 ... X/state unchanged, the agent idle" [ "$(cat "$PH/state")" = running -a "$(ast "$PH")" = idle ]
xt "15.5 agent rule 15 / llm rule 7: keys of the reply the agent does not know are left alone (usage, mood)" 0 '^echo: extrakeys please$' "$C" "$PH" agent ask extrakeys please
"$C" "$PH" agent hook llm_failed add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
x "$C" "$PH" agent ask llmfail now; IF15=$(printf '%s\n' "$OUT" | tail -1)
c "15.5 agent rule 16: llm_failed carries the llm's exit: 1" waitfor "jl 'any(e.get(\"event\") == \"llm_failed\" and e.get(\"exit\") == 1 for e in L)'"
"$C" "$PH" agent ctl cancel >/dev/null
cp "$ME/fake-llm" "$W/llm-gone"; "$C" "$PH" agent llm set "$W/llm-gone" >/dev/null; rm "$W/llm-gone"
x "$C" "$PH" agent ask hi again
t "15.5 ... an llm that cannot be called (not there) -> the round stops (3)" T 'llm failed: .*llm-gone: no such file'
c "15.5 ... llm_failed with exit null" waitfor "jl 'any(e.get(\"event\") == \"llm_failed\" and \"exit\" in e and e[\"exit\"] is None and \"llm-gone\" in e.get(\"reason\", \"\") for e in L)'"
"$C" "$PH" agent ctl cancel >/dev/null; "$C" "$PH" agent llm set "$ME/fake-llm" >/dev/null
x "$C" "$PH" agent ask badjson; "$C" "$PH" agent ctl cancel >/dev/null
c "15.5 ... a reply that is not {text, calls}: exit 0" waitfor "jl 'any(e.get(\"event\") == \"llm_failed\" and e.get(\"exit\") == 0 for e in L)'"
"$C" "$PH" agent llm set "$ME/fake-llm" --fail >/dev/null; x "$C" "$PH" agent ask hi; "$C" "$PH" agent ctl cancel >/dev/null; "$C" "$PH" agent llm set "$ME/fake-llm" >/dev/null
c "15.5 ... no automatic retry: the llm was asked once for that round (one llm_failed)" bash -c '[ "$(grep -c "\"event\": \"llm_failed\"" "$0")" = 4 ]' "$W/hooklog"
"$C" "$PH" agent tools add --name echo2 --desc - "$ME/tools/echo" <<< 'An echo with my own words.' >/dev/null
xt "15.5 agent rule 18: tools ls -j: one tooldef JSON a line, as sent to the model" 0 '^\{"name": "echo2", "description": "An echo with my own words\.", "inputSchema": ' "$C" "$PH" agent tools ls -j
c "15.5 ... every line is a tooldef (name, description, inputSchema)" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert L and all(set(t) == {"name","description","inputSchema"} for t in L), L; assert {t["name"] for t in L} == {"echo","add","echo2"}' "$OUT"
xt "15.5 ... S agent tools ls -j (agent rule 18)" 0 '^\{"name": "add", ' "$C" "$S" agent tools ls -j
c "15.5 ... (two lines: add, echo)" [ "$(lines)" = 2 ]
for ev in started parked llm; do xt "15.5 agent rules 19-21, 30, 41: emit $ev -> 1 (a built-in name)" E1 "cannot emit \"$ev\": the 12 built-in events" "$C" "$PH" agent emit "$ev"; done
xt "15.5 ... hook on llm (rule 41; the usage section is round 12): it can be hung (the agent does not fire it yet)" 0 '' "$C" "$PH" agent hook llm add "$W/h/log-ev"

# started (agent rule 21)
SST=$W/src-started; mkdir -p "$SST/agent/hooks/started/notify"; ln -s "$ME/agent-src" "$SST/.exec"; echo "$ME/fake-llm" > "$SST/agent/llm"
cat > "$SST/agent/hooks/started/notify/note" <<EOF
#!/bin/sh
# note: started hook of a source: keeps the event JSON and AOS_HOOK_EVENT in $W/started.log
e=\$(cat); printf '%s %s\n' "\$AOS_HOOK_EVENT" "\$e" >> "$W/started.log"
EOF
chmod +x "$SST/agent/hooks/started/notify/note"
newagent "$SST"; PST=$P; IST=$ID
c "15.5 agent rule 21: started fires on the first start: {\"agent\", \"init\": true}, AOS_HOOK_EVENT=started (the source's hook gets it)" waitfor '[ "$(cat "$W/started.log" 2>/dev/null)" = "started {\"event\": \"started\", \"agent\": \"$PST\", \"init\": true}" ]'
"$C" "$K" kernel kill "$IST"; "$C" "$K" kernel start "$IST"
c "15.5 ... and on every start again (kernel start): init false" waitfor '[ "$(sed -n 2p "$W/started.log")" = "started {\"event\": \"started\", \"agent\": \"$PST\", \"init\": false}" ]'
"$C" "$K" kernel sleep "$IST"; echo 'not json' > "$PST/agent/save.json"; "$C" "$K" kernel wake "$IST"
c "15.5 ... wake with nothing readable kept: from the source again, init true" waitfor '[ "$(sed -n 3p "$W/started.log" | grep -c "\"init\": true")" = 1 ]'
c "15.5 ... (the hook can call back: the agent answers it)" bash -c '"$0" "$1" agent status | head -1 | grep -qx idle' "$C" "$PST"
: > "$W/started.log"; "$C" "$SST" agent ask one-shot >/dev/null
c "15.5 ... a one-shot S agent ask fires no started (agent rule 21)" [ ! -s "$W/started.log" ]

# before_tool -b can change the args (agent rules 22-25)
newagent; PB=$P
cat > "$W/h/rw-args" <<EOF
#!/bin/sh
# rw-args: blockable before_tool hook: keeps its stdin in $W/rw.in, changes the args to {"name": "changed-by-hook"}
cat > "$W/rw.in"; echo '{"args": {"name": "changed-by-hook"}}'
EOF
cat > "$W/h/rw-second" <<EOF
#!/bin/sh
# rw-second: blockable before_tool hook after rw-args: keeps its stdin in $W/rw2.in, lets it through unchanged (prints nothing)
cat > "$W/rw2.in"
EOF
printf '#!/bin/sh\n# rw-junk: blockable before_tool hook that prints something else\ncat >/dev/null; echo "I looked at it"\n' > "$W/h/rw-junk"
chmod +x "$W/h/rw-args" "$W/h/rw-second" "$W/h/rw-junk"
"$C" "$PB" agent tools add "$W/t/dump" >/dev/null
"$C" "$PB" agent hook before_tool add -b "$W/h/rw-args" >/dev/null; "$C" "$PB" agent hook before_tool add -b "$W/h/rw-second" >/dev/null
"$C" "$PB" agent hook before_tool add "$W/h/log-ev" >/dev/null; "$C" "$PB" agent hook tool add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
xt "15.5 agent rule 22: a -b hook on before_tool prints {\"args\": {...}}: let through, the args changed" 0 '^tool results: dumped$' "$C" "$PB" agent ask 'use dump {"name": "orig"}'
c "15.5 ... the tool got the changed args" [ "$(cat "$W/t/dump.out")" = '{"name": "changed-by-hook"}' ]
c "15.5 ... the first -b hook got {agent, name, id, args} (no orig_args yet)" python3 -c 'import json,sys; e=json.load(open(sys.argv[1])); assert e["agent"]==sys.argv[2] and e["name"]=="dump" and e["args"]=={"name":"orig"} and "orig_args" not in e and e["id"], e' "$W/rw.in" "$PB"
c "15.5 ... the next one got the changed args and orig_args (rule 22)" python3 -c 'import json,sys; e=json.load(open(sys.argv[1])); assert e["args"]=={"name":"changed-by-hook"} and e["orig_args"]=={"name":"orig"}, e' "$W/rw2.in"
c "15.5 ... the notify hook on before_tool got the args before the change" waitfor "jl 'any(e.get(\"event\") == \"before_tool\" and e.get(\"args\") == {\"name\": \"orig\"} for e in L)'"
c "15.5 ... the event tool: args = the changed ones, orig_args = the model's, ok, exit, result (rule 24)" waitfor "jl 'any(e.get(\"event\") == \"tool\" and e.get(\"args\") == {\"name\": \"changed-by-hook\"} and e.get(\"orig_args\") == {\"name\": \"orig\"} and e.get(\"ok\") is True and e.get(\"exit\") == 0 and e.get(\"result\") == \"dumped\" and e.get(\"name\") == \"dump\" for e in L)'"
x "$C" "$PB" agent history ls -j -a
c "15.5 ... the history keeps the model's own args (the model does not know)" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; c=[x for x in L if x.get("calls")][0]["calls"][0]; assert c["args"]=={"name":"orig"}, c; assert [x for x in L if x["role"]=="tool"][0]["text"]=="dumped"' "$OUT"
"$C" "$PB" agent hook before_tool rm rw-args >/dev/null; "$C" "$PB" agent hook before_tool add -b "$W/h/rw-junk" >/dev/null
xt "15.5 ... a -b hook that prints something else: let through, unchanged (rule 22)" 0 '^tool results: dumped$' "$C" "$PB" agent ask 'use dump {"name": "again"}'
c "15.5 ... the tool got the model's args" [ "$(cat "$W/t/dump.out")" = '{"name": "again"}' ]
c "15.5 ... a warning line in X/log, not told to the model" grep -qE "^$TS agent: before_tool hook rw-junk printed something other than \\{\"args\": \\{\\.\\.\\.\\}\\}; ignored it\$" "$PB/log"
"$C" "$PB" agent hook before_tool rm rw-junk >/dev/null; cp "$W/h/rw-args" "$W/h/rw-gone"; "$C" "$PB" agent hook before_tool add -b "$W/h/rw-gone" >/dev/null; rm "$W/h/rw-gone"
xt "15.5 agent rule 25: a -b before_tool hook that cannot be started: no change, let through" 0 '^tool results: dumped$' "$C" "$PB" agent ask 'use dump {"name": "third"}'
c "15.5 ... (the model's args)" [ "$(cat "$W/t/dump.out")" = '{"name": "third"}' ]

# round, parked, retry, ids (agent rules 29-34)
newagent; PR=$P; IRR=$ID
xt "15.5 agent rule 29: the llm's stdin has \"round\": the sentences of this round" 0 '^round=\[\{"id": "m1", "text": "show round"\}\]$' "$C" "$PR" agent ask show round
x "$C" "$PR" agent history ls -j -n 1
c "15.5 agent rule 33: the round's last assistant entry carries \"ids\"" python3 -c 'import json,sys; e=json.loads(sys.argv[1]); assert e["role"]=="assistant" and e["ids"]==["m1"], e' "$OUT"
"$C" "$PR" agent hook parked add "$W/h/log-ev" >/dev/null; "$C" "$PR" agent hook llm_failed add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
x "$C" "$PR" agent ask parkuntil "$W/park.ok"; IP1=$(printf '%s\n' "$OUT" | tail -1)
t "15.5 agent rule 30: the llm exits 3 -> the round is parked; ask (no -k) ends at once with 3" T '^fake-llm: taken, no answer until .*park\.ok is there \(parkuntil\)$'
c "15.5 ... the reason as it is (the llm's stdout), says it is parked and will not go with the next one, listen <id>; the last line is the id" bash -c 'printf "%s\n" "$0" | grep -q "the round is parked: the message stays in the history, and it will not go along with the next message" && printf "%s\n" "$0" | grep -qF "agent listen $1" && [ "$(printf "%s\n" "$0" | tail -1)" = "$1" ]' "$OUT" "$IP1"
c "15.5 ... the event parked {agent, ids, reason}; no llm_failed" waitfor "jl 'any(e.get(\"event\") == \"parked\" and e.get(\"ids\") == [\"$IP1\"] and e.get(\"agent\") == \"$PR\" and \"parkuntil\" in e.get(\"reason\", \"\") for e in L) and not any(e.get(\"event\") == \"llm_failed\" for e in L)'"
xt "15.5 ... idle; status says parked (our line)" 0 "^idle\$" "$C" "$PR" agent status
c "15.5 ... (parked: $IP1 ...)" has "parked: $IP1 (the model took the round, no answer yet: fake-llm: taken, no answer until $W/park.ok is there (parkuntil); agent ctl retry reruns it)"
xt "15.5 ... the next message is a round of its own (not merged with the parked one)" 0 '^echo: ' "$C" "$PR" agent ask next one
x "$C" "$PR" agent ask -t 5 parkuntil "$W/park2.ok"; IP2=$(printf '%s\n' "$OUT" | tail -1)
t "15.5 ... a second parked round (any number at once)" T 'parkuntil'
x "$C" "$PR" agent status; c "15.5 ... two parked lines" [ "$(printf '%s\n' "$OUT" | grep -c '^parked: ')" = 2 ]
CAP=1 x "$C" "$PR" agent listen "$IP1"; c "15.5 ... listen waits (cut by our 1 s cap)" [ "$RC" = 124 ]
xt "15.5 agent rule 31: ctl retry <id> of one that is not stopped -> 1" E1 'nothing to retry: m1 is not in a stopped round' "$C" "$PR" agent ctl retry m1
xt "15.5 ... ctl retry <unknown id> -> 1" E1 'not in a stopped round \(no such id\)' "$C" "$PR" agent ctl retry m99
touch "$W/park.ok"
xt "15.5 ... ctl retry <id> -> 0, put back (not waited for)" 0 '' "$C" "$PR" agent ctl retry "$IP1"
xt "15.5 ... listen <id> gets the answer of the round run again" 0 "^echo: parkuntil $W/park.ok\$" "$C" "$PR" agent listen "$IP1"
x "$C" "$PR" agent status; c "15.5 ... only the other one is still parked" [ "$(printf '%s\n' "$OUT" | grep -c '^parked: ')" = 1 ] && has "$(printf '%s\n' "$OUT" | grep "^parked: $IP2 ")"
x "$C" "$PR" agent history ls -j -a
c "15.5 agent rule 33: answered late, the assistant entry carries its ids ([$IP1])" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert any(x["role"]=="assistant" and x.get("ids")==[sys.argv[2]] for x in L), L' "$OUT" "$IP1"
"$C" "$K" kernel kill "$IRR"; "$C" "$K" kernel start "$IRR"
xt "15.5 agent rule 34: after kill and start the parked round is still parked" 0 "^parked: $IP2 " "$C" "$PR" agent status
touch "$W/park2.ok"
xt "15.5 ... ctl retry (no id) -> 0" 0 '' "$C" "$PR" agent ctl retry
xt "15.5 ... listen <id> still works after the restart" 0 "^echo: parkuntil $W/park2.ok\$" "$C" "$PR" agent listen "$IP2"
xt "15.5 ... ctl retry with nothing stopped -> 1" E1 'nothing to retry: no round has stopped or been parked' "$C" "$PR" agent ctl retry
x "$C" "$PR" agent ask -t 5 llmfail here; IL=$(printf '%s\n' "$OUT" | tail -1)
"$C" "$PR" agent history ls -a | grep -q 'llmfail here'
"$C" "$PR" agent history set "$("$C" "$PR" agent history ls -a | grep "${TAB}llmfail here$" | cut -f1)" <<< 'fixed now'
xt "15.5 ... ctl retry also reruns a round whose llm call failed (rule 31), alone" 0 '' "$C" "$PR" agent ctl retry "$IL"
xt "15.5 ... (its answer)" 0 '^echo: fixed now$' "$C" "$PR" agent listen "$IL"
x "$C" "$PR" agent ask -t 5 park this; IP3=$(printf '%s\n' "$OUT" | tail -1)
"$C" "$PR" agent hook cancelled add "$W/h/log-ev" >/dev/null
xt "15.5 agent rule 32: ctl cancel (no id) drops a parked round too" 0 '' "$C" "$PR" agent ctl cancel
c "15.5 ... cancelled with its id; listen -> 1 cancelled" waitfor "jl 'any(e.get(\"event\") == \"cancelled\" and e.get(\"ids\") == [\"$IP3\"] for e in L)'"
xt "15.5 ... (listen)" E1 '^error: cancelled$' "$C" "$PR" agent listen "$IP3"
x "$C" "$PR" agent ask -t 5 park this too; IP4=$(printf '%s\n' "$OUT" | tail -1)
xt "15.5 ... ctl cancel <id> drops the parked one with that id" 0 '' "$C" "$PR" agent ctl cancel "$IP4"
xt "15.5 ... nothing parked now" 0 '^idle$' "$C" "$PR" agent status
c "15.5 ... (one line)" [ "$(lines)" = 1 ]
mkfifo "$W/chat15.in"; ( "$C" "$PR" agent chat < "$W/chat15.in" > "$W/chat15.out"; echo "rc=$?" >> "$W/chat15.out" ) &
exec 7> "$W/chat15.in"; echo "parkuntil $W/park3.ok" >&7
waitfor 'grep -q "^(parked: " "$W/chat15.out"'
echo "and then this" >&7; waitfor 'grep -q "^echo: " "$W/chat15.out"'; exec 7>&-
waitfor 'grep -q "^rc=" "$W/chat15.out"'
c "15.5 agent rule 30: chat prints (parked: <reason>), the next line is a round of its own" bash -c 'sed -n 1p "$0" | grep -q "^(parked: fake-llm: taken, no answer until" && sed -n 2p "$0" | grep -q "^echo: parkuntil .* | and then this$\|^echo: and then this$"' "$W/chat15.out"
c "15.5 ... chat ends with 3, the last line the parked one's id (rules 4, 6)" bash -c '[ "$(tail -1 "$0")" = rc=3 ] && tail -2 "$0" | head -1 | grep -qx "m[0-9]*"' "$W/chat15.out"
"$C" "$PR" agent ctl cancel >/dev/null

# --from (agent rules 35-37)
newagent; PF=$P
"$C" "$PF" agent hook received add "$W/h/log-ev" >/dev/null; "$C" "$PF" agent hook before_received add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
xt "15.5 agent rule 35: say --from <abs root> -> 0" 0 '^m1$' "$C" "$PF" agent say --from /some/agent/root hi from there
x sh -c "cd \"$W\" && \"$C\" \"$PF\" agent say --from rel/x hi"; t "15.5 ... --from <relative> -> 2" E2 'is a relative path'
xt "15.5 ... --from x://y -> 1 (not a unix path)" E1 'is not a unix path' "$C" "$PF" agent say --from x://y hi
xt "15.5 agent rule 37: ask --from: the llm sees it in the history entry" 0 '^from=/other/root$' "$C" "$PF" agent ask --from /other/root show from
xt "15.5 ... and in \"round\"" 0 '^round=\[\{"id": "m3", "text": "show round", "from": "/third/root"\}\]$' "$C" "$PF" agent ask --from /third/root show round
x "$C" "$PF" agent history ls -a
c "15.5 ... history ls prints from after the role" has "1${TAB}user (from /some/agent/root)${TAB}hi from there"
x "$C" "$PF" agent history ls -j -n 2
c "15.5 ... history ls -j has \"from\"" python3 -c 'import json,sys; e=json.loads(sys.argv[1].splitlines()[0]); assert e=={"role":"user","text":"show round","from":"/third/root"}, e' "$OUT"
c "15.5 ... received and before_received carry \"from\"" waitfor "jl 'any(e.get(\"event\") == \"received\" and e.get(\"from\") == \"/some/agent/root\" for e in L) and any(e.get(\"event\") == \"before_received\" and e.get(\"from\") == \"/some/agent/root\" for e in L)'"
xt "15.5 ... no --from, no from (agent rule 37)" 0 '^from=None$' "$C" "$PF" agent ask show from
printf 'show from\n' | "$C" "$PF" agent chat --from /chat/root > "$W/chatfrom.out"
c "15.5 ... chat --from: for every line it reads" [ "$(cat "$W/chatfrom.out")" = "from=/chat/root" ]
cat > "$W/t/sayto" <<EOF
#!/bin/sh
# sayto: tool (one file): says its "text" to the agent in $W/sayto.target with aoscall (which adds --from \$AOS_AGENT_SELF)
if [ "\$1" = tooldef ]; then
  echo '{"name": "sayto", "description": "Say to another agent.", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}'; exit 0
fi
t=\$(python3 -c 'import json,sys; print(json.load(sys.stdin)["text"])'); "$ME/aoscall" "\$(cat $W/sayto.target)" agent ask "\$t"
EOF
chmod +x "$W/t/sayto"; echo "$PF" > "$W/sayto.target"
"$C" "$PB" agent tools add "$W/t/sayto" >/dev/null
xt "15.5 agent rule 36: a tool of agent B asks agent F (aoscall, no --from)" 0 '^tool results: from=' "$C" "$PB" agent ask 'use sayto {"text": "show from"}'
c "15.5 ... aoscall added --from \$AOS_AGENT_SELF: F saw B as the sender" has "tool results: from=$PB"
x env AOS_AGENT_SELF=/me/myself "$C" "$PF" agent ask --from /given/one hi; x "$C" "$PF" agent history ls -n 2
c "15.5 ... a --from given is kept as it is" bash -c 'printf "%s\n" "$0" | grep -q "(from /given/one)"' "$OUT"
x env AOS_AGENT_SELF=/me/myself "$C" "$PF/agent" ask hi; x "$C" "$PF" agent history ls -n 2
c "15.5 ... the cut X/agent say gets it too" bash -c 'printf "%s\n" "$0" | grep -q "(from /me/myself)"' "$OUT"

# stopped while callers wait (agent rules 26, 43-50)
newagent; PW=$P; IW=$ID
"$C" "$PW" agent tools add "$ME/tools/sleep" >/dev/null
( "$C" "$PW" agent ask 'use sleep {"seconds": 20}' > "$W/w1.out"; echo "rc=$?" >> "$W/w1.out" ) &
waitfor '[ "$(ast "$PW")" = busy ]'
( "$C" "$PW" agent ask -k --queue queued one > "$W/w2.out"; echo "rc=$?" >> "$W/w2.out" ) &
sleep 0.5      # (round 12: so the ask -k is surely m2 and the chat line m3 on a loaded machine)
( "$C" "$PW" agent listen m1 > "$W/w3.out"; echo "rc=$?" >> "$W/w3.out" ) &
mkfifo "$W/chatw.in"; ( "$C" "$PW" agent chat < "$W/chatw.in" > "$W/w4.out"; echo "rc=$?" >> "$W/w4.out" ) &
exec 6> "$W/chatw.in"; echo "chat line" >&6
waitfor '[ "$("$C" "$PW" agent history ls -a | grep -c "")" -ge 2 ]'; sleep 0.3
xt "15.5 kernel kill with an ask, an ask -k --queue, a listen and a chat waiting" 0 '' "$C" "$K" kernel kill "$IW"
exec 6>&-
waitfor '[ -n "$(tail -1 "$W/w1.out" 2>/dev/null | grep rc=)" -a -n "$(tail -1 "$W/w2.out" 2>/dev/null | grep rc=)" -a -n "$(tail -1 "$W/w4.out" 2>/dev/null | grep rc=)" ]' 100
c "15.5 agent rule 44: the ask still waiting -> 3 'agent stopped. The message (id m1) is kept ...', the last line its id" bash -c '[ "$(tail -1 "$0")" = rc=3 ] && head -1 "$0" | grep -qF "agent stopped. The message (id m1) is kept: it will be answered after the agent is started again. Use \"$1 agent listen m1\" to get the answer then." && [ "$(tail -2 "$0" | head -1)" = m1 ]' "$W/w1.out" "$PW"
c "15.5 ... the ask -k still in the queue -> 3 too (rule 44)" bash -c '[ "$(tail -1 "$0")" = rc=3 ] && [ "$(tail -2 "$0" | head -1)" = m2 ]' "$W/w2.out"
c "15.5 agent rule 43: the listen -> 1, agent stopped" [ "$(cat "$W/w3.out")" = "$(printf 'error: agent stopped\nrc=1')" ]
c "15.5 agent rule 47: the chat waiting for its line's answer -> 3, the last line its id (rule 48)" bash -c '[ "$(tail -1 "$0")" = rc=3 ] && grep -q "^agent stopped. The message (id m3) is kept" "$0" && [ "$(tail -2 "$0" | head -1)" = m3 ]' "$W/w4.out"
"$C" "$K" kernel start "$IW"
xt "15.5 agent rule 26: started again: idle, the three kept (they go with the next message)" 0 '^idle$' "$C" "$PW" agent status
c "15.5 ... (waiting: m1 m2 m3)" bash -c 'printf "%s\n" "$0" | grep -q "^waiting: m1 m2 m3 \|^waiting: m1 m3 m2 "' "$OUT"
x "$C" "$PW" agent history ls -a
c "15.5 ... in the history: the ask, the queued one, the chat line" bash -c 'printf "%s\n" "$0" | grep -q "queued one" && printf "%s\n" "$0" | grep -q "chat line"' "$OUT"
xt "15.5 ... the next message takes them along" 0 '^echo: ' "$C" "$PW" agent ask -t 15 and now
xt "15.5 ... listen m2 after the restart gets that answer (agent rule 34)" 0 '^echo: .*queued one' "$C" "$PW" agent listen m2

# tools-call (extension tools-call 0.1.0)
newagent; PT=$P
"$C" "$PT" agent tools add "$ME/tools/sleep" >/dev/null; "$C" "$PT" agent tools add "$ME/tools/fail" >/dev/null; "$C" "$PT" agent tools add "$W/t/dump" >/dev/null
"$C" "$PT" agent hook tool add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
"$C" "$PT" agent tools call echo <<< '{"text": "out there"}' > "$W/tc.out"; R=$?
c "15.6 tools-call rule 1-2: X agent tools call echo, the args on stdin -> 0, the tool's stdout as it is" [ "$R" = 0 -a "$(cat "$W/tc.out")" = "out there" ]
c "15.6 ... the event tool, id given by the agent (ext-1), the same as a model's call" waitfor "jl 'any(e.get(\"event\") == \"tool\" and e.get(\"id\") == \"ext-1\" and e.get(\"name\") == \"echo\" and e.get(\"ok\") is True and e.get(\"args\") == {\"text\": \"out there\"} for e in L)'"
x "$C" "$PT" agent history ls -a; c "15.6 tools-call rule 3: not in the history" [ -z "$OUT" ]
IN='{"a": 1}' xt "15.6 tools-call rule 2: the tool ran and failed -> 4, its stdout" 4 '^boom$' "$C" "$PT" agent tools call fail
IN='' xt "15.6 ... empty stdin = {}: echo needs text -> not run, 1" E1 'tools call: invalid arguments: .*missing required "text"; the tool did not run' "$C" "$PT" agent tools call echo
IN='[1, 2]' xt "15.6 ... not a JSON object -> 1" E1 'not a JSON object' "$C" "$PT" agent tools call echo
IN='{' xt "15.6 ... not JSON -> 1" E1 'not JSON' "$C" "$PT" agent tools call echo
IN='{}' xt "15.6 ... no such tool -> 1" E1 'no tool named "nosuch"' "$C" "$PT" agent tools call nosuch
"$C" "$PT" agent hook before_tool add -b "$W/h/deny-echo" >/dev/null
IN='{"text": "x"}' xt "15.6 ... blocked by a before_tool hook -> 1, the hook's name and its reason" E1 '^error: tools call: the before_tool hook "deny-echo" blocked it: deny-echo: no echo$' "$C" "$PT" agent tools call echo
"$C" "$PT" agent hook before_tool rm deny-echo >/dev/null; "$C" "$PT" agent hook before_tool add -b "$W/h/rw-args" >/dev/null
IN='{"name": "from outside"}' xt "15.6 ... a before_tool -b can change the args (agent rule 22) -> the tool gets them" 0 '^dumped$' "$C" "$PT" agent tools call dump
c "15.6 ... (dumped the changed args)" [ "$(cat "$W/t/dump.out")" = '{"name": "changed-by-hook"}' ]
"$C" "$PT" agent hook before_tool rm rw-args >/dev/null
x "$C" "$PT" agent say 'slow 3'; waitfor '[ "$(ast "$PT")" = busy ]'
s0=$(date +%s%N); IN='{"text": "while busy"}' xt "15.6 tools-call rule 3: busy: it is called at once" 0 '^while busy$' "$C" "$PT" agent tools call echo; MS=$(ms $s0)
c "15.6 ... ($MS ms, not after the round)" [ "$MS" -lt 2500 ]
"$C" "$PT" agent ctl pause -t 10 >/dev/null
IN='{"text": "while paused"}' xt "15.6 ... paused: too" 0 '^while paused$' "$C" "$PT" agent tools call echo
"$C" "$PT" agent ctl resume >/dev/null; "$C" "$PT" agent listen "$OUT" >/dev/null 2>&1; waitfor '[ "$(ast "$PT")" = idle ]'
c "15.6 ... done's tools does not count them (0 tool calls in that round)" waitfor "jl 'any(e.get(\"event\") == \"tool\" and e.get(\"id\") == \"ext-5\" for e in L)'"
( "$C" "$PT" agent tools call sleep <<< '{"seconds": 25}' > "$W/tc2.out"; echo "rc=$?" >> "$W/tc2.out" ) & TCP=$!
waitfor '[ -n "$(pgrep -f "$ME/tools/sleep/.exec")" ]'
TSP=$(pgrep -f "$ME/tools/sleep/.exec" | head -1)
pkill -f "aoscall $PT agent tools call sleep"
c "15.6 tools-call rule 4: the caller closed the connection -> the agent stops the tool" waitfor 'gone "$TSP"' 100
c "15.6 ... and still fires the event tool (not ok)" waitfor "jl 'any(e.get(\"event\") == \"tool\" and e.get(\"name\") == \"sleep\" and e.get(\"ok\") is False for e in L)'"
( "$C" "$PT" agent tools call sleep <<< '{"seconds": 25}' > "$W/tc3.out"; echo "rc=$?" >> "$W/tc3.out" ) &
waitfor '[ -n "$(pgrep -f "$ME/tools/sleep/.exec")" ]'
xt "15.6 tools-call rule 3: ctl stop with a tools call running -> 0" 0 '' "$C" "$PT" ctl stop
c "15.6 ... the call ends with 4 and a line in English (the agent stopped the tool), trailer and all (not 125)" waitfor 'grep -q "^rc=4$" "$W/tc3.out" && grep -q "^tools call: the agent stopped the tool (the agent is stopping); it may have done part of it\.$" "$W/tc3.out"' 100
xt "15.6 tools-call rule 8: S agent tools call -> 2 (a source runs no tools)" E2 'an agent source is read-only and runs no tools' "$C" "$S" agent tools call echo

# agent source 0.2.0
xt "15.7 agent source rule 2: an unknown call -> 2, nothing done" E2 'unknown call \(nothing done\)' "$C" "$S" agent frobnicate
xt "15.7 ... S frobnicate (not agent) -> 2" E2 'usage' "$C" "$S" frobnicate
xt "15.7 ... S agent system set (read-only) -> 2" E2 'read-only' "$C" "$S" agent system set
