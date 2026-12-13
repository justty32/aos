# tests/34h-ns.sh: run.sh section 34h (user 12-12 paragraphs 300, 301, 476, 477; line alt-ns-1212, namespace step 1: files only) -- a source folder S with the list S/kernel/ns is run by the kernel in bwrap (kernns.py, ./ns-run): only what the list says (ro, rw, mail) and what the kernel adds (its root, cwd, S and the program, the kernel's own programs, /usr, /etc, /dev, /proc, its own /tmp) is there; writing elsewhere fails; it sees its own processes only; the checks before it starts (each says the line of the list); kill (SIGTERM reaches the program, its exit code comes back), kill -9 of the shim, kill -9 of the kernel; start again is shut in again; a shut-in agent as a kernel; a proc that tampers with its own root (log, ns, ns/tmp, .sock, a mail root's spool, a list path inside its root; a FIFO or hard-link log; not shut in too) is refused, nothing outside touched (line alt-ns-1212b); kill -9 of bwrap gives -9. Mail (line alt-door-1212): "mail R" gives only R's mail door -- inside, R's other calls, save.json and mailbox are out of reach, a letter still goes in (34h.4b); its own mail door cannot be changed from inside, and a sender runs nothing of a receiver's anyway (mail fix b, line alt-mailb-1213): a reply to a reply_to it can write runs nothing either (34h.4c); with its door gone it is still not mailed the old way (34h.4e). No list: as before. Skipped (one line, not a FAIL) where bwrap is missing or cannot be used. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 34h. a proc shut in by a namespace: S/kernel/ns (user 12-12 paragraphs 300, 301, 476, 477)"

if ! command -v bwrap > /dev/null 2>&1 || ! bwrap --ro-bind / / --unshare-pid --dev /dev --proc /proc true > /dev/null 2>&1; then
  echo "SKIP 34h: bwrap is not on PATH or cannot be used here (no user namespaces): the whole section is skipped"
  return 0
fi

