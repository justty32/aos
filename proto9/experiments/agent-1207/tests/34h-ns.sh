# tests/34h-ns.sh: run.sh section 34h (user 12-12 paragraphs 300, 301, 476, 477; line alt-ns-1212, namespace step 1: files only) -- a source folder S with the list S/kernel/ns is run by the kernel in bwrap (kernns.py, ./ns-run): only what the list says (ro, rw, mail) and what the kernel adds (its root, cwd, S and the program, the kernel's own programs, /usr, /etc, /dev, /proc, its own /tmp) is there; writing elsewhere fails; it sees its own processes only; the checks before it starts (each says the line of the list); kill (SIGTERM reaches the program, its exit code comes back), kill -9 of the shim, kill -9 of the kernel; start again is shut in again; a shut-in agent as a kernel. No list: as before. Skipped (one line, not a FAIL) where bwrap is missing or cannot be used. Sourced by run.sh in order. Not a script of its own.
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
waitfor '[ -e "$BOB/agent/mail/.exec" ] && [ -e "$CAROL/agent/mail/.exec" ]' 200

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
c "34h.4 ... the letter is in bob's spool outside" bash -c 'grep -l "while you sleep" "$0"/agent/mail/spool/*.json > /dev/null' "$BOB"
xt "34h.4 mail send to carol (not listed) -> fails (127: her way in is not there)" E127 "did not take the letter \\(its put exited 127\\)" "$C" "$NSP" agent mail send --to "$CAROL" --status PROGRESS hello carol
c "34h.4 ... and says which path is not there" has "$CAROL/agent/mail/.exec: no such file or folder"
x "$C" "$CAROL" agent mail ls
c "34h.4 ... carol has nothing" bash -c '! printf "%s" "$0" | grep -q "hello carol"' "$OUT"
xt "34h.4 (bob started again: he takes the spooled letter)" 0 '' "$C" "$KN" kernel start "$BOBI"
c "34h.4 ... bob read it" waitfor '"$C" "$BOB" agent mail ls 2>/dev/null | grep -q "while you sleep"' 200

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
nsbad notagent "line 1 \\(\"mail $NS/rw\"\\): $NS/rw does not look like the root of an agent: it has no agent/mail/.exec" "mail $NS/rw\n"
nsbad cwd "the cwd $W \\(it is always given, writable\\): $W holds this kernel's root" "$PYL\n" --cwd "$W"
trapsrc "$NS/bad-hop" "$PYL\nro $NS/t\n"; ln -sfn "$NS/t/trapper" "$NS/hop/l1"; ln -sfn "$NS/hop/l1" "$NS/bad-hop/.exec"
xt "34h.5 hop: .exec leads through a link that would not be there -> refused" E "$NS/bad-hop/.exec leads to $NS/hop/l1, which would not be there \\(a link on the way to the program $NS/t/trapper; add \"ro $NS/hop/l1\"" "$C" "$KN" kernel exec "$NS/bad-hop"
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
c "34h.8 ... K/log: started shut in again" bash -c '[ "$(grep -c "kernel: $1 started: .*shut in by a namespace" "$0/log")" = 2 ]' "$KN" "$NSI"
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
xt "34h.11 ... it answers" 0 '^echo: back$' "$C" "$NSP" agent ask -t 15 back
"$C" "$KN" ctl stop > /dev/null 2>&1; waitfor "gone $KNP" 300
c "34h.12 (the end: the kernel stopped, nothing of the section left)" waitfor '[ -z "$(procof "$KN(/.*)?")" ]' 200
LEFT34H=$(procof "$KN(/.*)?"); [ -n "$LEFT34H" ] && ps -o pid,ppid,stat,args -p "$(echo $LEFT34H | tr ' ' ,)" | cut -c1-200