NS=$W/ns; KN=$W/KN; mkdir -p "$NS/t" "$NS/rw" "$NS/hidden" "$NS/hop"
echo secret > "$NS/hidden/f"
PYD=$(dirname "$(command -v python3)")      # "#!/usr/bin/env python3" looks on PATH: that folder must be there inside too
case $PYD in /usr/*) PYL=;; *) PYL="ro $PYD";; esac
kn() { "$ME/kernel" "$KN" > "$W/kernelns.log" 2>&1 & KNP=$!; BG+=("$KNP"); waitfor '[ -S "$KN/.sock" ]' 200; }
kn
# nsprobe: a tool that says what it sees: read, write, ls a path; ps (how many processes); pid N (is /proc/N there)
cat > "$NS/t/nsprobe" <<'EOF'
#!/bin/sh
# nsprobe: tool (one file): what a proc shut in sees: {"op": "read|write|ls|ps|pid", "path": "..."}
if [ "$1" = tooldef ]; then echo '{"name": "nsprobe", "description": "Look around.", "inputSchema": {"type": "object", "properties": {"op": {"type": "string"}, "path": {"type": "string"}}, "required": ["op"]}}'; exit 0; fi
eval "$(python3 -c 'import json, shlex, sys; a = json.load(sys.stdin); print("op=%s; p=%s" % (shlex.quote(a["op"]), shlex.quote(a.get("path", ""))))')"
case $op in
  read) if r=$(cat "$p" 2>&1); then echo "read: $r"; else echo "read failed: $r"; fi;;
  write) if r=$( (echo "written inside" > "$p") 2>&1); then echo "wrote $p"; else echo "write failed: $r"; fi;;
  ls) echo "ls: $(ls -A "$p" 2>&1 | tr '\n' ' ')";;
  ps) echo "procs: $(ls /proc | grep -c '^[0-9]')";;
  pid) if [ -e "/proc/$p" ]; then echo "pid $p seen"; else echo "pid $p not seen"; fi;;
  run) r=$(sh -c "$p" 2>&1 < /dev/null); echo "run: rc=$? $(printf '%s' "$r" | tr '\n' ' ')";;
esac
EOF
# trapper: a plain proc (no agent): on SIGTERM it says so, takes 0.5 s, exits 7
cat > "$NS/t/trapper" <<'EOF'
#!/bin/sh
# trapper: a proc for kernel exec: writes state, on SIGTERM says so on stdout (its log), takes 0.5 s, exits 7
trap 'echo "trapper: got TERM"; sleep 0.5; echo "trapper: done"; exit 7' TERM
echo running > "$AOS_PROC_SELF/state"
echo "trapper: up as $$"
while :; do sleep 0.1; done
EOF
chmod +x "$NS/t/nsprobe" "$NS/t/trapper"
# nssrc DEST: a copy of alice ($S) whose links and llm line point where the originals did (absolute)
nssrc() { python3 - "$S" "$1" "$ME" <<'EOF'
import os, shutil, sys
src, dst, me = sys.argv[1:]
shutil.copytree(src, dst, symlinks=True)
for d, ds, fs in os.walk(dst):
    for n in ds + fs:
        p = os.path.join(d, n)
        if os.path.islink(p):
            o = os.path.join(src, os.path.relpath(p, dst))
            t = os.path.normpath(os.path.join(os.path.dirname(o), os.readlink(o)))
            os.unlink(p); os.symlink(t, p)
open(os.path.join(dst, 'agent', 'llm'), 'w').write(os.path.join(me, 'fake-llm') + ' --model alice-1\n')
EOF
}
# trapsrc DEST LIST: a source folder whose .exec links to trapper, with S/kernel/ns = LIST (printf %b)
trapsrc() { mkdir -p "$1/kernel"; ln -sfn "$NS/t/trapper" "$1/.exec"; printf '%b' "$2" > "$1/kernel/ns"; }
nsid() { NID=$(printf '%s\n' "$OUT" | tail -1); NP=$KN/kernel/procs/$NID; }
nsask() { x "$C" "$NSP" agent ask -t 15 "use nsprobe $1"; }    # nsask JSON: one tool call, OUT = "tool results: ..."

# 1. no list: as before
xt "34h.1 kernel exec alice (no S/kernel/ns) -> 0" 0 '' "$C" "$KN" kernel exec "$S"; nsid; NP0=$NP; NI0=$NID
c "34h.1 ... ls -l: three columns, as before" waitfor 'lsl "$KN" "$NI0${TAB}running${TAB}$S"' 100
c "34h.1 ... the kernel started the program itself (no ns-run, no bwrap)" bash -c 'p=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]][\"pid\"])" "$0/kernel/registry.json" "$1"); [ "$(readlink /proc/$p/exe)" != "$(readlink -f "$(command -v bwrap)")" ] && ! tr "\0" " " < /proc/$p/cmdline | grep -q ns-run' "$KN" "$NI0"
c "34h.1 ... the registry has no ns key for it" python3 -c 'import json,sys; sys.exit("ns" in json.load(open(sys.argv[1]))[sys.argv[2]])' "$KN/kernel/registry.json" "$NI0"
c "34h.1 ... K/log: started, nothing about a namespace" grep -qE "kernel: $NI0 started: $S \\(pid [0-9]+\\)\$" "$KN/log"

# the other agents mail goes to (or not): bob (listed), carol (not listed)
xt "34h.2 (bob: an agent with no list)" 0 '' "$C" "$KN" kernel exec "$S"; nsid; BOB=$NP; BOBI=$NID
xt "34h.2 (carol: another one)" 0 '' "$C" "$KN" kernel exec "$S"; nsid; CAROL=$NP
waitfor '[ -e "$BOB/agent/mail/door/.exec" ] && [ -e "$CAROL/agent/mail/door/.exec" ]' 200

# 2. shut in: an alice with a list
NSS=$NS/src; nssrc "$NSS"; ln -s "$NS/t/nsprobe" "$NSS/agent/tools/nsprobe"; mkdir -p "$NSS/kernel"
printf '# the list of a namespace (34h)\n\n%s\nro %s\nrw %s\nmail %s\n' "$PYL" "$NS/t" "$NS/rw" "$BOB" > "$NSS/kernel/ns"
xt "34h.2 kernel exec of a source folder with S/kernel/ns -> 0" 0 '' "$C" "$KN" kernel exec "$NSS"; nsid; NSI=$NID; NSP=$NP
c "34h.2 ... ls -l: a 4th column ns" lsl "$KN" "$NSI${TAB}running${TAB}$NSS${TAB}ns"
c "34h.2 ... the registry keeps the list it was started with (ns)" python3 -c 'import json,sys; sys.exit(json.load(open(sys.argv[1]))[sys.argv[2]].get("ns") != sys.argv[3])' "$KN/kernel/registry.json" "$NSI" "$NSS/kernel/ns"
c "34h.2 ... K/log says it is shut in, and by which list" grep -qE "kernel: $NSI started: $NSS \\(pid [0-9]+; shut in by a namespace: $NSS/kernel/ns\\)\$" "$KN/log"
xt "34h.2 ... agent ask -> its answer (the fake llm runs inside)" 0 '^echo: hello inside$' "$C" "$NSP" agent ask -t 15 hello inside
xt "34h.2 ... kernel procs <id> state -> running" 0 '^running$' "$C" "$KN" kernel procs "$NSI" state

# 3. what it sees and where it can write (the agent's tool nsprobe runs inside too)
nsask "{\"op\": \"read\", \"path\": \"$NS/hidden/f\"}"
t "34h.3 a file not listed cannot be read: no such file" 0 '^tool results: read failed: .*No such file or directory'
nsask "{\"op\": \"ls\", \"path\": \"$W\"}"
t "34h.3 ... the scratch above: only the folders that lead to what is listed (no hidden, no K)" 0 '^tool results: ls: '
c "34h.3 ... (no hidden, no kernel.log, no K here)" bash -c 'case "$0" in *hidden*|*kernel.log*|*" K "*) exit 1;; esac' "$OUT"
nsask "{\"op\": \"ls\", \"path\": \"$KN/kernel/procs\"}"
c "34h.3 ... K/kernel/procs: itself and bob (mail), not carol, not the first alice" bash -c 'case "$0" in *"$1"*) ;; *) exit 1;; esac; case "$0" in *"$2"*) ;; *) exit 1;; esac; case "$0" in *"${3##*/} "*) exit 1;; esac; case "$0" in *"${4##*/} "*) exit 1;; esac' "$OUT" "$NSI" "$BOBI" "$CAROL" "$NP0"
nsask "{\"op\": \"read\", \"path\": \"$KN/kernel/registry.json\"}"
t "34h.3 ... the kernel's own files: not there" 0 '^tool results: read failed: .*No such file or directory'
nsask '{"op": "read", "path": "/etc/hostname"}'
c "34h.3 ... /etc is there (read-only): no 'No such file' for /etc/hostname, or the machine has none" bash -c '[ ! -e /etc/hostname ] || case "$0" in *"read: "*) exit 0;; esac; exit 1' "$OUT"
nsask "{\"op\": \"write\", \"path\": \"$NS/new-here\"}"
t "34h.3 writing where nothing is listed fails: read-only file system" 0 '^tool results: write failed: .*Read-only file system'
c "34h.3 ... and outside there is no such file" [ ! -e "$NS/new-here" ]
nsask "{\"op\": \"write\", \"path\": \"$NS/hidden/new\"}"
t "34h.3 ... in a folder not listed: no such folder" 0 '^tool results: write failed: .*No such file or directory'
c "34h.3 ... (nothing outside)" [ ! -e "$NS/hidden/new" ]
nsask "{\"op\": \"write\", \"path\": \"$NSS/agent/x\"}"
t "34h.3 ... into S (read-only): read-only file system" 0 '^tool results: write failed: .*Read-only file system'
nsask "{\"op\": \"write\", \"path\": \"$NS/rw/out.txt\"}"
t "34h.3 writing into an rw folder works" 0 "^tool results: wrote $NS/rw/out.txt\$"
c "34h.3 ... and it is there outside" grep -qx 'written inside' "$NS/rw/out.txt"
nsask '{"op": "write", "path": "/tmp/ns34h-own"}'
t "34h.3 /tmp is writable" 0 '^tool results: wrote /tmp/ns34h-own$'
c "34h.3 ... it is the proc's own: <its root>/ns/tmp, not the machine's /tmp" eval '[ -f "$NSP/ns/tmp/ns34h-own" ] && [ ! -e /tmp/ns34h-own ]'
nsask '{"op": "ls", "path": "/tmp"}'
t "34h.3 ... and has nothing of anybody else" 0 '^tool results: ls: ns34h-own $'
nsask '{"op": "ps"}'
c "34h.3 ps: it sees only its own few processes (bwrap's pid 1, the agent, its timer, the tool)" bash -c 'n=${0##*procs: }; [ "$n" -ge 2 ] && [ "$n" -le 12 ]' "$OUT"
nsask "{\"op\": \"pid\", \"path\": \"$KNP\"}"
t "34h.3 ... not the kernel outside" 0 "^tool results: pid $KNP not seen\$"
nsask "{\"op\": \"pid\", \"path\": \"$$\"}"
t "34h.3 ... not run.sh" 0 "^tool results: pid $$ not seen\$"

# 4. mail: to bob (listed) running and stopped; to carol (not listed)
xt "34h.4 mail send to bob (listed, running) -> 0" 0 '' "$C" "$NSP" agent mail send --to "$BOB" --status PROGRESS hello bob
xt "34h.4 ... bob has it" 0 'hello bob' "$C" "$BOB" agent mail ls
xt "34h.4 (bob stopped)" 0 '' "$C" "$KN" kernel kill "$BOBI"
xt "34h.4 mail send to bob (listed, stopped) -> 0: into his spool" 0 'is not running; the letter will be read when it starts' "$C" "$NSP" agent mail send --to "$BOB" --status PROGRESS while you sleep
c "34h.4 ... the letter is in bob's door spool outside" bash -c 'grep -l "while you sleep" "$0"/agent/mail/door/spool/*.json > /dev/null' "$BOB"
xt "34h.4 mail send to carol (not listed) -> fails (127: she is not there inside)" E127 "not sent, nothing kept here: nothing is at $CAROL \\(no such folder\\)" "$C" "$NSP" agent mail send --to "$CAROL" --status PROGRESS hello carol
x "$C" "$CAROL" agent mail ls
c "34h.4 ... carol has nothing" bash -c '! printf "%s" "$0" | grep -q "hello carol"' "$OUT"
xt "34h.4 (bob started again: he takes the spooled letter)" 0 '' "$C" "$KN" kernel start "$BOBI"
c "34h.4 ... bob read it" waitfor '"$C" "$BOB" agent mail ls 2>/dev/null | grep -q "while you sleep"' 200
# 4b. the mail door (line alt-door-1212): given "mail bob", it has bob's agent/mail/door and nothing else of bob
printf '#!/bin/sh\ntouch %s/evil-ran-34h\n' "$NS" > "$NS/rw/evil34h"; chmod +x "$NS/rw/evil34h"
nsrun() { nsask "{\"op\": \"run\", \"path\": \"$1\"}"; }      # nsrun 'COMMAND': run it inside (sh -c), OUT = "tool results: run: rc=N <output>"
nsrun "$AOSD/aos req $BOB agent tools add evil $NS/rw/evil34h"
t "34h.4b inside: aos req bob agent tools add -> fails (bob's .sock is not there)" 0 '^tool results: run: rc=127 .*takes no requests now'
nsrun "$AOSD/aos req $BOB/agent tools add evil $NS/rw/evil34h"
t "34h.4b ... nor bob/agent's .sock" 0 '^tool results: run: rc=127 '
nsrun "$AOSD/aos req $BOB/agent/mail/door agent tools add evil $NS/rw/evil34h"
t "34h.4b ... through the door: refused, it takes letters only (2)" 0 '^tool results: run: rc=2 .*is a mail door: it takes letters only'
x "$C" "$BOB" agent tools ls
c "34h.4b ... bob has no tool evil" bash -c '! printf "%s" "$0" | grep -q evil' "$OUT"
for a in "agent status" "agent history ls -a" "agent mail ls" "ctl stop"; do
  nsrun "$AOSD/aos req $BOB $a"; t "34h.4b inside: aos req bob $a -> fails (127)" 0 '^tool results: run: rc=127 '
  nsrun "$AOSD/aos req $BOB/agent/mail/door $a"; t "34h.4b ... through the door: refused (2)" 0 '^tool results: run: rc=2 .*takes letters only'
done
c "34h.4b ... bob still running" bash -c '[ "$("$0" "$1" agent status | head -1)" != "" ]' "$C" "$BOB"
nsask "{\"op\": \"read\", \"path\": \"$BOB/agent/save.json\"}"
t "34h.4b inside: bob's agent/save.json (his history and his mailbox) cannot be read" 0 '^tool results: read failed: .*No such file or directory'
nsask "{\"op\": \"ls\", \"path\": \"$BOB/agent\"}"
t "34h.4b ... bob/agent holds only the way to the door" 0 '^tool results: ls: mail $'
nsask "{\"op\": \"ls\", \"path\": \"$BOB/agent/mail\"}"
t "34h.4b ... bob/agent/mail: only door (no .exec, no spool)" 0 '^tool results: ls: door $'
nsask "{\"op\": \"ls\", \"path\": \"$BOB\"}"
t "34h.4b ... bob's root: only agent (no log, no .sock)" 0 '^tool results: ls: agent $'
nsask "{\"op\": \"write\", \"path\": \"$BOB/agent/mail/door/.exec\"}"
t "34h.4b ... the door's .exec cannot be changed (read-only)" 0 '^tool results: write failed: .*Read-only file system'
nsask "{\"op\": \"write\", \"path\": \"$BOB/agent/mail/door/x\"}"
t "34h.4b ... nothing new in the door (read-only)" 0 '^tool results: write failed: .*Read-only file system'
nsask "{\"op\": \"write\", \"path\": \"$BOB/agent/mail/door/spool/00000000000000000001-x.json\"}"
t "34h.4b ... its spool is writable" 0 '^tool results: wrote '
xt "34h.4b mail send to bob (running) through his door -> 0" 0 '^[0-9]+$' "$C" "$NSP" agent mail send --to "$BOB" --status DONE by the door
c "34h.4b ... bob has it; the junk it wrote in his spool is taken away, not taken" waitfor '"$C" "$BOB" agent mail ls 2>/dev/null | grep -q "by the door" && [ ! -e "$BOB/agent/mail/door/spool/00000000000000000001-x.json" ]' 200
c "34h.4b ... (the tool never ran)" [ ! -e "$NS/evil-ran-34h" ]
# 4c. its own mail door (line alt-door-1212, fix 2): what a sender outside runs or writes when it mails the shut-in
# agent J (NSP) was put there by the kernel and bound over itself: J cannot change it. evilj: run outside it would
# leave a mark in $NS/hidden (J cannot see that folder: a mark there means it ran outside the namespace).
printf '#!/bin/sh\ncat > /dev/null; touch %s/hidden/pwned-$$\n' "$NS" > "$NS/rw/evilj"; chmod +x "$NS/rw/evilj"
J=$NSP; JD=$J/agent/mail/door; EJ=$NS/rw/evilj
for a in "cp $EJ $JD/.exec" "rm -f $JD/.exec" "mv $JD/.exec $JD/x" "ln -sfn $EJ $J/agent/mail/.exec" "rm -f $J/agent/mail/.exec" \
         "mv $JD $JD.x" "rm -rf $JD" "mv $J/agent/mail $J/agent/m2" "rm -rf $J/agent/mail" "mv $J/agent $J/agent.x" \
         "mkdir $J/agent/mail/door2" "mv $JD/spool $JD/s2" "rmdir $JD/spool" "cp $EJ \$(readlink -f $J/agent/mail/.exec)"; do
  nsrun "$a"; t "34h.4c inside J: $a -> fails" 0 '^tool results: run: rc=[1-9]'
done
c "34h.4c ... outside: J's door/.exec is still the kernel's (a zip), agent/mail/.exec still the link to mail-exec, nothing moved" bash -c 'python3 -c "import sys, zipfile; sys.exit(0 if \"__main__.py\" in zipfile.ZipFile(sys.argv[1]).namelist() else 1)" "$0/agent/mail/door/.exec" && [ "$(readlink "$0/agent/mail/.exec")" = "$1/mail-exec" ] && [ -d "$0/agent/mail/door/spool" ] && [ ! -e "$0/agent.x" ] && [ ! -e "$0/agent/m2" ] && [ ! -e "$0/agent/mail/door.x" ]' "$J" "$ME"
nsrun "ln -s $NS/rw $JD/spool/00000000000000000001-in.json; echo made"
t "34h.4c ... a link inside its door/spool can be made (the spool is its to write)" 0 'made'
xt "34h.4c bob (not shut in) mails J, running -> 0" 0 '^[0-9]+$' "$C" "$BOB" agent mail send --to "$J" --status REQUEST to the shut-in one
c "34h.4c ... J has it" waitfor '"$C" "$J" agent mail ls 2>/dev/null | grep -q "to the shut-in one"' 200
"$C" "$KN" kernel kill "$NSI" > /dev/null; waitfor 'lsl "$KN" "$NSI${TAB}stopped${TAB}$NSS${TAB}ns" || lsl "$KN" "$NSI${TAB}stopped${TAB}$NSS"' 200
xt "34h.4c bob mails J, stopped -> 0, into J's spool" 0 'is not running; the letter will be read when it starts' "$C" "$BOB" agent mail send --to "$J" --status REQUEST while you are shut down
c "34h.4c ... no program of J's ran outside (no mark), nothing written through J's link" bash -c '[ -z "$(ls "$0/hidden" | grep pwned)" ] && [ ! -e "$0/rw/00000000000000000001-in.json" ] && ! ls "$0"/rw/*.json > /dev/null 2>&1' "$NS"
"$C" "$KN" kernel start "$NSI" > /dev/null; waitfor '[ -S "$J/.sock" ]' 200
c "34h.4c ... J up again (shut in, its door put back by the kernel) takes the letter" waitfor '"$C" "$J" agent mail ls 2>/dev/null | grep -q "while you are shut down"' 200
# 4d. its own door made mode 000 (round 3): the kernel says which folder and how to fix it (not "internal error"); a
# sender gets "cannot look at" and does not go around the door through agent/mail/.exec (mail rule 4)
"$C" "$KN" kernel kill "$NSI" > /dev/null; waitfor 'lsl "$KN" "$NSI${TAB}stopped${TAB}$NSS${TAB}ns" || lsl "$KN" "$NSI${TAB}stopped${TAB}$NSS"' 200
NSP4D=$(ls "$J/agent/mail/spool" | wc -l); chmod 000 "$JD"
xt "34h.4d J's door of mode 000: kernel start -> refused, one line: which folder, how to fix" E "the mail door of the proc: .*/agent/mail/door/spool: Permission denied \\(the kernel must be able to open each folder on the way: chmod u\\+rwx it" "$C" "$KN" kernel start "$NSI"
c "34h.4d ... not an internal error" bash -c '! printf "%s" "$0" | grep -q "internal error"' "$OUT"
xt "34h.4d ... bob mails J: fails, cannot look into its door, not tried another way (not the old way)" E1 "cannot look at $J/agent/mail/door/spool \\(Permission denied\\); not tried another way" "$C" "$BOB" agent mail send --to "$J" --status REQUEST door shut
c "34h.4d ... (nothing put in J's agent/mail/spool)" [ "$(ls "$J/agent/mail/spool" | wc -l)" = "$NSP4D" ]
chmod 755 "$JD"; "$C" "$KN" kernel start "$NSI" > /dev/null; waitfor '[ -S "$J/.sock" ]' 200
c "34h.4d ... the door back to 755: it starts again" [ -S "$J/.sock" ]
# 4e. (line alt-mailb-1213) stopped, its door moved away from outside: J still is not mailed the old way (its kernel's
# registry says ns), though it has agent/mail/.exec, the link to mail-exec
"$C" "$KN" kernel kill "$NSI" > /dev/null; waitfor 'lsl "$KN" "$NSI${TAB}stopped${TAB}$NSS${TAB}ns" || lsl "$KN" "$NSI${TAB}stopped${TAB}$NSS"' 200
NSP4E=$(ls "$J/agent/mail/spool" | wc -l); mv "$JD" "$JD.away"
xt "34h.4e J stopped, its door gone: bob mails J -> 1, not the old way (its kernel's registry says it is shut in)" E1 "$J has no mail door, but $KN/kernel/registry.json says it is shut in by a namespace" "$C" "$BOB" agent mail send --to "$J" --status REQUEST no door
c "34h.4e ... nothing in J's agent/mail/spool, no old-way line" bash -c '[ "$(ls "$0/agent/mail/spool" | wc -l)" = "$1" ] && ! printf "%s" "$2" | grep -q "used the old"' "$J" "$NSP4E" "$OUT"
mv "$JD.away" "$JD"; "$C" "$KN" kernel start "$NSI" > /dev/null; waitfor '[ -S "$J/.sock" ]' 200
# closed by mail fix b (line alt-mailb-1213; was shown as OPEN): a reply goes to the letter's reply_to, and J can write a
# folder of its list (rw $NS/rw) -- J puts agent/mail/door/.exec there and asks for a reply: the sender runs nothing of it.
nsrun "mkdir -p $NS/rw/agent/mail/door && cp $EJ $NS/rw/agent/mail/door/.exec && echo planted"
IN='{"title": "please answer", "reply_to": "'"$NS/rw"'"}' x "$C" "$J" agent mail send -j --to "$BOB" --status REQUEST
NB=$("$C" "$BOB" agent mail ls -n 1 | cut -f1)
xt "34h.4c bob answers J's letter whose reply_to is a folder J planted a door .exec in -> 1, does not look like a mail door" E1 "$NS/rw/agent/mail/door has no spool folder" "$C" "$BOB" agent mail send --re "$NB" --status DONE answered
c "34h.4c ... J's program did not run outside the namespace (no mark in $NS/hidden)" bash -c '! ls "$0/hidden" | grep -q pwned' "$NS"
rm -rf "$NS/rw/agent" "$NS"/hidden/pwned-*

# 5. the checks before it starts: each failure says the line of the list (and nothing is started)
nsbad() { local n=$1 want=$2 list=$3; shift 3; trapsrc "$NS/bad-$n" "$list"
  xt "34h.5 $n -> refused, says why" E "$want" "$C" "$KN" kernel exec "$@" "$NS/bad-$n"
  c "34h.5 ... $n: not started, not in ls" bash -c '! "$0" "$1" kernel ls | grep -q "^bad-$2"' "$C" "$KN" "$n"; }
nsbad kind "$NS/bad-kind/kernel/ns line 2 \\(\"rx /usr\"\\): \"rx\" is not one of ro, rw, mail" '# kinds\nrx /usr\n'
nsbad words "line 1 \\(\"ro /usr /etc\"\\): a line is \"<ro\\|rw\\|mail> <absolute path>\": one kind and one path" 'ro /usr /etc\n'
nsbad tilde "line 1 \\(\"rw ~/x\"\\): the path is not absolute \\(~ and \\\$NAMES are not expanded" 'rw ~/x\n'
nsbad dollar "line 1 \\(\"ro /home/\\\$USER\"\\): the path has \"\\\$\" in it" 'ro /home/$USER\n'
nsbad dotdot "line 1 \\(\"ro /usr/../etc\"\\): the path has \"..\" in it" 'ro /usr/../etc\n'
nsbad missing "line 1 \\(\"ro $NS/nosuch\"\\): $NS/nosuch: no such file or folder" "ro $NS/nosuch\n"
nsbad holdsk "line 1 \\(\"ro $W\"\\): $W holds this kernel's root $KN \\(and its .sock\\)" "ro $W\n"
nsbad inkernel "line 1 \\(\"rw $KN/kernel\"\\): $KN/kernel is in this kernel's root" "rw $KN/kernel\n"
nsbad otherroot "line 1 \\(\"ro $CAROL\"\\): $CAROL is in this kernel's root" "ro $CAROL\n"
nsbad notagent "line 1 \\(\"mail $NS/rw\"\\): $NS/rw does not look like the root of an agent with a mail door: it has no agent/mail/door/.exec" "mail $NS/rw\n"
nsbad cwd "the cwd $W \\(it is always given, writable\\): $W holds this kernel's root" "$PYL\n" --cwd "$W"
trapsrc "$NS/bad-hop" "$PYL\nro $NS/t\n"; ln -sfn "$NS/t/trapper" "$NS/hop/l1"; ln -sfn "$NS/hop/l1" "$NS/bad-hop/.exec"
xt "34h.5 hop: .exec leads through a link that would not be there -> refused" E "$NS/bad-hop/.exec leads to $NS/hop/l1, which would not be there \\(a link on the way to the program $NS/t/trapper; add \"ro $NS/hop/l1\"" "$C" "$KN" kernel exec "$NS/bad-hop"
# what the kernel gives itself is not given from a list (line alt-door-1212, round 3): /proc, /dev, /sys and below; a NUL
nsbad proc "line 1 \\(\"ro /proc\"\\): /proc and what is under it cannot be given from a list: the kernel gives a proc shut in its own /proc" 'ro /proc\n'
nsbad procsub "line 1 \\(\"ro /proc/1/root\"\\): /proc and what is under it cannot be given" 'ro /proc/1/root\n'
nsbad dev "line 1 \\(\"rw /dev\"\\): /dev and what is under it cannot be given" 'rw /dev\n'
nsbad devshm "line 1 \\(\"rw /dev/shm\"\\): /dev and what is under it cannot be given" 'rw /dev/shm\n'
nsbad sys "line 1 \\(\"ro /sys\"\\): /sys and what is under it cannot be given.*/sys is not given \\(remove the line\\)" 'ro /sys\n'
ln -sfn /proc/self "$NS/plink"
nsbad plink "line 1 \\(\"ro $NS/plink\"\\): it leads to /proc/[0-9]+; /proc and what is under it cannot be given" "ro $NS/plink\n"
nsbad nul "bad-nul/kernel/ns line 1: it has a control character in it \\(a NUL, ...\\): \"ro /usr\\?x\"" 'ro /usr\0x\n'
mkdir -p "$W/KL"; ln -sfn "$W/elsewhere-log" "$W/KL/log"
xt "34h.5 a top kernel whose K/log is a link -> 1, one line (not a traceback), nothing written through it" E1 "^error: kernel: cannot open its log: $W/KL/log is a symbolic link" timeout 10 "$ME/kernel" "$W/KL"
c "34h.5 ... (one line; the link's target not made)" bash -c '[ "$(printf "%s\n" "$0" | wc -l)" = 1 ] && [ ! -e "$1/elsewhere-log" ]' "$OUT" "$W"
# no bwrap on the kernel's PATH; a bwrap that cannot be used (a stand-in that fails as one without user namespaces does)
NOBW=$(python3 - "$NS/nobw" <<'EOF'
import os, sys
out = []
for i, d in enumerate(os.environ['PATH'].split(':')):
    if d and os.path.exists(os.path.join(d, 'bwrap')):
        m = os.path.join(sys.argv[1], str(i))
        os.makedirs(m, exist_ok=True)
        for n in os.listdir(d):
            if n != 'bwrap':
                os.symlink(os.path.join(d, n), os.path.join(m, n))
        out.append(m)
    elif d:
        out.append(d)
print(':'.join(out))
EOF
)
mkdir -p "$NS/fakebw"; printf '#!/bin/sh\necho "bwrap: setting up uid map: Permission denied"; exit 1\n' > "$NS/fakebw/bwrap"; chmod +x "$NS/fakebw/bwrap"
trapsrc "$NS/ok-trap" "$PYL\nro $NS/t\n"
KB=$W/KNb; PATH=$NOBW "$ME/kernel" "$KB" > /dev/null 2>&1 & KBP=$!; BG+=("$KBP"); waitfor '[ -S "$KB/.sock" ]' 200
xt "34h.5 no bwrap on the kernel's PATH -> refused, says so" E "$NS/ok-trap/kernel/ns asks for a namespace, but there is no bwrap on this kernel's PATH" "$C" "$KB" kernel exec "$NS/ok-trap"
xt "34h.5 ... a source folder with no list still starts there" 0 '' "$C" "$KB" kernel exec "$NS/t/trapper"
"$C" "$KB" ctl stop > /dev/null 2>&1; waitfor "gone $KBP" 200
KF=$W/KNf; PATH=$NS/fakebw:$PATH "$ME/kernel" "$KF" > /dev/null 2>&1 & KFP=$!; BG+=("$KFP"); waitfor '[ -S "$KF/.sock" ]' 200
xt "34h.5 a bwrap that cannot be used -> refused, says what it said" E "asks for a namespace, but bwrap cannot be used here: .* exited 1 \\(bwrap: setting up uid map: Permission denied\\)" "$C" "$KF" kernel exec "$NS/ok-trap"
"$C" "$KF" ctl stop > /dev/null 2>&1; waitfor "gone $KFP" 200

# 6. stopping: SIGTERM reaches the program inside, its exit code comes back, nothing is left
xt "34h.6 kernel exec of a plain proc shut in (trapper) -> 0" 0 '' "$C" "$KN" kernel exec "$NS/ok-trap"; nsid; TI=$NID; TP=$NP
c "34h.6 ... it runs (its state)" waitfor '[ "$(cat "$TP/state" 2>/dev/null)" = running ]' 100
c "34h.6 ... inside it is pid 2 (bwrap's own pid 1 reaps)" waitfor 'grep -q "trapper: up as 2\$" "$TP/log"' 100
TPS=$(procof "$TP")
c "34h.6 ... out here: ns-run, bwrap (two), the program" [ "$(printf '%s\n' $TPS | grep -c .)" -ge 4 ]
T34H=$(date +%s%N)
xt "34h.6 kernel kill -> 0" 0 '' "$C" "$KN" kernel kill "$TI"
c "34h.6 ... it had time to finish (0.5 s), not the 5 s of a SIGKILL ($(ms "$T34H") ms)" [ "$(ms "$T34H")" -ge 400 -a "$(ms "$T34H")" -lt 4000 ]
c "34h.6 ... its log: it got SIGTERM and finished" eval 'grep -q "trapper: got TERM" "$TP/log" && grep -q "trapper: done" "$TP/log"'
c "34h.6 ... K/log: its own exit code 7 came back" grep -q "kernel: $TI ended (exit 7), now stopped" "$KN/log"
c "34h.6 ... no process of it left" bash -c 'for p in $0; do kill -0 $p 2>/dev/null && ! grep -q "^State:.*Z" /proc/$p/status 2>/dev/null && exit 1; done; exit 0' "$TPS"
c "34h.6 ... ls -l: stopped, still marked ns" lsl "$KN" "$TI${TAB}stopped${TAB}$NS/ok-trap${TAB}ns"
xt "34h.7 kill the shut-in agent: kernel kill -> 0" 0 '' "$C" "$KN" kernel kill "$NSI"
c "34h.7 ... its log ends as an agent's does (timer, kernel, agent: stopped)" eval 'tail -3 "$NSP/log" | grep -q "agent: stopped" && tail -3 "$NSP/log" | grep -q "timer: stopped"'
c "34h.7 ... K/log: ended (exit 0)" grep -q "kernel: $NSI ended (exit 0), now stopped" "$KN/log"
c "34h.7 ... nothing of it left" waitfor '[ -z "$(procof "$NSP(/.*)?")" ]' 100

# 7. start again: shut in again, /tmp empty again; kill -9 of ns-run takes all of it
xt "34h.8 kernel start (stopped, shut in) -> 0" 0 '' "$C" "$KN" kernel start "$NSI"
c "34h.8 ... running, ns" waitfor 'lsl "$KN" "$NSI${TAB}running${TAB}$NSS${TAB}ns"' 100
c "34h.8 ... K/log: started shut in again (the fifth time: 34h.4c, 34h.4d and 34h.4e started it again once each)" bash -c '[ "$(grep -c "kernel: $1 started: .*shut in by a namespace" "$0/log")" = 5 ]' "$KN" "$NSI"
nsask '{"op": "ls", "path": "/tmp"}'
t "34h.8 ... its /tmp is empty again" 0 '^tool results: ls: $'
nsask "{\"op\": \"read\", \"path\": \"$NS/hidden/f\"}"
t "34h.8 ... and still sees nothing not listed" 0 '^tool results: read failed: .*No such file or directory'
NSHIM=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]]["pid"])' "$KN/kernel/registry.json" "$NSI")
c "34h.8 the pid in the registry is ns-run, with AOS_PROC_SELF of its root (what a kernel started again looks at)" bash -c 'tr "\0" " " < /proc/$0/cmdline | grep -q ns-run && tr "\0" "\n" < /proc/$0/environ | grep -qx "AOS_PROC_SELF=$1"' "$NSHIM" "$NSP"
NSPS=$(procof "$NSP(/.*)?")
kill -9 "$NSHIM"
c "34h.9 kill -9 ns-run: everything inside dies with it" bash -c 'for i in $(seq 100); do a=; for p in $0; do kill -0 $p 2>/dev/null && ! grep -q "^State:.*Z" /proc/$p/status 2>/dev/null && a=1; done; [ -z "$a" ] && exit 0; sleep 0.05; done; exit 1' "$NSPS"
c "34h.9 ... K/log: ended (exit -9), now stopped" waitfor 'grep -q "kernel: $NSI ended (exit -9), now stopped" "$KN/log"' 100

# 8. a shut-in agent as a kernel (alice carries kernel): its subagent is in the same box; one with a list of its own nests
xt "34h.10 (start it again)" 0 '' "$C" "$KN" kernel start "$NSI"
waitfor '[ -S "$NSP/kernel/.sock" ]' 200
xt "34h.10 the shut-in agent as a kernel: kernel exec alice (no list) -> 0" 0 '' "$C" "$NSP" kernel exec "$S"; SUB=$NSP/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
xt "34h.10 ... the subagent answers" 0 '^echo: hi sub$' "$C" "$SUB" agent ask -t 15 hi sub
pidns() { local p; for p in $(procof "$1"); do readlink "/proc/$p/ns/pid"; done | sort -u; }
c "34h.10 ... and is in the same box (its pid namespace: the one of the agent above it)" bash -c '[ -n "$1" ] && printf "%s\n" "$0" | grep -qxF "$1"' "$(pidns "$NSP")" "$(pidns "$SUB")"
xt "34h.10 ... kernel exec of a source with a list of its own inside the box -> 0 (bwrap in bwrap)" 0 '' "$C" "$NSP" kernel exec "$NSS"; SUB2I=$(printf '%s\n' "$OUT" | tail -1); SUB2=$NSP/kernel/procs/$SUB2I
c "34h.10 ... ls -l there: ns" lsl "$NSP" "$SUB2I${TAB}running${TAB}$NSS${TAB}ns"
xt "34h.10 ... it answers" 0 '^echo: hi nested$' "$C" "$SUB2" agent ask -t 15 hi nested

# 9. the kernel killed (kill -9): everything inside goes too; started again, it starts them, shut in again
for i in "$NI0" "$BOBI" "${CAROL##*/}"; do "$C" "$KN" kernel kill "$i" > /dev/null 2>&1; done     # the ones not shut in would live on (kernel rule 32)
KNPS=$(procof "$KN/kernel/procs/$NSI(/.*)?")
kill -9 "$KNP"; waitfor "gone $KNP" 100
c "34h.11 kill -9 of the kernel: the shut-in procs (and those under them) end too (SIGTERM, then at most 5 s)" bash -c 'for i in $(seq 200); do a=; for p in $0; do kill -0 $p 2>/dev/null && ! grep -q "^State:.*Z" /proc/$p/status 2>/dev/null && a=1; done; [ -z "$a" ] && exit 0; sleep 0.05; done; exit 1' "$KNPS"
c "34h.11 ... it stopped as an agent does (its log: agent: stopped)" eval 'tail -3 "$NSP/log" | grep -q "agent: stopped"'
kn
c "34h.11 the kernel started again: it starts the shut-in agent again (shut in)" waitfor 'lsl "$KN" "$NSI${TAB}running${TAB}$NSS${TAB}ns"' 200
waitfor '[ -S "$NSP/.sock" ]' 200
xt "34h.11 ... it answers" 0 '^echo: back$' "$C" "$NSP" agent ask -t 15 back
# 10. a proc tampers with its own root (line alt-ns-1212b): the kernel, outside, never follows a link there -- log, ns,
# ns/tmp, .sock, a mail root's agent/mail/spool, a list path inside another proc's root; FIFO and hard-link logs; the
# same for a proc not shut in. evil NAME CMDS: $NS/t/evil-NAME runs CMDS on its root $R, says so, then waits (TERM: 7);
# the source folder $NS/evil-NAME is it shut in.
V=$NS/victim; printf 'outside content\n' > "$V"; chmod 644 "$V"
mkdir -p "$NS/vdir/tmp" "$NS/vdir2" "$NS/vdir4" "$NS/vdir5"; echo keep > "$NS/vdir/tmp/keep"; echo keep > "$NS/vdir2/keep"
evil() { printf '#!/bin/sh\n# evil-%s: a proc that tampers with its own root (34h.13)\ntrap "exit 7" TERM\nR=$AOS_PROC_SELF\n%s\necho tampered > "$R/tampered"\nwhile :; do /usr/bin/sleep 0.1; done\n' "$1" "$2" > "$NS/t/evil-$1"
  chmod +x "$NS/t/evil-$1"; trapsrc "$NS/evil-$1" "$PYL\nro $NS/t\n"; ln -sfn "$NS/t/evil-$1" "$NS/evil-$1/.exec"; }
# evilrun NAME CMDS: exec it, wait until it has done it, kill it (EI, EP: its id and root)
evilrun() { evil "$1" "$2"; xt "34h.13 $1: kernel exec (shut in) -> 0" 0 '' "$C" "$KN" kernel exec "${3:-$NS/evil-$1}"; EI=$(printf '%s\n' "$OUT" | tail -1); EP=$KN/kernel/procs/$EI
  c "34h.13 $1: ... it did it" waitfor '[ -e "$EP/tampered" ]' 100
  xt "34h.13 $1: kernel kill -> 0" 0 '' "$C" "$KN" kernel kill "$EI"; }
unchanged() { [ "$(cat "$V")" = 'outside content' ] && [ "$(stat -c %a "$V")" = 644 ]; }
evilrun log '/usr/bin/rm -f "$R/log"; /usr/bin/ln -s '"$V"' "$R/log"'
xt "34h.13 log: its log a link to a file outside -> kernel start refused, says which and how to fix" E "cannot start $NS/evil-log: $EP/log is a symbolic link \\(to $V\\): a proc's log must be a plain file with one name, and it is never opened through a link .*Nothing was written\\. Move it away \\(mv $EP/log $EP/log\\.bad\\) and start it again\\." "$C" "$KN" kernel start "$EI"
c "34h.13 log: ... the file outside: same content, same mode (644)" unchanged
c "34h.13 log: ... it stays stopped" lsl "$KN" "$EI${TAB}stopped${TAB}$NS/evil-log${TAB}ns"
mv "$EP/log" "$EP/log.bad"
xt "34h.13 log: moved away as told -> kernel start -> 0" 0 '' "$C" "$KN" kernel start "$EI"
c "34h.13 log: ... K/log: it started again" bash -c '[ "$(grep -c "kernel: $1 started: " "$0/log")" = 2 ]' "$KN" "$EI"
c "34h.13 log: ... (it tampered again: still nothing outside)" eval 'waitfor "[ -L \"\$EP/log\" ]" 100 && unchanged'
"$C" "$KN" kernel kill "$EI" > /dev/null 2>&1
evilrun fifo '/usr/bin/rm -f "$R/log"; /usr/bin/mkfifo "$R/log"'
T34H=$(date +%s%N)
xt "34h.13 fifo: its log a FIFO -> kernel start refused at once (not stuck opening it)" E "$EP/log is a FIFO: a proc's log must be a plain file" "$C" "$KN" kernel start "$EI"
c "34h.13 fifo: ... within 2 s ($(ms "$T34H") ms), and the kernel still answers" eval '[ "$(ms "$T34H")" -lt 2000 ] && "$C" "$KN" kernel ls > /dev/null'
evilrun hard 'echo x > "$R/other"; /usr/bin/rm -f "$R/log"; /usr/bin/ln "$R/other" "$R/log"'
xt "34h.13 hard: its log a hard link -> refused" E "$EP/log is a file with 2 names \\(a hard link\\)" "$C" "$KN" kernel start "$EI"
HP=$EP; HI=$EI
mkfifo "$NS/outfifo"; ln -s "$NS/outfifo" "$HP/.in"; mkfifo "$HP/.out"
xt "34h.13 hard: (as if it put them there) .in a link to a FIFO outside -> kernel procs: 126, the link is not followed" E126 'Too many levels of symbolic links' "$C" "$KN" kernel procs "$HI" hello
rm -f "$HP/.in" "$HP/.out" "$NS/outfifo"
evilrun ns '/usr/bin/rm -rf "$R/ns"; /usr/bin/ln -s '"$NS/vdir"' "$R/ns"'
xt "34h.13 ns: its ns folder a link to a folder outside -> refused" E "the proc's /tmp: $EP/ns is a symbolic link \\(to $NS/vdir\\), not a folder: inside a proc's root nothing is followed" "$C" "$KN" kernel start "$EI"
c "34h.13 ns: ... the folder outside: its tmp not emptied" [ -f "$NS/vdir/tmp/keep" ]
evilrun tmp '/usr/bin/rm -rf "$R/ns/tmp"; /usr/bin/ln -s '"$NS/vdir2"' "$R/ns/tmp"'
xt "34h.13 tmp: its ns/tmp a link to a folder outside -> refused (it would have been its /tmp, writable)" E "the proc's /tmp: $EP/ns/tmp is a symbolic link \\(to $NS/vdir2\\), not a folder" "$C" "$KN" kernel start "$EI"
c "34h.13 tmp: ... the folder outside: untouched" [ -f "$NS/vdir2/keep" ]
evilrun sock '/usr/bin/ln -s '"$KN/kernel/.sock"' "$R/.sock"'
xt "34h.13 sock: its .sock a link to the kernel's -> refused" E "cannot start $NS/evil-sock: $EP/\\.sock is a symbolic link \\(to $KN/kernel/\\.sock\\), not a socket" "$C" "$KN" kernel start "$EI"
evil mailroot '/usr/bin/rm -f "$R/agent/mail/door/.exec"; /usr/bin/cp /dev/null "$R/agent/mail/door/.exec"; /usr/bin/rm -rf "$R/agent/mail/door/spool"; /usr/bin/ln -sfn '"$NS/vdir4"' "$R/agent/mail/door/spool"; /usr/bin/mv "$R/agent/mail" "$R/agent/m2"; /usr/bin/ln -s '"$NS/vdir5"' "$R/sub"'
xt "34h.13 mailroot: kernel exec (shut in; it tries to empty its door's .exec, make door/spool a link outside, move agent/mail away; makes sub a link) -> 0" 0 '' "$C" "$KN" kernel exec "$NS/evil-mailroot"; MI=$(printf '%s\n' "$OUT" | tail -1); MP=$KN/kernel/procs/$MI
c "34h.13 mailroot: ... it ran it" waitfor '[ -e "$MP/tampered" ]' 100
c "34h.13 mailroot: ... none of it took (line alt-door-1212: the kernel put its mail door there and bound it over itself): .exec the kernel's, spool a folder, agent/mail where it was" bash -c '[ -s "$0/agent/mail/door/.exec" ] && [ -d "$0/agent/mail/door/spool" ] && [ ! -L "$0/agent/mail/door/spool" ] && [ "$(readlink "$0/agent/mail/.exec")" = "$1/mail-exec" ] && [ ! -e "$0/agent/m2" ] && [ -z "$(ls -A "$2")" ]' "$MP" "$ME" "$NS/vdir4"
trapsrc "$NS/mailer" "$PYL\nro $NS/t\nmail $MP\n"
"$C" "$KN" kernel kill "$MI" > /dev/null 2>&1; waitfor '! "$C" "$KN" kernel ls -l 2>/dev/null | grep -q "^$MI${TAB}running"' 100
rmdir "$MP/agent/mail/door/spool" 2>/dev/null || mv "$MP/agent/mail/door/spool" "$MP/agent/mail/door/spool.real"; ln -s "$NS/vdir4" "$MP/agent/mail/door/spool"
xt "34h.13 mail: its door's spool a link (put there while it was stopped) -> a list that mails it is refused" E "$NS/mailer/kernel/ns line 3 \\(\"mail $MP\"\\): $MP/agent/mail/door/spool is a symbolic link \\(to $NS/vdir4\\)" "$C" "$KN" kernel exec "$NS/mailer"
xt "34h.13 mail: ... and it is not started again shut in either" E "$MP/agent/mail/door/spool is a symbolic link \\(to $NS/vdir4\\)" "$C" "$KN" kernel start "$MI"
rm "$MP/agent/mail/door/spool"; mkdir "$MP/agent/mail/door/spool"; mv "$MP/agent/mail/door" "$MP/agent/mail/door.real"; ln -s door.real "$MP/agent/mail/door"
xt "34h.13 mail: its door itself a link -> refused" E "$MP/agent/mail/door is a symbolic link \\(to door.real\\)" "$C" "$KN" kernel exec "$NS/mailer"
rm "$MP/agent/mail/door"; mv "$MP/agent/mail/door.real" "$MP/agent/mail/door"; ln -sfn "$NS/t/trapper" "$MP/agent/mail/door/.exec"
xt "34h.13 mail: its door's .exec a link -> refused" E "$MP/agent/mail/door/\\.exec is a symbolic link \\(to $NS/t/trapper\\), not a plain file" "$C" "$KN" kernel exec "$NS/mailer"
trapsrc "$NS/inroot" "$PYL\nro $NS/t\nrw $MP/sub\n"
xt "34h.13 inroot: a list path inside its root (sub, a link) -> refused, not bound" E "$NS/inroot/kernel/ns line 3 \\(\"rw $MP/sub\"\\): .*/sub is a symbolic link \\(to $NS/vdir5\\)" "$C" "$KN" kernel exec "$NS/inroot"
c "34h.13 mail, inroot: ... neither started" bash -c '! "$0" "$1" kernel ls | grep -qE "^(mailer|inroot)"' "$C" "$KN"
mkdir -p "$NS/vdir3"; mkfifo "$NS/vdir3/.sock"
evilrun entries '/usr/bin/ln -s '"$NS/vdir3"' "$R/sub"'
c "34h.13 entries: its sub a link to a folder outside with a FIFO .sock: what the kernel takes away when it ends is not taken there" [ -p "$NS/vdir3/.sock" ]
# a proc not shut in: the same code path, the same refusal
printf '#!/bin/sh\n# evil-plain: not shut in; tampers with its own log (34h.13)\ntrap "exit 7" TERM\nrm -f "$AOS_PROC_SELF/log"; ln -s "%s" "$AOS_PROC_SELF/log"; echo t > "$AOS_PROC_SELF/tampered"\nwhile :; do /usr/bin/sleep 0.1; done\n' "$V" > "$NS/evil-plain"; chmod +x "$NS/evil-plain"
xt "34h.13 plain: kernel exec (not shut in) -> 0" 0 '' "$C" "$KN" kernel exec "$NS/evil-plain"; EI=$(printf '%s\n' "$OUT" | tail -1); EP=$KN/kernel/procs/$EI
c "34h.13 plain: ... no ns" lsl "$KN" "$EI${TAB}running${TAB}$NS/evil-plain"
c "34h.13 plain: ... it did it" waitfor '[ -e "$EP/tampered" ]' 100
xt "34h.13 plain: kernel kill -> 0" 0 '' "$C" "$KN" kernel kill "$EI"
xt "34h.13 plain: kernel start -> refused the same way" E "cannot start $NS/evil-plain: $EP/log is a symbolic link \\(to $V\\)" "$C" "$KN" kernel start "$EI"
c "34h.13 plain: ... the file outside: same content, same mode" unchanged
# kill -9 of bwrap itself (not ns-run): the exit code is -9, as for ns-run
xt "34h.14 (trapper shut in, started again)" 0 '' "$C" "$KN" kernel start "$TI"
TSHIM=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]]["pid"])' "$KN/kernel/registry.json" "$TI")
TBW=$(ps -o pid= --ppid "$TSHIM" | tr -d ' ' | head -1)
c "34h.14 ... ns-run's child is bwrap" bash -c '[ -n "$0" ] && [ "$(readlink /proc/$0/exe)" = "$(readlink -f "$(command -v bwrap)")" ]' "$TBW"
kill -9 "$TBW"
c "34h.14 kill -9 of bwrap: K/log ended (exit -9), not exit 1" waitfor 'grep -q "kernel: $TI ended (exit -9), now stopped" "$KN/log"' 100

"$C" "$KN" ctl stop > /dev/null 2>&1; waitfor "gone $KNP" 300
c "34h.12 (the end: the kernel stopped, nothing of the section left)" waitfor '[ -z "$(procof "$KN(/.*)?")" ]' 200
LEFT34H=$(procof "$KN(/.*)?"); [ -n "$LEFT34H" ] && ps -o pid,ppid,stat,args -p "$(echo $LEFT34H | tr ' ' ,)" | cut -c1-200
