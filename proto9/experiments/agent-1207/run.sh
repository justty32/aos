#!/bin/bash
# run.sh: one-shot check of the agent-1207 prototype -- since round 11 against spec tag spec-1208 (proto9/spec/aos/): base call rules, kernel, proc, hook (agent side), llm, agent-src, tooldef, agent (usage, timer, mail since round 12), mail, timer, extensions goal, tools-call and compact; section 15 is round 11, section 16 round 12, the older sections cite the 12-07 user-advice versions they were written for (changed where spec-1208 says otherwise). Prints PASS/FAIL per item and a total. includes llm/litellm against a fake OpenAI server (no network). Over .sock and .in/.out the exit code comes back in the trailer, so every failure is checked by its exit code. usage: ./run.sh > out.txt 2>&1
cd "$(dirname "$0")" || exit 2
[ -n "$RUN_SH_CAPPED" ] || RUN_SH_CAPPED=1 exec timeout -k 10 600 "$0" "$@"   # the whole run is capped at 600 s (a loaded machine)
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
[ -z "$(env | grep '^AOS_')" ] || { echo "run.sh: AOS_ variables left" >&2; exit 2; }
unset AGENT_BODY      # the old name (before AOS_AGENT_SELF); 9.6 checks tools no longer get it
export PYTHONDONTWRITEBYTECODE=1
umask 022
ME=$PWD; C=$ME/aoscall; S=$ME/defs/alice; T0=$(date +%s)
SCR=$HOME/.aos/scratch/agent-1207; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/run-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2     # new and empty; left in place on purpose
echo "scratch: $W"
K=$W/K; BG=()
cleanup() { for p in "${BG[@]}"; do kill "$p" 2>/dev/null; done; wait 2>/dev/null; }
trap cleanup EXIT
trap 'echo "run.sh: stopped by a signal (the 600 s cap?)"; exit 124' TERM

PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1"; [ -n "$2" ] && printf '     %s\n' "$2"; }
x() { { OUT=$(printf '%s' "${IN-}" | timeout -k 2 "${CAP:-20}" "$@" 2>&1); RC=$?; } 2>/dev/null; }   # run one command (capped); stdin = $IN (a NUL in its output is dropped quietly)
iserr() { case "$OUT" in "error: "*) return 0;; esac; return 1; }        # stdout line 1 starts with "error: "
# t NAME WANT ERE. WANT: 0 = success (exit 0, line 1 not "error: "); E = failed (exit non-0 and not 3; line 1 "error: ",
# our habit); E<n> = failed with exit n (line 1 "error: "); T = taken, not done (agent v0.1.0 #5: exit 3, no "error: ");
# <n> = exit n only. Since call format v0.0.9 the exit code comes back over .sock and .in/.out too (the trailer).
t() { local w=$2 good=1
  case "$w" in
    0) [ "$RC" = 0 ] && ! iserr || good= ;;
    E) [ "$RC" != 0 ] && [ "$RC" != 3 ] && iserr || good= ;;
    T) [ "$RC" = 3 ] && ! iserr || good= ;;
    E*) [ "$RC" = "${w#E}" ] && iserr || good= ;;
    *) [ "$RC" = "$w" ] || good= ;;
  esac
  if [ -n "$good" ] && { [ -z "$3" ] || printf '%s\n' "$OUT" | grep -qE -- "$3"; }; then ok "$1"; else no "$1" "exit $RC (want $w); output: $(printf '%s' "$OUT" | head -c 400 | tr '\n\t' '|>')"; fi; }
xt() { local n=$1 w=$2 p=$3; shift 3; x "$@"; t "$n" "$w" "$p"; }   # xt NAME WANT ERE cmd...
c() { local n=$1; shift; if "$@"; then ok "$n"; else no "$n" "check failed: $*"; fi; }
waitfor() { local i; for i in $(seq "${2:-100}"); do eval "$1" && return 0; sleep 0.05; done; return 1; }   # default 5 s
lines() { printf '%s\n' "$OUT" | grep -c .; }
gone() { ! kill -0 "$1" 2>/dev/null || grep -q '^State:.*Z' "/proc/$1/status" 2>/dev/null; }   # ended (a zombie counts)
first() { head -1 "$1" 2>/dev/null; }
ast() { "$C" "$1" agent status 2>/dev/null | head -1; }      # the agent's status, line 1 (agent v0.1.1: apart from the proc's state)
TAB=$'\t'
TS='[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z'      # proc rule 14: a log line's time, UTC, 2026-12-07T14:46:38Z
has() { printf '%s\n' "$OUT" | grep -qxF -- "$1"; }      # OUT has this exact line
lsl() { "$C" "$1" kernel ls -l 2>/dev/null | grep -qxF -- "$2"; }   # lsl K "id<TAB>status<TAB>target" (kernel v0.1.4 ls -l)
ms() { echo $(( ($(date +%s%N) - $1) / 1000000 )); }       # ms since a date +%s%N
idof() { printf '%s\n' "$OUT" | grep -o '(id m[0-9]*)' | head -1 | tr -d '()' | cut -d' ' -f2; }   # the id in an ask -t text
lastis() { [ "$(printf '%s\n' "$OUT" | tail -1)" = "$1" ]; }       # exit 3 (taken): the last line is the id
procof() { local f e; for f in /proc/[0-9]*/environ; do e=$(tr '\0' '\n' 2>/dev/null < "$f") 2>/dev/null || continue; printf '%s\n' "$e" | grep -qE "^AOS_PROC_SELF=$1\$" && { f=${f#/proc/}; echo "${f%/environ}"; }; done; }   # pids started with AOS_PROC_SELF matching the ERE
jl() { python3 -c 'import json,sys; L=[json.loads(l) for l in open(sys.argv[1]) if l.strip().startswith("{")]; sys.exit(0 if eval(sys.argv[2]) else 1)' "$W/hooklog" "$1"; }   # jl PY-EXPR over L = the JSON lines in hooklog

# scratch hooks and tools (they write under $W)
mkdir -p "$W/h" "$W/t/nodef"
cat > "$W/h/log-ev" <<EOF
#!/bin/sh
# log-ev: notify hook: append the event JSON to $W/hooklog (one write per event, so parallel hooks do not mix lines)
e=\$(cat); printf '%s\n' "\$e" >> "$W/hooklog"
EOF
cat > "$W/h/deny-word" <<'EOF'
#!/bin/sh
# deny-word: blockable hook: blocks when the event JSON says "forbidden"
if grep -q forbidden; then echo "deny-word: the word is forbidden"; exit 1; fi
EOF
cat > "$W/h/deny-echo" <<'EOF'
#!/bin/sh
# deny-echo: blockable hook that blocks calls to the echo tool
if grep -q '"name": "echo"'; then echo "deny-echo: no echo"; exit 1; fi
EOF
printf '#!/bin/sh\n# always-no: blockable hook that always blocks\ncat >/dev/null; echo "always-no: not now"; exit 1\n' > "$W/h/always-no"
printf '#!/bin/sh\n# slowhook: takes 5 s\ncat >/dev/null; sleep 5\n' > "$W/h/slowhook"
printf '#!/bin/sh\n# crash: dies with no output\nexit 3\n' > "$W/h/crash"
printf '#!/bin/sh\n# slow-notify: notify hook that takes 3 s\ncat >/dev/null; sleep 3\n' > "$W/h/slow-notify"
printf '#!/bin/sh\n# slow-pass: blockable hook that takes 2 s and lets it through\ncat >/dev/null; sleep 2\n' > "$W/h/slow-pass"
echo "first description" > "$W/t/desc.txt"
cat > "$W/t/touch" <<EOF
#!/bin/sh
# touch: tool (one file): makes $W/t/<name>; the description is read from $W/t/desc.txt each time
if [ "\$1" = tooldef ]; then
  printf '{"name": "touch", "description": "%s", "inputSchema": {"type": "object", "properties": {"name": {"type": "string", "minLength": 1}, "mode": {"enum": ["a", "b"]}}, "required": ["name"]}}\n' "\$(cat $W/t/desc.txt)"
  exit 0
fi
n=\$(python3 -c 'import json,sys; print(json.load(sys.stdin)["name"])') && touch "$W/t/\$n" && echo "made \$n"
EOF
cat > "$W/t/dump" <<EOF
#!/bin/sh
# dump: tool (one file): writes exactly what it got on stdin to $W/t/dump.out
if [ "\$1" = tooldef ]; then
  echo '{"name": "dump", "description": "Keep the args.", "inputSchema": {"type": "object"}}'; exit 0
fi
cat > "$W/t/dump.out"; echo dumped
EOF
cat > "$W/t/emitter" <<EOF
#!/bin/sh
# emitter: tool (one file): emits from_tool on the agent that called it (AOS_AGENT_SELF, v0.1.4), v0.1.6 "its own tools can emit too"
if [ "\$1" = tooldef ]; then
  echo '{"name": "emitter", "description": "Emit from_tool.", "inputSchema": {"type": "object"}}'; exit 0
fi
cat >/dev/null; printf '{"from": "tool"}' | "$ME/aoscall" "\$AOS_AGENT_SELF" agent emit from_tool && echo emitted
EOF
cat > "$W/t/selfenv" <<'EOF'
#!/bin/sh
# selfenv: tool (one file): prints the AOS_AGENT_SELF it got (agent v0.1.4) and whether the old name AGENT_BODY is still around
if [ "$1" = tooldef ]; then
  echo '{"name": "selfenv", "description": "Show AOS_AGENT_SELF.", "inputSchema": {"type": "object"}}'; exit 0
fi
cat >/dev/null; echo "self=${AOS_AGENT_SELF:-none} old=${AGENT_BODY:-none} proc=${AOS_PROC_SELF:-none} hook=${AOS_HOOK_EVENT:-none}"
EOF
cat > "$W/h/env-hook" <<EOF
#!/bin/sh
# env-hook: hook: appends the AOS_AGENT_SELF (v0.1.4 gives it to tools only, so: none) and AOS_HOOK_EVENT (v0.1.5) it got to $W/hookenv
cat >/dev/null; echo "self=\${AOS_AGENT_SELF:-none} event=\${AOS_HOOK_EVENT:-none}" >> "$W/hookenv"
EOF
echo '{"name": "nodef", "description": "folder without .exec", "inputSchema": {"type": "object"}}' > "$W/t/nodef/tooldef.json"
printf '#!/bin/sh\n# errer: writes to stderr only\necho to-stderr >&2\n' > "$W/errer"
mkdir -p "$W/both"; printf '#!/bin/sh\necho via-exec\n' > "$W/both/.exec"
cat > "$W/envproc" <<EOF
#!/bin/sh
# envproc: a bare proc for kernel exec: records its argv count and AOS_PROC_SELF, writes state there, then sleeps
echo "argc=\$# self=\${AOS_PROC_SELF:-none} kernel=\${AOS_KERNEL:-none} cwd=\$(pwd)" > "$W/envproc.out"
echo idle > "\$AOS_PROC_SELF/state"
echo envproc-said-this-on-stdout; echo envproc-said-this-on-stderr >&2
exec sleep 120
EOF
cat > "$W/fakeoai.py" <<'EOF'
# fakeoai.py: a fake OpenAI chat completions server on 127.0.0.1 (for llm/litellm, no network): keeps the last request in
# DIR/oai.req; replies with a tool call to the first tool when the last message is from the user, else "final: <last content>"
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
D = sys.argv[1]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        open(os.path.join(D, 'oai.req'), 'w').write(json.dumps({'path': self.path, 'auth': self.headers.get('Authorization'), 'body': req}))
        last = req['messages'][-1]
        if last['role'] == 'user' and req.get('tools'):
            msg = {'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'call_x1', 'type': 'function', 'function': {
                'name': req['tools'][0]['function']['name'], 'arguments': json.dumps({'a': 2, 'b': 3})}}]}
        else:
            msg = {'role': 'assistant', 'content': 'final: ' + str(last.get('content'))}
        b = json.dumps({'choices': [{'index': 0, 'message': msg}]}).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b)))
        self.end_headers(); self.wfile.write(b)
s = HTTPServer(('127.0.0.1', 0), H)
open(os.path.join(D, 'oai.port.tmp'), 'w').write(str(s.server_address[1])); os.replace(os.path.join(D, 'oai.port.tmp'), os.path.join(D, 'oai.port'))
s.serve_forever()
EOF
mkdir -p "$W/look/sub" "$W/deep/sub" "$W/badaosm/sub"
for d in look deep badaosm; do printf '#!/bin/sh\necho "%s-exec: $*"\n' "$d" > "$W/$d/.exec"; printf '#!/bin/sh\necho "sub-exec: $*"\n' > "$W/$d/sub/.exec"; echo "notes text" > "$W/$d/notes"; chmod +x "$W/$d/.exec" "$W/$d/sub/.exec"; done
echo '{"lookup": "deep"}' > "$W/deep/.aosm"; echo 'not json' > "$W/badaosm/.aosm"
cat > "$W/ioserver.py" <<'PYEOF'
# ioserver.py: serves BASE+"in" / BASE+"out" (call format 3b, two FIFOs): reads one request until the writer closes .in,
# replies "io argv=[line 1] stdin=[the rest]" on .out, then the trailer "\0exit 0\n" (v0.0.9 rule 6; not with MODE
# "notrailer"); loops until killed. usage: python3 ioserver.py BASE [MODE]
import os, sys
B = sys.argv[1]
TR = b'' if sys.argv[2:] == ['notrailer'] else b'\0exit 0\n'
for n in ('in', 'out'):
    if not os.path.exists(B + n):
        os.mkfifo(B + n)
while True:
    with open(B + 'in', 'rb') as f:
        req = f.read().decode()
    line, _, rest = req.partition('\n')
    with open(B + 'out', 'wb') as f:
        f.write(f'io argv=[{line}] stdin=[{rest}]\n'.encode() + TR)
PYEOF
cat > "$W/sockserver.py" <<'PYEOF'
# sockserver.py: test .sock servers (call format v0.0.9): serves each PATH:MODE given; reads the argv line and stdin to its
# end, then replies by argv word 1 when it names a fixed reply (ok fail none half inner fakeend split stream short big
# lead0 after emptyok, or tooldef), else by MODE (a tool, a hook or an llm over .sock). usage: python3 sockserver.py PATH:MODE...
import json, os, socket, sys, threading, time
FIX = {'ok': [b'fine\n\0exit 0\n'], 'fail': [b'bad thing\n\0exit 1\n'], 'none': [], 'half': [b'half'],
       'inner': [b'a\0exit 1\nb\n\0exit 0\n'], 'fakeend': [b'x\n\0exit 0\n\0exit 3\n'],
       'split': [b'abc', 0.15, b'\0ex', 0.15, b'it 12', 0.15, b'4\n'],
       'stream': [b'the first part, more than sixteen bytes\n', 0.8, b'second\n\0exit 1\n'],
       'short': [b'hi\n', 0.8, b'\0exit 0\n'],
       'big': [b'x\n\0exit 256\n'], 'lead0': [b'x\n\0exit 007\n'], 'after': [b'x\n\0exit 0\nmore'],
       'emptyok': [b'\0exit 0\n']}
BY = {'tool-ok': lambda d: [b'sock tool got ' + d + b'\n\0exit 0\n'],
      'tool-fail': lambda d: [b'nope\n\0exit 1\n'],
      'tool-errok': lambda d: [b'error: file not found (said with exit 0)\n\0exit 0\n'],
      'notrailer': lambda d: [b'half a reply'],
      'hook-deny': lambda d: [b'deny from sock\n\0exit 1\n'],
      'hook-pass': lambda d: [b'\0exit 0\n'],
      'hook-crash': lambda d: [],
      'llm-fail': lambda d: [b'sock llm down\nsecond line\n\0exit 1\n'],
      'llm-ok': lambda d: [json.dumps({'text': 'from the sock llm'}).encode() + b'\n\0exit 0\n']}


def one(c, mode):
    f = c.makefile('rb')
    argv = f.readline().decode().split()
    data = f.read()
    if argv[:1] == ['tooldef']:
        parts = [json.dumps({'name': 'sk_' + mode.replace('-', '_'), 'description': 'A tool over .sock.',
                             'inputSchema': {'type': 'object'}}).encode() + b'\n\0exit 0\n']
    elif argv[:1] and argv[0] in FIX:
        parts = FIX[argv[0]]
    else:
        parts = BY[mode](data.strip())
    for x in parts:
        if isinstance(x, float):
            time.sleep(x)
        else:
            c.sendall(x)
    c.close()


def serve(path, mode):
    s = socket.socket(socket.AF_UNIX)
    s.bind(path)
    s.listen(16)
    while True:
        c, _ = s.accept()
        threading.Thread(target=one, args=(c, mode), daemon=True).start()
for a in sys.argv[1:]:
    p, m = a.rsplit(':', 1)
    threading.Thread(target=serve, args=(p, m), daemon=True).start()
while True:
    time.sleep(60)
PYEOF
cat > "$W/rawchk.py" <<'PYEOF'
# rawchk.py: sends one request (the argv line, no stdin) to a unix socket, reads the raw reply (bytes b, in t seconds) and
# exits 0 when the Python expression holds; else prints repr(b) and t. usage: python3 rawchk.py SOCK 'ARGV LINE' 'EXPR'
import socket, sys, time
t0 = time.time()
c = socket.socket(socket.AF_UNIX)
c.connect(sys.argv[1])
c.sendall(sys.argv[2].encode() + b'\n')
c.shutdown(socket.SHUT_WR)
b = b''.join(iter(lambda: c.recv(65536), b''))
t = time.time() - t0
ok = eval(sys.argv[3])
if not ok:
    print(repr(b), round(t, 3))
sys.exit(0 if ok else 1)
PYEOF
rawchk() { python3 -I "$W/rawchk.py" "$@"; }
mkdir -p "$W/sk/notr"
python3 -I "$W/sockserver.py" "$W/sk/fix.sock:tool-ok" "$W/sk/tool-ok.sock:tool-ok" "$W/sk/tool-fail.sock:tool-fail" \
  "$W/sk/tool-errok.sock:tool-errok" "$W/sk/notrailer.sock:notrailer" "$W/sk/hook-deny.sock:hook-deny" \
  "$W/sk/hook-pass.sock:hook-pass" "$W/sk/hook-crash.sock:hook-crash" "$W/sk/llm-fail.sock:llm-fail" \
  "$W/sk/llm-ok.sock:llm-ok" "$W/sk/notr/.sock:notrailer" > "$W/sockserver.log" 2>&1 & SKP=$!; BG+=("$SKP")
mkdir -p "$W/io" "$W/iosock"; mkfifo "$W/iosock/.in" "$W/iosock/.out"
python3 -I "$W/ioserver.py" "$W/io/." > /dev/null 2>&1 & IO1=$!; BG+=("$IO1")
python3 -I "$W/ioserver.py" "$W/io2." > /dev/null 2>&1 & IO2=$!; BG+=("$IO2")
mkdir -p "$W/io3"; python3 -I "$W/ioserver.py" "$W/io3/." notrailer > /dev/null 2>&1 & IO3=$!; BG+=("$IO3")
waitfor '[ -p "$W/io/.out" -a -p "$W/io2.out" -a -p "$W/io3/.out" -a -S "$W/sk/notr/.sock" ]'
cat > "$W/envproc2" <<EOF
#!/bin/sh
# envproc2: a bare proc for kernel exec: records the AOS_* it got (a kernel drops inherited ones), then sleeps
echo "agent=\${AOS_AGENT_SELF:-none} hook=\${AOS_HOOK_EVENT:-none} proc=\${AOS_PROC_SELF:-none} kernel=\${AOS_KERNEL:-none}" > "$W/envproc2.out"
exec sleep 120
EOF
chmod +x "$W/envproc2"
cat > "$W/h/seq-a" <<EOF
#!/bin/sh
# seq-a (also seq-b, a copy): notify hook that logs "<AOS_HOOK_EVENT> <its name> start", sleeps 0.4 s, logs "... end" to $W/seqlog
cat >/dev/null; n=\$(basename "\$0"); echo "\$AOS_HOOK_EVENT \$n start" >> "$W/seqlog"; sleep 0.4; echo "\$AOS_HOOK_EVENT \$n end" >> "$W/seqlog"
EOF
cp "$W/h/seq-a" "$W/h/seq-b"
cat > "$W/h/stuck" <<EOF
#!/bin/sh
# stuck: notify hook that logs its start to $W/seqlog and then hangs (sleep 31)
cat >/dev/null; echo "\$AOS_HOOK_EVENT stuck start" >> "$W/seqlog"; sleep 31; echo "\$AOS_HOOK_EVENT stuck end" >> "$W/seqlog"
EOF
chmod +x "$W"/h/* "$W/t/touch" "$W/t/dump" "$W/t/emitter" "$W/t/selfenv" "$W/errer" "$W/both/.exec" "$W/envproc"

"$ME/kernel" "$K" > "$W/kernel.log" 2>&1 & KP=$!; BG+=("$KP")
waitfor '[ -S "$K/.sock" ]' || { echo "kernel did not come up"; exit 1; }
ln -s "$K/.sock" "$W/both/.sock"; ln -s "$K/.sock" "$W/iosock/.sock"
newagent() { x "$C" "$K" kernel exec "${1:-$S}"; ID=$(printf '%s\n' "$OUT" | tail -1); P=$K/kernel/procs/$ID; }

echo; echo "# 1. call format v0.0.9"
xt "1.2 self-exec a file (N <argv>)" 0 '"name": "echo"' "$C" "$ME/tools/echo" tooldef
xt "1.2 self-exec a folder (N/.exec <argv>)" 0 'fake-llm --model alice-1' "$C" "$S" agent llm
IN='stdin is ignored' xt "1.4 S/agent cannot be called, so S/agent llm goes down to S/agent/llm, a plain file: printed as is" 0 '^\.\./\.\./\.\./fake-llm --model alice-1$' "$C" "$S/agent" llm
c "1.4 ... (just its content)" [ "$OUT" = "$(cat "$S/agent/llm")" ]
IN='ignored' xt "1.4 a plain file as the root: printed; the rest of argv and stdin are ignored" 0 '^\.\./\.\./\.\./fake-llm --model alice-1$' "$C" "$S/agent/llm" more args
xt "1.4 down only, shallow first: N callable -> all of argv to N (look/sub/.exec is not used)" 0 '^look-exec: sub x$' "$C" "$W/look" sub x
xt "1.4 ... N/a when given as the root" 0 '^sub-exec: x$' "$C" "$W/look/sub" x
xt "1.4 never up: look/nosuch cannot be called -> nothing (look/.exec above it is not tried)" E127 'nothing to call at .*look/nosuch \(looked down only' "$C" "$W/look/nosuch" x
xt "1.4 ... nor S/agent/nosuch (S/.exec is above)" E127 'nothing to call' "$C" "$S/agent/nosuch"
xt "1.4 shallow: look notes -> look/.exec gets 'notes'" 0 '^look-exec: notes$' "$C" "$W/look" notes
xt "1.4 .aosm {\"lookup\": \"deep\"}: the deepest callable wins (deep/sub/.exec)" 0 '^sub-exec: x$' "$C" "$W/deep" sub x
xt "1.4 ... deep: cannot call deep/nosub -> one level back (deep/.exec gets it all)" 0 '^deep-exec: nosub x$' "$C" "$W/deep" nosub x
xt "1.4 ... deep: the deepest is a plain file -> printed" 0 '^notes text$' "$C" "$W/deep" notes extra
xt "1.4 ... a bad .aosm counts as the default (shallow)" 0 '^badaosm-exec: sub x$' "$C" "$W/badaosm" sub x
xt "1.3a .sock: X kernel ls" 0 '' "$C" "$K" kernel ls; A1=$OUT
newagent; A0=$ID
x "$C" "$K" kernel ls; A1=$OUT
x "$C" "$K/kernel" ls; A2=$OUT
x "$C" "$K/kernel/ls"; A3=$OUT
c "1.4 X kernel ls == X/kernel ls == X/kernel/ls (the kernel serves K/kernel/ls.sock)" [ "$A1" = "$A2" -a "$A2" = "$A3" -a -n "$A1" ]
raw() { printf '%s\n' "$1" | timeout 5 python3 -c 'import socket,sys; c=socket.socket(socket.AF_UNIX); c.connect(sys.argv[1]); c.sendall(sys.stdin.buffer.read()); c.shutdown(1); sys.stdout.buffer.write(b"".join(iter(lambda: c.recv(9999), b"")))' "$2"; }
rhex() { raw "$@" | od -An -c | tr -s ' \n' ' '; }     # a raw reply, NUL and all, as od -c text (no NUL for $(...))
R1=$(rhex 'kernel ls' "$K/.sock"); R2=$(rhex ls "$K/kernel/.sock")
c "1.4 raw: 'kernel ls' to X/.sock == 'ls' to X/kernel/.sock (bytes, trailer and all)" [ "$R1" = "$R2" -a -n "$R1" ]
c "1.4 ... = the ls lines, then the trailer \\0exit 0\\n (v0.0.9 rule 6)" rawchk "$K/.sock" 'kernel ls' 'b == ("'"$A1"'" + "\n").encode() + b"\0exit 0\n"'
ln -s "$K/.sock" "$W/kalias.sock"
xt "1.4 N.sock == N/.sock (kalias.sock)" 0 "^$A0\$" "$C" "$W/kalias" kernel ls
IN='payload' xt "1.3b .in/.out (two FIFOs): argv line and stdin go to .in, the reply comes from .out" 0 '^io argv=\[kernel ls\] stdin=\[payload\]$' "$C" "$W/io" kernel ls
xt "1.4 ... N.in/N.out == N/.in/N/.out" 0 '^io argv=\[x y\] stdin=\[\]$' "$C" "$W/io2" x y
xt "1.4 ... found going down: W io -> W/io (W cannot be called)" 0 '^io argv=\[z\]' "$C" "$W" io z
IN='p' xt "1.3b .in/.out with no trailer before .out closes -> 125 (v0.0.9 rule 6)" 125 '^io argv=\[x\] stdin=\[p\]$' "$C" "$W/io3" x
c "1.3b ... the note names .in/.out's root and its log" bash -c 'printf "%s\n" "$0" | grep -qF "see its log (\"$1 log\""' "$OUT" "$W/io3"
xt "1.5 self-exec wins over .sock" 0 '^via-exec$' "$C" "$W/both" kernel ls
xt "1.5 .sock wins over .in/.out (iosock has both; its .in has nobody reading)" 0 "^$A0\$" "$C" "$W/iosock" kernel ls
xt "1.6 v0.0.9 rule 6: the exit code comes back over .sock (the trailer): kernel kill nosuch -> 1" E1 '^error: kernel .*/K: no proc "nosuch"$' "$C" "$K" kernel kill nosuch
c "1.6 ... aoscall stripped the trailer: one line, no NUL" [ "$(lines)" = 1 -a "$OUT" = "error: kernel $K: no proc \"nosuch\"" ]
c "1.6 ... the raw reply ends with the trailer \\0exit 1\\n, the only NUL in it" rawchk "$K/.sock" 'kernel kill nosuch' 'b == b"error: kernel '"$K"': no proc \"nosuch\"\n\0exit 1\n" and b.count(b"\0") == 1'
xt "1.6 ... usage error -> 2 (kernel rule 10: an unknown subcommand does nothing)" E2 '^error: unknown command "frobnicate" \(nothing done\); usage' "$C" "$K" kernel frobnicate
xt "1.6 ... at K/.sock a kernel's argv starts with \"kernel\": ls alone is an unknown call -> 2 (proc rule 6)" E2 'unknown call "ls" \(nothing done\)' "$C" "$K/.sock" ls
SK=$W/sk/fix
xt "1.6b a reply with trailer 0 -> 0, the content without the trailer" 0 '^fine$' "$C" "$SK" ok
xt "1.6b ... trailer 1 -> 1 (aoscall exits with N)" 1 '^bad thing$' "$C" "$SK" fail
xt "1.6b ... a reply that is only \\0exit 0\\n -> 0, empty" 0 '' "$C" "$SK" emptyok
c "1.6b ... (nothing printed)" [ -z "$OUT" ]
xt "1.6b no trailer: 0 bytes, then closed -> 125, an English line (see its log)" 125 '^error: the reply from .*/sk/fix\.sock ended without its closing "exit N" \(base spec, call rule 6\), so this call counts as failed \(exit 125\)\..*see its log' "$C" "$SK" none
xt "1.6b ... 'half' with no newline, then closed -> 125; the note goes on a line of its own" 125 '^half$' "$C" "$SK" half
c "1.6b ... (two lines: half, then the note)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = 2 ] && printf "%s\n" "$0" | sed -n 2p | grep -q "^error: the reply from"' "$OUT"
xt "1.6b ... N over 255 (\\0exit 256) counts as no trailer -> 125" 125 'ended without its closing' "$C" "$SK" big
xt "1.6b ... a leading 0 (\\0exit 007) -> 125" 125 'ended without its closing' "$C" "$SK" lead0
xt "1.6b ... something after the trailer -> 125" 125 'ended without its closing' "$C" "$SK" after
"$C" "$SK" inner < /dev/null > "$W/inner.out"; R=$?
c "1.6b the same bytes inside the content stay content: a\\0exit 1\\nb\\n then trailer 0 -> 0, content byte for byte" python3 -c 'import sys; sys.exit(0 if sys.argv[1] == "0" and open(sys.argv[2], "rb").read() == b"a\0exit 1\nb\n" else 1)' "$R" "$W/inner.out"
"$C" "$SK" fakeend < /dev/null > "$W/fakeend.out"; R=$?
c "1.6b only the last trailer counts: content ending \\0exit 0\\n, then trailer 3 -> 3, the content keeps its own" python3 -c 'import sys; sys.exit(0 if sys.argv[1] == "3" and open(sys.argv[2], "rb").read() == b"x\n\0exit 0\n" else 1)' "$R" "$W/fakeend.out"
xt "1.6b a trailer sent in 3 pieces (abc|\\0ex|it 12|4\\n) -> 124, content abc" 124 '^abc$' "$C" "$SK" split
c "1.6b a streamed reply: the first part is printed before the end (only the last 16 bytes are held back), exit 1" python3 -c '
import subprocess, sys, time
t0 = time.time(); p = subprocess.Popen(sys.argv[1:], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
first = p.stdout.read1(4096); t1 = time.time() - t0; rest = p.stdout.read(); rc = p.wait(); t2 = time.time() - t0
ok = rc == 1 and first.startswith(b"the first part") and t2 - t1 > 0.4 and (first + rest) == b"the first part, more than sixteen bytes\nsecond\n"
print(round(t1, 2), round(t2, 2), rc, first[:20]) if not ok else None; sys.exit(0 if ok else 1)' "$C" "$SK" stream
c "1.6b ... a short line (3 bytes, then the trailer 0.8 s later) is printed at once too: only bytes from a NUL on are held back" python3 -c '
import subprocess, sys, time
t0 = time.time(); p = subprocess.Popen(sys.argv[1:], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
first = p.stdout.read1(4096); t1 = time.time() - t0; rest = p.stdout.read(); rc = p.wait(); t2 = time.time() - t0
ok = rc == 0 and first == b"hi\n" and rest == b"" and t2 - t1 > 0.4
print(round(t1, 2), round(t2, 2), rc, first, rest) if not ok else None; sys.exit(0 if ok else 1)' "$C" "$SK" short
xt "aoscall: nothing to call -> 127, 'error: ' too" E127 'nothing to call' "$C" "$W/no/such/thing" x
x sh -c "\"$C\" \"$W/errer\" 2>/dev/null"; t "1.7 stderr goes with stdout (self-exec)" 0 'to-stderr'
kill "$IO1" "$IO2" "$IO3" 2>/dev/null; wait "$IO1" "$IO2" "$IO3" 2>/dev/null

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
c "2.1 ... and writes its own log lines on its stderr, which the kernel joined to PROC/log (proc rules 11, 12, 14: '<time> agent: ...')" grep -qE "^$TS agent: up: $P \(src $S, cwd $P\)\$" "$P/log"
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
c "2.1 ... and wrote its state there" [ "$(first "$K/kernel/procs/$EID/state")" = idle ]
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

echo; echo "# 3. proc v0.1.0"
newagent; PID_=$(procof "$K/kernel/procs/$ID")
c "3.2 X/state is a readable file: the proc's state, running" [ "$(cat "$P/state")" = running ]
c "3.2 there is no X/status file any more (call format v0.0.10 rule 9: the top level holds proc entries, state log src)" [ ! -e "$P/status" -a ! -L "$P/status" ]
xt "3.2 'X state' as a call: the proc's" 0 '^running$' "$C" "$P" state
xt "3.2 'X status' as a call" 0 '^running$' "$C" "$P" status
xt "3.2 the agent's own status is apart (agent v0.1.1): X agent status" 0 '^idle$' "$C" "$P" agent status
xt "3.2 ... X agent state is the same" 0 '^idle$' "$C" "$P" agent state
xt "3.2 ... X/agent status (BODY/agent/.sock: argv after \"agent\")" 0 '^idle$' "$C" "$P/agent" status
xt "3.2 ... X/agent/status is a readable file (printed by rule 4)" 0 '^idle$' "$C" "$P/agent/status"
xt "3.1 agent rule 12: X ctl pause (proc rule 7, optional) is not done by this agent -> 2" E2 'ctl pause is not supported by this agent' "$C" "$P" ctl pause
xt "3.1 ... the agent's status is not touched" 0 '^idle$' "$C" "$P" agent status
xt "3.1 ... X ctl resume -> 2" E2 'ctl resume is not supported by this agent' "$C" "$P" ctl resume
xt "3.1 ... X ctl cancel -> 2 (cancel is the agent's: agent ctl cancel)" E2 'cancel, retry are "agent ctl' "$C" "$P" ctl cancel
xt "3.1 the agent's ctl has no stop: X agent ctl stop -> error" E2 '^error: usage: agent ctl pause \[-t S\] \| resume \| cancel' "$C" "$P" agent ctl stop
c "3.1 ... it is still running" [ "$(cat "$P/state")" = running ]
xt "3.3 src: last line is the source" 0 "^$S\$" "$C" "$P" src
xt "3.4 proc rule 9 (optional) X/log: a readable file, the proc's log (printed by call rule 4)" 0 "^$TS agent: up: $K/kernel/procs/$ID " "$C" "$P/log"
x "$C" "$P/log"; L1=$OUT
xt "3.4 ... X log as a call prints its last lines (proc rule 16)" 0 "^$TS agent: up: " "$C" "$P" log
c "3.4 ... (the end of the same text)" bash -c 'case "$1" in *"$0") exit 0;; esac; exit 1' "$OUT" "$L1"
xt "3.4 the kernel's own log: K/log, a readable file (kernel rule 29)" 0 "^$TS kernel: up: $K\$" "$C" "$K/log"
xt "3.4 ... and the call K log (the top kernel answers the proc calls, proc rule 4; its last lines, proc rule 16)" 0 "^$TS kernel: " "$C" "$K" log
xt "3.4 ... K kernel log -> 2 (no such kernel call, kernel rule 10)" E2 'unknown command "log"' "$C" "$K" kernel log
xt "3.1 ctl stop -> 0 (its reply, trailer and all, is out before the process ends)" 0 '' "$C" "$P" ctl stop
c "3.1 ... the process ends" waitfor '! kill -0 $PID_ 2>/dev/null'
c "3.1 ... its state file says stopping" [ "$(first "$P/state")" = stopping ]
c "3.1 ... the kernel keeps it, stopped (kernel v0.1.4)" waitfor '"$C" "$K" kernel ls -l | grep -q "^$ID${TAB}stopped${TAB}"'

echo; echo "# 4. agent source v0.1.0-0.1.3"
newagent; P4=$P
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
xt "4.2 read-only: S agent tools add -> 2" E2 'read-only' "$C" "$S" agent tools add "$ME/tools/fail"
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
F2=$W/src-f2; mkdir -p "$F2/agent"; ln -s "$ME/agent-src" "$F2/.exec"; mkfifo "$F2/agent/system.in" "$F2/agent/system.out"
echo "plain sock-named" > "$F2/agent/system.sock"; ln -s "$K/.sock" "$F2/agent/llm.sock"
xt "4.3 find rule x .sock/.in/.out names (user-advice 12-07, part 69): a plain system.sock is content; the FIFOs system.in/.out are not" 0 '^plain sock-named$' "$C" "$F2" agent system
x "$C" "$F2" agent llm; c "4.3 ... a real socket llm.sock is not content (skipped): llm prints empty" [ "$RC" = 0 -a -z "$OUT" ]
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

echo; echo "# 5. running agent v0.1.0: say, ask, listen, chat"
newagent; P5=$P; "$C" "$P5" agent tools add "$ME/tools/sleep" >/dev/null
xt "5.1 say with words in argv -> last line is the id" 0 '^m1$' "$C" "$P5" agent say 幫我看一下log
IN='from stdin' xt "5.1 say with the sentence on stdin" 0 '^m2$' "$C" "$P5" agent say
xt "5.3 listen <id>" 0 '^echo: 幫我看一下log$' "$C" "$P5" agent listen m1
xt "5.3 listen the stdin one" 0 '^echo: from stdin$' "$C" "$P5" agent listen m2
xt "5.3 listen unknown -> 1" E1 '^error: unknown id' "$C" "$P5" agent listen m999
xt "5.2 ask waits for the answer" 0 '^echo: what now$' "$C" "$P5" agent ask what now
xt "5.1 empty say -> error" E '^error: agent say: empty message' "$C" "$P5" agent say
xt "5.1 words starting with - go after -- (argparse; user-advice 12-07)" 0 '^m[0-9]+$' "$C" "$P5" agent say -- -x marks the spot; ID5=$(printf '%s\n' "$OUT" | tail -1)
xt "5.1 ... the sentence is whole" 0 '^echo: -x marks the spot$' "$C" "$P5" agent listen "$ID5"
xt "5.1 ... without --, a usage error" E '^error: agent say: unrecognized arguments: -x' "$C" "$P5" agent say -x marks
xt "5.2 ask with -- too" 0 '^echo: --not-a-flag here$' "$C" "$P5" agent ask -t 5 -- --not-a-flag here
IN=$'one\ntwo\n' xt "5.4 chat: a say/listen loop until stdin ends" 0 '^echo: two$' "$C" "$P5" agent chat
c "5.4 ... one answer per line" [ "$(printf '%s\n' "$OUT" | tr '\n' '|')" = "echo: one|echo: two|" ]
x "$C" "$P5" agent say 'use sleep {"seconds": 1}'; I1=$(printf '%s\n' "$OUT" | tail -1)
sleep 0.4
x "$C" "$P5" agent say butting in; I2=$(printf '%s\n' "$OUT" | tail -1)
x "$C" "$P5" agent listen "$I1"; L1=$OUT
x "$C" "$P5" agent listen "$I2"; L2=$OUT
c "5.5 a sentence said mid-round joins it: one shared answer ($L1)" [ "$L1" = "$L2" -a "$L1" = "echo: butting in" ]
x "$C" "$P5" agent say 'use sleep {"seconds": 1}'; I1=$(printf '%s\n' "$OUT" | tail -1)
sleep 0.4
x "$C" "$P5" agent say --queue waits its turn; I2=$(printf '%s\n' "$OUT" | tail -1)
x "$C" "$P5" agent listen "$I1"; L1=$OUT
x "$C" "$P5" agent listen "$I2"; L2=$OUT
c "5.5 --queue: one answer each ($L1 / $L2)" [ "$L1" = "tool results: slept 1" -a "$L2" = "echo: waits its turn" ]
xt "5.6 ask -t 5: answered in time -> 0" 0 '^echo: quick one$' "$C" "$P5" agent ask -t 5 quick one
s0=$(date +%s%N); x "$C" "$P5" agent ask -t 1 'slow 3 taken in'; MS=$(ms $s0); IT=$(idof)
t "5.6 ask -t 1, already in the round -> 3 (taken: do not send it again), cannot withdraw (English)" T '^ask timed out after 1s\. The message \(id m[0-9]+\) was already taken into the current round, so it could not be withdrawn: the agent may still answer it\.'
c "5.6 ... the last line is its id ($IT; agent v0.1.0 #5)" lastis "$IT"
c "5.6 ... after about 1 s ($MS ms)" [ "$MS" -lt 2500 ]
c "5.6 ... it says how to listen later" bash -c 'printf "%s\n" "$0" | grep -qF "Use \"$1 agent listen $2\" to get the answer later"' "$OUT" "$P5" "$IT"
xt "5.6 ... and it does answer: listen <id>" 0 '^echo: slow 3 taken in$' "$C" "$P5" agent listen "$IT"
x "$C" "$P5" agent say 'use sleep {"seconds": 2}'; IR=$(printf '%s\n' "$OUT" | tail -1)
sleep 0.4
x "$C" "$P5" agent ask -t 1 joiner; IW=$(idof)
t "5.6 ask -t 1, waiting for the next model call -> 124 (not 3: withdrawn)" E124 "^error: ask timed out.*had not been taken in yet \(it was waiting for the agent's next call to the model\), so it was withdrawn: the agent never saw it and will not answer it\. Say or ask again"
xt "5.6 ... the round goes on without it" 0 '^tool results: slept 2$' "$C" "$P5" agent listen "$IR"
xt "5.6 ... listen on the withdrawn id -> 1 (not 3), withdrawn: ... (user-advice 12-07)" E1 '^error: withdrawn: ask timed out' "$C" "$P5" agent listen "$IW"
x "$C" "$P5" agent history ls -a; c "5.6 ... it is not in the history" [ -z "$(printf '%s\n' "$OUT" | grep joiner)" ]
x "$C" "$P5" agent say 'slow 2 q-round'; IR=$(printf '%s\n' "$OUT" | tail -1)
sleep 0.4
xt "5.6 ask -t 1 --queue while busy -> 124, withdrawn from the queue" E124 'had not been taken in yet \(it was still waiting in the queue' "$C" "$P5" agent ask -t 1 --queue queued one
xt "5.6 ... the round's answer is its own" 0 '^echo: slow 2 q-round$' "$C" "$P5" agent listen "$IR"
sleep 0.3; x "$C" "$P5" agent history ls -a; c "5.6 ... the queued one never ran" [ -z "$(printf '%s\n' "$OUT" | grep 'queued one')" ]
xt "5.6 --timeout 0 -> 2" E 'more than 0' "$C" "$P5" agent ask --timeout 0 x

echo; echo "# 6. running agent v0.1.1: ctl, status"
xt "6.2 agent status: idle" 0 '^idle$' "$C" "$P5" agent status
x "$C" "$P5" agent say 'slow 1.5 busy one'; IB=$(printf '%s\n' "$OUT" | tail -1)
c "6.2 state first line: busy" waitfor '[ "$(first "$P5/agent/status")" = busy ]'
x "$C" "$P5" agent listen "$IB"
c "6.2 ... back to idle" waitfor '[ "$(first "$P5/agent/status")" = idle ]'
x "$C" "$P5" agent say 'use sleep {"seconds": 1.5}'; IP=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$P5" agent history ls -n 1 | grep -q "call sleep"'
s0=$(date +%s%N); x "$C" "$P5" agent ctl pause; MS=$(ms $s0)
t "6.1 agent ctl pause during a tool call -> 0" 0 ''
c "6.1 ... it answered only once it really stopped between two steps (the tool runs 1.5 s; $MS ms; user-advice 12-07)" [ "$MS" -gt 700 ]
c "6.1 ... so the status is paused already when it answers" [ "$(first "$P5/agent/status")" = paused ]
x "$C" "$P5" agent history ls -n 1; c "6.1 ... the tool finished, the model not asked yet" [ "$(printf '%s' "$OUT" | cut -f2)" = tool ]
IN='edited while paused' xt "6.1 edit history while paused" 0 '' "$C" "$P5" agent history append
xt "6.1 agent ctl resume -> 0" 0 '' "$C" "$P5" agent ctl resume
xt "6.1 ... it goes on; the edit is seen at the next model call" 0 '^echo: edited while paused$' "$C" "$P5" agent listen "$IP"
x "$C" "$P5" agent say 'slow 5 to cancel'; IC=$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ "$(first "$P5/agent/status")" = busy ]'
xt "6.1 ctl cancel -> 0" 0 '' "$C" "$P5" agent ctl cancel
xt "6.1 ... the round is dropped: listen -> error: cancelled" E '^error: cancelled$' "$C" "$P5" agent listen "$IC"
c "6.1 ... idle again" waitfor '[ "$(first "$P5/agent/status")" = idle ]' 20
x "$C" "$P5" agent history ls -a; NH=$(lines)
c "6.1 ... the cancelled sentence is not in the history" [ -z "$(printf '%s\n' "$OUT" | grep 'slow 5 to cancel')" ]
x "$C" "$P5" agent say 'use sleep {"seconds": 1}'; IC1=$(printf '%s\n' "$OUT" | tail -1); sleep 0.3
x "$C" "$P5" agent say 'slow 5 joins then cancelled'; IC2=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$P5" agent history ls -a | grep -q "slow 5 joins"' 100
xt "6.1 cancel a round with a tool call and a sentence that joined it" 0 '' "$C" "$P5" agent ctl cancel
xt "6.1 ... both sentences get cancelled" E '^error: cancelled$' "$C" "$P5" agent listen "$IC1"
xt "6.1 ... (the one that joined too)" E '^error: cancelled$' "$C" "$P5" agent listen "$IC2"
x "$C" "$P5" agent history ls -a
c "6.1 ... all the round wrote is gone: both sentences, the call, the tool result (back to $NH lines)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = "$1" ] && ! printf "%s\n" "$0" | grep -q "slow 5 joins"' "$OUT" "$NH"
waitfor '[ "$(first "$P5/agent/status")" = idle ]' 100
xt "6.1 cancel when idle -> 1" E1 '^error: nothing to cancel' "$C" "$P5" agent ctl cancel
xt "6.1 pause when idle: answers at once" 0 '' "$C" "$P5" agent ctl pause
c "6.2 ... state paused" [ "$(first "$P5/agent/status")" = paused ]
x "$C" "$P5" agent say held; IH=$(printf '%s\n' "$OUT" | tail -1); sleep 0.3
c "6.1 ... a new sentence waits while paused" [ "$(first "$P5/agent/status")" = paused ]
x "$C" "$P5" agent ctl resume
xt "6.1 ... and is answered after resume" 0 '^echo: held$' "$C" "$P5" agent listen "$IH"
xt "6.1 bad ctl word -> 2" E2 '^error: usage' "$C" "$P5" agent ctl dance
x "$C" "$P5" agent say 'use sleep {"seconds": 2}'; IQ=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$P5" agent history ls -n 1 | grep -q "call sleep"'
s0=$(date +%s%N); x "$C" "$P5" agent ctl pause -t 0.5; MS=$(ms $s0)
t "6.3 agent ctl pause -t 0.5 while a 2 s tool runs -> 3 (v0.1.1: the request stays), English" T '^pause timed out after 0\.5s: the agent is still inside a step .*The pause request stays'
c "6.3 ... after about 0.5 s ($MS ms), not paused yet" [ "$MS" -lt 1500 -a "$(first "$P5/agent/status")" = busy ]
c "6.3 ... the request stays: it stops between two steps later" waitfor '[ "$(first "$P5/agent/status")" = paused ]' 100
x "$C" "$P5" agent history ls -n 1; c "6.3 ... (the tool finished, the model not asked yet)" [ "$(printf '%s' "$OUT" | cut -f2)" = tool ]
"$C" "$P5" agent ctl resume
xt "6.3 ... resume: it goes on" 0 '^tool results: slept 2$' "$C" "$P5" agent listen "$IQ"
xt "6.3 pause -t 5 that can stop in time (idle) -> 0" 0 '' "$C" "$P5" agent ctl pause -t 5
c "6.3 ... paused" [ "$(first "$P5/agent/status")" = paused ]
"$C" "$P5" agent ctl resume
xt "6.3 pause -t 0 -> 2" E2 'more than 0' "$C" "$P5" agent ctl pause -t 0
xt "6.3 -t is pause's only: resume -t 1 -> 2" E2 '^error: usage: agent ctl pause \[-t S\]' "$C" "$P5" agent ctl resume -t 1

echo; echo "# 7. running agent v0.1.2: history, system"
newagent; P7=$P
for i in $(seq 25); do IN="line $i" x "$C" "$P7" agent history append; done
xt "7.1 history ls: last 20 by default" 0 "^6${TAB}user${TAB}line 6\$" "$C" "$P7" agent history ls
c "7.1 ... 20 lines" [ "$(lines)" = 20 ]
xt "7.1 ls -a" 0 "^1${TAB}user${TAB}line 1\$" "$C" "$P7" agent history ls -a
c "7.1 ... 25 lines" [ "$(lines)" = 25 ]
xt "7.1 ls -n 3" 0 "^23${TAB}" "$C" "$P7" agent history ls -n 3; c "7.1 ... 3 lines" [ "$(lines)" = 3 ]
xt "7.1 ls N" 0 "^2${TAB}user${TAB}line 2\$" "$C" "$P7" agent history ls 2; c "7.1 ... 1 line" [ "$(lines)" = 1 ]
xt "7.1 ls A-B" 0 "^4${TAB}" "$C" "$P7" agent history ls 2-4; c "7.1 ... 3 lines" [ "$(lines)" = 3 ]
xt "7.1 ls A-" 0 "^25${TAB}" "$C" "$P7" agent history ls 24-; c "7.1 ... 2 lines" [ "$(lines)" = 2 ]
xt "7.1 bad range -> 2" E 'outside' "$C" "$P7" agent history ls 30-40
LONG=$(printf 'x%.0s' $(seq 300))
IN=$LONG x "$C" "$P7" agent history append
xt "7.1 a long one is cut at 200 chars" 0 "^26${TAB}user${TAB}x{200}\.\.\.\$" "$C" "$P7" agent history ls 26
xt "7.1 -l does not cut" 0 "^26${TAB}user${TAB}x{300}\$" "$C" "$P7" agent history ls -l 26
xt "7.1 -j prints one entry per line as JSON" 0 '^\{"role": "user", "text": "line 1"\}$' "$C" "$P7" agent history ls -j 1
IN='as the assistant' xt "7.2 append --role assistant" 0 '^27$' "$C" "$P7" agent history append --role assistant
xt "7.2 ... shown with its role" 0 "^27${TAB}assistant${TAB}as the assistant\$" "$C" "$P7" agent history ls 27
xt "7.3 rm 1-5" 0 '' "$C" "$P7" agent history rm 1-5
x "$C" "$P7" agent history ls -a; c "7.3 ... 22 left, line 1 is old line 6" [ "$(lines)" = 22 -a "$(printf '%s\n' "$OUT" | head -1)" = "1${TAB}user${TAB}line 6" ]
IN='replaced one' xt "7.4 set 1" 0 '' "$C" "$P7" agent history set 1
xt "7.4 ... replaced" 0 "^1${TAB}user${TAB}replaced one\$" "$C" "$P7" agent history ls 1
IN='a summary of 2-20' xt "7.5 summarize 2-20" 0 '' "$C" "$P7" agent history summarize 2-20
x "$C" "$P7" agent history ls -a; c "7.5 ... 4 left, line 2 is the summary" [ "$(lines)" = 4 -a "$(printf '%s\n' "$OUT" | sed -n 2p)" = "2${TAB}user${TAB}a summary of 2-20" ]
xt "7.6 the edits reach the model at the next call" 0 'replaced one / user:a summary of 2-20' "$C" "$P7" agent ask show history
"$C" "$P7" agent tools add "$ME/tools/fail" >/dev/null
x "$C" "$P7" agent ask 'use echo {"text": "hi"}'
x "$C" "$P7" agent ask 'use fail {}'
xt "7.1 --tools brief (default): a call is one line" 0 "${TAB}assistant${TAB}\[call echo\]\$" "$C" "$P7" agent history ls
c "7.1 ... the result says ok" bash -c "printf '%s\n' \"\$0\" | grep -qE '${TAB}tool${TAB}echo: ok\$'" "$OUT"
c "7.1 ... a failed one says failed" bash -c "printf '%s\n' \"\$0\" | grep -qE '${TAB}tool${TAB}fail: failed\$'" "$OUT"
xt "7.1 --tools full" 0 "${TAB}tool${TAB}error \(exit 3\): boom\$" "$C" "$P7" agent history ls --tools full
c "7.1 ... calls shown in full" bash -c "printf '%s\n' \"\$0\" | grep -q 'calls=\[{\"id\"'" "$OUT"
xt "7.1 --tools skip" 0 "${TAB}assistant${TAB}tool results: hi\$" "$C" "$P7" agent history ls --tools skip
c "7.1 ... no tool lines, no call-only lines" [ -z "$(printf '%s\n' "$OUT" | grep -E "${TAB}tool${TAB}|\[call")" ]
xt "7.7 agent system" 0 '^You are alice' "$C" "$P7" agent system
IN='PIRATE mode' xt "7.7 agent system set (stdin)" 0 '' "$C" "$P7" agent system set
xt "7.7 ... printed" 0 '^PIRATE mode$' "$C" "$P7" agent system
xt "7.7 ... and used at the next call" 0 '^system=PIRATE mode$' "$C" "$P7" agent ask show system

echo; echo "# 8. running agent v0.1.3: llm"
xt "8.1 agent llm: path and its argv" 0 "^$ME/fake-llm --model alice-1\$" "$C" "$P7" agent llm
xt "8.1 the argv goes with every call" 0 '^args=--model alice-1$' "$C" "$P7" agent ask show args
xt "8.1 llm set <path> [args...] (flags kept as the llm's own)" 0 '' "$C" "$P7" agent llm set "$ME/fake-llm" --model bob-2 --effort high
xt "8.1 ... printed" 0 "^$ME/fake-llm --model bob-2 --effort high\$" "$C" "$P7" agent llm
xt "8.1 ... used" 0 '^args=--model bob-2 --effort high$' "$C" "$P7" agent ask show args
xt "8.1 llm set to nothing callable -> 1" E 'cannot call' "$C" "$P7" agent llm set "$W/no-llm"
x sh -c "cd \"$ME\" && \"$C\" \"$P7\" agent llm set ./fake-llm --model rel"
t "8.1 llm set a relative path -> error, says use an absolute path" E '"\./fake-llm" is a relative path; only absolute paths are taken.*realpath \./fake-llm'
xt "8.1 llm set a path with :// -> error: not a unix path (user-advice 12-07)" E '^error: agent llm set: "http://localhost:4000/v1" is not a unix path \(it does not start with "/" and has "://"\)' "$C" "$P7" agent llm set http://localhost:4000/v1
xt "8.1 ... the llm did not change" 0 'fake-llm --model bob-2 --effort high$' "$C" "$P7" agent llm
xt "8.1 llm set -- <path> ... (a -- before the path is dropped)" 0 '' "$C" "$P7" agent llm set -- "$ME/fake-llm" --model bob-2 --effort high
xt "8.1 ... printed without it" 0 "^$ME/fake-llm --model bob-2 --effort high\$" "$C" "$P7" agent llm
xt "8.2 stdin carries the tooldefs" 0 '^tools=add,echo,fail$' "$C" "$P7" agent ask show tools
"$C" "$P7" agent hook llm_failed add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
s0=$(date +%s%N); x "$C" "$P7" agent ask badjson; MS=$(ms $s0); IB=$(idof)
t "8.3 llm prints junk -> the round stops; ask (no -k) ends at once with 3 (taken; v0.1.3): 'llm failed: <reason>'" T '^llm failed: llm reply is not \{"text", "calls"\} JSON: this is not json$'
c "8.3 ... the last line is its id ($IB)" lastis "$IB"
c "8.3 ... line 1 is just that; the English after it says the id ($IB) stays, goes with the next round, listen <id>" bash -c '[ "$(printf "%s\n" "$0" | head -1)" = "llm failed: llm reply is not {\"text\", \"calls\"} JSON: this is not json" ] && printf "%s\n" "$0" | sed 1d | grep -q "(id $1) stopped without an answer: the model call did not go through\. The message is not lost: it stays in the history and goes to the model again with the next message.*agent listen $1\" to get that answer later"' "$OUT" "$IB"
c "8.3 ... at once ($MS ms)" [ -n "$IB" -a "$MS" -lt 1500 ]
c "8.3 ... llm_failed fired" waitfor 'grep -q "\"llm_failed\"" "$W/hooklog"'
c "8.3 ... back to idle" waitfor '[ "$(first "$P7/agent/status")" = idle ]'
xt "8.3 ... status line 2 says who waits and why (ours)" 0 "^waiting: $IB \(their round stopped: llm failed: llm reply is not" "$C" "$P7" agent status
x "$C" "$P7" agent say llmfail; IF=$(printf '%s\n' "$OUT" | tail -1)
c "8.3 llm exits non-0 -> stops too (llm_failed again, reason from its stdout)" waitfor '[ "$(grep -c "\"llm_failed\".*fake-llm: asked to fail" "$W/hooklog")" = 1 ]'
CAP=2 x "$C" "$P7" agent listen "$IB"
c "8.3 ... listen keeps waiting (cut by our 2 s cap: 124, no output)" [ "$RC" = 124 -a -z "$OUT" ]
x "$C" "$P7" agent history ls -n 2
c "8.3 ... the unanswered user lines stay in the history" [ "$(printf '%s\n' "$OUT" | cut -f2- | tr '\n\t' '| ')" = "user badjson|user llmfail|" ]
NB=$(printf '%s\n' "$OUT" | head -1 | cut -f1)
IN='was junk' x "$C" "$P7" agent history set "$NB"; IN='was fail' x "$C" "$P7" agent history set $((NB+1))
xt "8.3 the next sentence takes them along: one answer for all three" 0 '^echo: was junk \| was fail \| next one$' "$C" "$P7" agent ask -t 5 next one
xt "8.3 ... listen on the first now answers" 0 '^echo: was junk \| was fail \| next one$' "$C" "$P7" agent listen "$IB"
xt "8.3 ... and the second" 0 '^echo: was junk \| was fail \| next one$' "$C" "$P7" agent listen "$IF"
xt "8.3 ... status has no waiting line now" 0 '^idle$' "$C" "$P7" agent status
c "8.3 ... (just the one line)" [ "$(lines)" = 1 ]
"$C" "$P7" agent llm set "$ME/fake-llm" --fail
s0=$(date +%s%N); x "$C" "$P7" agent ask -k -t 1 anything; MS=$(ms $s0)
t "8.3 llm set with --fail; ask -k -t 1 does not end at once: it times out -> 3, the third text (stays, goes with the next one)" T '^ask timed out after 1s\. .*round stopped without an answer \(llm failed: fake-llm: told to fail'
c "8.3 ... after the -t, about 1 s ($MS ms)" [ "$MS" -ge 900 -a "$MS" -lt 2500 ]
x "$C" "$P7" agent say then cancelled; IX=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$P7" agent status | grep -q "^waiting: .*$IX"'
x "$C" "$P7" agent history ls -a; NX=$(lines)
"$C" "$P7" agent llm set "$ME/fake-llm"
x "$C" "$P7" agent say 'slow 5 rides along'; IY=$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ "$(first "$P7/agent/status")" = busy ]'
xt "8.3 cancel the round that took the waiting ones along" 0 '' "$C" "$P7" agent ctl cancel
xt "8.3 ... the waiting ones are cancelled with it" E '^error: cancelled$' "$C" "$P7" agent listen "$IX"
x "$C" "$P7" agent history ls -a
c "8.3 ... and their lines leave the history too ($((NX - 2)) lines)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = "$1" ] && ! printf "%s\n" "$0" | grep -qE "anything|then cancelled|rides along"' "$OUT" "$((NX - 2))"
SF=$W/src-fail; mkdir -p "$SF/agent"; ln -s "$ME/agent-src" "$SF/.exec"; echo "$ME/fake-llm --fail" > "$SF/agent/llm"
s0=$(date +%s%N); x "$C" "$SF" agent ask hi; MS=$(ms $s0)
t "8.3 a one-shot S agent ask whose llm fails -> exit 1 at once, 'error: ' (no next sentence can come; ours)" E1 '^error: llm failed: fake-llm: told to fail'
c "8.3 ... ($MS ms)" [ "$MS" -lt 3000 ]
x "$C" "$SF" agent ask -k hi
t "8.3 ... -k too: a one-shot has no next round, so it still fails at once (ours)" E1 '^error: llm failed: fake-llm: told to fail'

echo; echo "# 8a. running agent v0.1.3: ask does not just wait (-k, --keep-waiting)"
"$C" "$P7" agent llm set "$ME/fake-llm" --fail; "$C" "$P7" agent history rm 1- >/dev/null 2>&1
s0=$(date +%s%N); x "$C" "$P7" agent ask first fails; MS=$(ms $s0); I1=$(idof)
t "8.8 llm fails -> ask (no -k, default -t 600) ends at once with 3: 'llm failed: <its stdout>'" T '^llm failed: fake-llm: told to fail \(--fail\)$'
c "8.8 ... at once ($MS ms), with the id ($I1), the last line" [ -n "$I1" -a "$MS" -lt 1500 ] && lastis "$I1"
c "8.8 ... line 2 on (English): the id stays, goes with the next round, listen <id>, or -k" bash -c 'printf "%s\n" "$0" | sed 1d | grep -q "(id $1) stopped without an answer.*it stays in the history and goes to the model again with the next message said to the agent.*agent listen $1\".*-k (--keep-waiting)"' "$OUT" "$I1"
xt "8.8 ... the sentence is in the history" 0 "^[0-9]+${TAB}user${TAB}first fails\$" "$C" "$P7" agent history ls -a
xt "8.8 ... and waits (status line 2)" 0 "^waiting: $I1 \(their round stopped: llm failed: fake-llm: told to fail" "$C" "$P7" agent status
CAP=1.5 x "$C" "$P7" agent listen "$I1"
c "8.8 ... listen on it keeps waiting (cut by our 1.5 s cap: 124, no output)" [ "$RC" = 124 -a -z "$OUT" ]
( "$C" "$P7" agent ask -k -t 15 kept one > "$W/k.out" 2>&1; echo "rc=$?" >> "$W/k.out" ) & KA=$!; BG+=("$KA")
c "8.9 ask -k: its round stops too (both ids wait)" waitfor '"$C" "$P7" agent status | grep -qE "^waiting: $I1 m[0-9]+ \(their round stopped: llm failed"'
sleep 1
c "8.9 ... but ask -k does not fail: still waiting 1 s later" [ ! -s "$W/k.out" ]
"$C" "$P7" agent llm set "$ME/fake-llm"
xt "8.9 llm fixed; the next sentence takes both along: one answer" 0 '^echo: first fails \| kept one \| wake up$' "$C" "$P7" agent ask -t 5 wake up
c "8.9 ... and the ask -k gets that answer (aoscall 0)" waitfor 'grep -q "^rc=0$" "$W/k.out" && [ "$(head -1 "$W/k.out")" = "echo: first fails | kept one | wake up" ]'
xt "8.9 ... listen <id> of the ask that failed at once answers it too" 0 '^echo: first fails \| kept one \| wake up$' "$C" "$P7" agent listen "$I1"
x "$C" "$P7" agent history ls -a
c "8.9 ... the history: the three user lines, then the one answer" [ "$(printf '%s\n' "$OUT" | cut -f2- | tr '\n\t' '| ')" = "user first fails|user kept one|user wake up|assistant echo: first fails | kept one | wake up|" ]
"$C" "$P7" agent llm set "$ME/fake-llm" --fail
s0=$(date +%s%N); x "$C" "$P7" agent ask --keep-waiting -t 1.5 long wait; MS=$(ms $s0); I2=$(idof)
t "8.10 ask --keep-waiting -t 1.5: waits to the -t, then 3 and the timeout text (taken in, its round stopped, stays)" T '^ask timed out after 1\.5s\. The message \(id m[0-9]+\) was taken in, but its round stopped without an answer \(llm failed: fake-llm: told to fail'
c "8.10 ... after about 1.5 s ($MS ms)" [ "$MS" -ge 1400 -a "$MS" -lt 3000 ]
xt "8.10 ... still in the history" 0 "^[0-9]+${TAB}user${TAB}long wait\$" "$C" "$P7" agent history ls -a
"$C" "$P7" agent llm set "$ME/fake-llm"
xt "8.10 ... answered with the next sentence" 0 '^echo: long wait \| after it$' "$C" "$P7" agent ask -t 5 after it
xt "8.10 ... listen <id> gets it" 0 '^echo: long wait \| after it$' "$C" "$P7" agent listen "$I2"
"$C" "$P7" agent llm set "$ME/fake-llm" --fail
x "$C" "$P7" agent history ls -a; NC=$(lines)
x "$C" "$P7" agent ask drop me; I3=$(idof)
t "8.11 a stopped round: ask (no -k) ends at once (3); the English also says ctl cancel drops it" T 'agent ctl cancel" before the next message \(it drops every message waiting from that round\)' 
( "$C" "$P7" agent ask -k -t 15 drop me too > "$W/kc.out" 2>&1; echo "rc=$?" >> "$W/kc.out" ) & KC=$!; BG+=("$KC")
c "8.11 ... an ask -k joins (its round stops too; both wait, idle)" waitfor '"$C" "$P7" agent status | grep -qE "^waiting: $I3 m[0-9]+ \(their round stopped: .*; agent ctl cancel drops them\)$" && [ "$(first "$P7/agent/status")" = idle ]'
xt "8.11 idle, with a stopped round's messages waiting: agent ctl cancel -> 0, drops them (user-advice 12-07, 4th round)" 0 '' "$C" "$P7" agent ctl cancel
xt "8.11 ... listen on the one that failed at once: error: cancelled" E '^error: cancelled$' "$C" "$P7" agent listen "$I3"
c "8.11 ... the waiting ask -k gets error: cancelled too (exit 1)" waitfor 'grep -q "^rc=1$" "$W/kc.out" && [ "$(head -1 "$W/kc.out")" = "error: cancelled" ]'
x "$C" "$P7" agent history ls -a
c "8.11 ... their lines left the history (back to $NC lines)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = "$1" ] && ! printf "%s\n" "$0" | grep -q "drop me"' "$OUT" "$NC"
xt "8.11 ... status: idle, no waiting line" 0 '^idle$' "$C" "$P7" agent status
c "8.11 ... (just the one line)" [ "$(lines)" = 1 ]
xt "8.11 ... cancel again: nothing left -> 1" E1 '^error: nothing to cancel: the agent is not in a round, and no stopped round' "$C" "$P7" agent ctl cancel
"$C" "$P7" agent llm set "$ME/fake-llm"
xt "8.11 ... the next sentence is answered alone (nothing rides along)" 0 '^echo: fresh start$' "$C" "$P7" agent ask -t 5 fresh start

echo; echo "# 8c. running agent v0.1.0 chat does not just wait either (decide page question 6 b, part 91)"
newagent; PC=$P; "$C" "$PC" agent llm set "$ME/fake-llm" --fail
IN=$'c one\nc two\n' xt "8.12 chat, llm failing: a stopped line prints (llm failed: <reason>) and chat reads the next; the last still waits -> 3" T '^\(llm failed: fake-llm: told to fail \(--fail\)\)$' "$C" "$PC" agent chat
c "8.12 ... two notes, then the last line's id (m2)" [ "$(printf '%s\n' "$OUT" | tr '\n' '|')" = "(llm failed: fake-llm: told to fail (--fail))|(llm failed: fake-llm: told to fail (--fail))|m2|" ]
"$C" "$PC" agent llm set "$ME/fake-llm"
IN=$'c three\n' xt "8.12 llm back: the next line takes the stopped ones along; their one answer is printed once -> 0" 0 '^echo: c one \| c two \| c three$' "$C" "$PC" agent chat
c "8.12 ... (one line)" [ "$(lines)" = 1 ]
c "8.12 chat over .sock stays live: each answer is printed before the next line is sent (the trailer hold-back keeps only from a NUL)" python3 -c '
import select, subprocess, sys
p = subprocess.Popen(sys.argv[1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
got = []
for q in (b"live one", b"live two"):
    p.stdin.write(q + b"\n"); p.stdin.flush()
    r, _, _ = select.select([p.stdout], [], [], 10)
    got.append(p.stdout.readline() if r else b"(nothing within 10 s)")
p.stdin.close(); rc = p.wait(10)
ok = got == [b"echo: live one\n", b"echo: live two\n"] and rc == 0
print(got, rc) if not ok else None; sys.exit(0 if ok else 1)' "$C" "$PC" agent chat
"$C" "$PC" agent llm set "$ME/fake-llm" --fail
x bash -c "{ printf 'c four\n'; sleep 1; \"$C\" \"$PC\" agent llm set \"$ME/fake-llm\" >/dev/null; printf 'c five\n'; } | \"$C\" \"$PC\" agent chat"
t "8.12 in one chat: line 1 stops, the llm is fixed, line 2 takes it along -> 0" 0 '^\(llm failed: fake-llm: told to fail'
c "8.12 ... then the one answer for both" [ "$(printf '%s\n' "$OUT" | sed -n 2p)" = "echo: c four | c five" -a "$(lines)" = 2 ]
"$C" "$PC" agent hook before_llm add -b "$W/h/always-no" >/dev/null
IN=$'c six\n' xt "8.12 blocked by before_llm: (llm blocked: ...) -> 3" T '^\(llm blocked: the before_llm hook "always-no" blocked it: always-no: not now\)$' "$C" "$PC" agent chat
"$C" "$PC" agent hook before_llm rm always-no; "$C" "$PC" agent ctl cancel >/dev/null
"$C" "$PC" agent llm set "$ME/fake-llm" --fail
( printf 'c seven\n' | "$C" "$PC" agent chat -k > "$W/ck.out" 2>&1; echo "rc=$?" >> "$W/ck.out" ) & CK=$!; BG+=("$CK")
c "8.12 chat -k: its round stops too, but it keeps waiting" waitfor '"$C" "$PC" agent status | grep -qE "^waiting: m[0-9]+ \(their round stopped"'
sleep 1
c "8.12 ... (nothing printed 1 s later)" [ ! -s "$W/ck.out" ]
"$C" "$PC" agent llm set "$ME/fake-llm"
xt "8.12 ... llm back, someone says the next sentence" 0 '^echo: c seven \| wake$' "$C" "$PC" agent ask -t 5 wake
c "8.12 ... chat -k prints that answer and ends 0" waitfor '[ "$(tr "\n" "|" < "$W/ck.out")" = "echo: c seven | wake|rc=0|" ]'
"$C" "$PC" agent hook before_received add -b "$W/h/deny-word" >/dev/null
IN=$'fine one\nforbidden one\nfine two\n' xt "8.12 a refused line: (refused: ...), the others answered -> 1" 1 '^\(refused: not taken: the before_received hook "deny-word" blocked it: deny-word: the word is forbidden\)$' "$C" "$PC" agent chat
c "8.12 ... (fine one, the refusal, fine two)" [ "$(printf '%s\n' "$OUT" | tr '\n' '|')" = "echo: fine one|(refused: not taken: the before_received hook \"deny-word\" blocked it: deny-word: the word is forbidden)|echo: fine two|" ]
"$C" "$PC" ctl stop >/dev/null

echo; echo "# 8b. llm/litellm (the real one's adapter, against a fake OpenAI server on 127.0.0.1: no network)"
LL=$ME/llm/litellm
IN='{}' xt "8.4 only gpt / chatgpt models: ollama-* -> 2" 2 'not allowed here: only gpt / chatgpt' "$LL" --model ollama-qwen
IN='{}' xt "8.4 ... lm-* -> 2" 2 'not allowed' "$LL" --model lm-studio-x
IN='{}' xt "8.4 ... claude-* -> 2" 2 'not allowed' "$LL" --model claude-opus
FREE=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')     # a port nobody listens on
IN='{"system": "", "history": [{"role": "user", "text": "hi"}], "tools": []}' xt "8.4 nobody listening -> 1, the reason on stdout" 1 "^litellm: cannot reach http://127\\.0\\.0\\.1:$FREE/" "$LL" --timeout 5 --url "http://127.0.0.1:$FREE/v1/chat/completions"
python3 -I "$W/fakeoai.py" "$W" > "$W/fakeoai.log" 2>&1 & FO=$!; BG+=("$FO")
waitfor '[ -s "$W/oai.port" ]' || echo "fakeoai did not come up"
URL=http://127.0.0.1:$(cat "$W/oai.port")/v1/chat/completions
newagent; P8=$P
xt "8.5 llm set llm/litellm --url U --model M (flags kept as its own)" 0 '' "$C" "$P8" agent llm set "$LL" --url "$URL" --model chatgpt-test --effort low
xt "8.5 a tool call goes out and comes back: the agent runs add, the model answers" 0 '^final: 5$' "$C" "$P8" agent ask -t 15 add two and three please
c "8.5 ... the last request: model, reasoning_effort, no Authorization header" python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); b=r["body"]; assert r["path"]=="/v1/chat/completions" and r["auth"] is None and b["model"]=="chatgpt-test" and b["reasoning_effort"]=="low", r' "$W/oai.req"
c "8.5 ... messages: system, user, assistant with tool_calls, tool with the same tool_call_id" python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))["body"]["messages"]; assert [x["role"] for x in m]==["system","user","assistant","tool"], m; assert m[0]["content"].startswith("You are alice"); tc=m[2]["tool_calls"][0]; assert tc["id"]=="call_x1" and tc["function"]["name"]=="add" and json.loads(tc["function"]["arguments"])=={"a":2,"b":3}; assert m[3]["tool_call_id"]=="call_x1" and m[3]["content"]=="5"' "$W/oai.req"
c "8.5 ... tools as OpenAI function tools (name, description, parameters = inputSchema)" python3 -c 'import json,sys; t=json.load(open(sys.argv[1]))["body"]["tools"]; f={x["function"]["name"]: x["function"] for x in t}; assert all(x["type"]=="function" for x in t) and f["add"]["description"]=="Add two numbers." and f["add"]["parameters"]["required"]==["a","b"], t' "$W/oai.req"
x "$C" "$P8" agent history ls -j -a
c "8.5 ... the history has the call and the tool entry (id call_x1, name add, 5)" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert L[1]["calls"][0]=={"id":"call_x1","name":"add","args":{"a":2,"b":3}}; assert L[2]["role"]=="tool" and L[2]["id"]=="call_x1" and L[2]["name"]=="add" and L[2]["text"]=="5"' "$OUT"
IN='a lone tool line' x "$C" "$P8" agent history append --role tool --id nobody
xt "8.5 a tool entry with no call before it goes as a user line (OpenAI would refuse it)" 0 '^final: 5$' "$C" "$P8" agent ask -t 15 ok
c "8.5 ... (seen in the request)" python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))["body"]["messages"]; assert any(x["role"]=="user" and x["content"]=="[tool result nobody]: a lone tool line" for x in m), m' "$W/oai.req"
xt "8.5 llm rule 6: ask --from (the request has \"round\" and the history \"from\" and \"ids\")" 0 '^final: 5$' "$C" "$P8" agent ask -t 15 --from /some/root again
c "8.5 ... litellm sends none of round, ids, from to OpenAI (they are the agent's extra keys)" python3 -c 'import json,sys; b=json.load(open(sys.argv[1]))["body"]; t=json.dumps(b); assert "round" not in b and "\"ids\"" not in t and "\"from\"" not in t and "/some/root" not in t, t' "$W/oai.req"
kill "$FO" 2>/dev/null; wait "$FO" 2>/dev/null

echo; echo "# 9. tooldef v0.1.0 and running agent v0.1.4: tools"
x "$C" "$ME/tools/echo" tooldef; c "9.0 tooldef of a file: X tooldef prints JSON" python3 -c 'import json,sys; d=json.loads(sys.argv[1]); assert set(d)=={"name","description","inputSchema"}' "$OUT"
c "9.0 tooldef of a folder: X/tooldef.json" python3 -c 'import json,sys; assert json.load(open(sys.argv[1]))["name"]=="add"' "$ME/tools/add/tooldef.json"
IN='{"a": 1, "b": 2}' xt "9.0 a folder tool is called with JSON on stdin" 0 '^3$' "$C" "$ME/tools/add"
IN='{"text": "yo"}' xt "9.0 a file tool too" 0 '^yo$' "$C" "$ME/tools/echo"
newagent; P9=$P
xt "9.1 tools add <folder> -> its name" 0 '^sleep$' "$C" "$P9" agent tools add "$ME/tools/sleep"
xt "9.1 tools add <file>" 0 '^touch$' "$C" "$P9" agent tools add "$W/t/touch"
xt "9.1 name taken -> 1" E 'taken' "$C" "$P9" agent tools add "$ME/tools/echo"
xt "9.1 --name N" 0 '^echo2$' "$C" "$P9" agent tools add --name echo2 "$ME/tools/echo"
xt "9.1 not a tool (no JSON from 'X tooldef') -> 1" E 'not a tool' "$C" "$P9" agent tools add "$ME/tools/notool"
xt "9.1 a folder with tooldef.json but nothing to call -> 1" E 'not a tool' "$C" "$P9" agent tools add "$W/t/nodef"
xt "9.1 nothing there -> 1" E 'not a tool' "$C" "$P9" agent tools add "$W/t/none"
x sh -c "cd \"$ME\" && \"$C\" \"$P9\" agent tools add --name rel tools/fail"
t "9.1 a relative path -> error, English, says use an absolute path" E '"tools/fail" is a relative path; only absolute paths are taken here.*e\.g\. \$\(realpath tools/fail\)'
c "9.1 ... not added" bash -c '! "$0" "$1" agent tools ls | grep -q "^rel"' "$C" "$P9"
xt "9.1 a target with :// -> error: not a unix path (user-advice 12-07)" E '^error: agent tools add: "file:///x/y" is not a unix path' "$C" "$P9" agent tools add file:///x/y
xt "9.2 tools ls: name TAB description" 0 "^touch${TAB}first description\$" "$C" "$P9" agent tools ls
c "9.2 ... 5 tools (echo add sleep touch echo2)" [ "$(lines)" = 5 ]
echo "second description" > "$W/t/desc.txt"
xt "9.2 the path is kept, not a copy: a changed tooldef shows" 0 "^touch${TAB}second description\$" "$C" "$P9" agent tools ls
xt "9.2 tools get echo2 (name as registered)" 0 '"name": "echo2"' "$C" "$P9" agent tools get echo2
xt "9.2 tools get unknown -> 1" E 'no tool' "$C" "$P9" agent tools get nope
xt "9.2 tools rm echo2" 0 '' "$C" "$P9" agent tools rm echo2
xt "9.2 tools rm again -> 1" E 'no tool' "$C" "$P9" agent tools rm echo2
xt "9.3 the model calls a tool" 0 '^tool results: 42$' "$C" "$P9" agent ask 'use add {"a": 2, "b": 40}'
xt "9.4 schema: missing required -> error to the model" 0 'invalid arguments: \$: missing required "b"' "$C" "$P9" agent ask 'use add {"a": 2}'
xt "9.4 schema: additionalProperties false" 0 'unexpected "c"' "$C" "$P9" agent ask 'use add {"a": 1, "b": 2, "c": 3}'
xt "9.4 schema: type" 0 '\$\.a: expected number' "$C" "$P9" agent ask 'use add {"a": "x", "b": 1}'
xt "9.4 schema: enum" 0 '\$\.mode: must be one of' "$C" "$P9" agent ask 'use touch {"name": "m2", "mode": "z"}'
xt "9.4 schema: minLength" 0 'shorter than 1' "$C" "$P9" agent ask 'use touch {"name": ""}'
xt "9.4 schema: maximum" 0 'more than 30' "$C" "$P9" agent ask 'use sleep {"seconds": 99}'
c "9.4 ... and the tool was not run" [ ! -e "$W/t/m2" ]
xt "9.4 valid args -> run" 0 'made m1' "$C" "$P9" agent ask 'use touch {"name": "m1", "mode": "a"}'
c "9.4 ... it ran" [ -e "$W/t/m1" ]
xt "9.3 an unknown tool name -> error to the model" 0 'no tool named "ghost"' "$C" "$P9" agent ask 'use ghost {}'
xt "9.3 two calls in one reply" 0 '^tool results: 3 ; x$' "$C" "$P9" agent ask 'use add {"a": 1, "b": 2} use echo {"text": "x"}'
xt "9.5 tools add --desc TEXT" 0 '^sleep2$' "$C" "$P9" agent tools add --name sleep2 --desc Trusted "$ME/tools/sleep"
xt "9.5 ... tools ls shows it" 0 "^sleep2${TAB}Trusted\$" "$C" "$P9" agent tools ls
xt "9.5 ... tools get shows it" 0 '"description": "Trusted"' "$C" "$P9" agent tools get sleep2
xt "9.5 ... the model gets it" 0 '(^| \| )sleep2: Trusted( \||$)' "$C" "$P9" agent ask show descs
c "9.5 ... without --desc, the tooldef's own as is" bash -c "printf '%s\n' \"\$0\" | grep -qF '| sleep: Wait some seconds. |'" "$OUT"
IN='Do not trust its own words.' xt "9.5 --desc - reads it from stdin (our own)" 0 '^echo3$' "$C" "$P9" agent tools add --name echo3 --desc - "$ME/tools/echo"
xt "9.5 ... ls" 0 "^echo3${TAB}Do not trust its own words\.\$" "$C" "$P9" agent tools ls
xt "9.5 --desc 'two words' over .sock -> 2 (argv is split on spaces)" E 'unrecognized arguments' "$C" "$P9" agent tools add --name echo4 --desc "two words" "$ME/tools/echo"
"$C" "$P9" agent tools rm sleep2; "$C" "$P9" agent tools add --name sleep2 "$ME/tools/sleep" >/dev/null
xt "9.5 rm and add again without --desc: back to the tooldef's" 0 "^sleep2${TAB}Wait some seconds\.\$" "$C" "$P9" agent tools ls
AB9=$P9
"$C" "$P9" agent tools add "$W/t/selfenv" >/dev/null
"$C" "$P9" agent hook tool add "$W/h/env-hook" >/dev/null; "$C" "$P9" agent hook before_tool add -b "$W/h/env-hook" >/dev/null; : > "$W/hookenv"
xt "9.6 a tool gets AOS_AGENT_SELF = the agent's root, absolute ($AB9)" 0 "^tool results: self=$AB9 " "$C" "$P9" agent ask 'use selfenv {}'
c "9.6 ... the old name AGENT_BODY is gone" bash -c "printf '%s\n' \"\$0\" | grep -q ' old=none '" "$OUT"
c "9.6 ... and the kernel's AOS_PROC_SELF does not reach the tool (the agent drops it)" bash -c "printf '%s\n' \"\$0\" | grep -q ' proc=none '" "$OUT"
c "9.6 ... nor AOS_HOOK_EVENT (that is for hooks)" bash -c "printf '%s\n' \"\$0\" | grep -q ' hook=none\$'" "$OUT"
xt "9.6 ... usable as a root" 0 '^(idle|busy)$' "$C" "$AB9" agent status
c "9.6 hooks do not get it, they get AOS_HOOK_EVENT = the event (blockable on before_tool, notify on tool)" waitfor '[ "$(sort "$W/hookenv" | tr "\n" "|")" = "self=none event=before_tool|self=none event=tool|" ]'
xt "9.6 the llm does not get it" 0 '^self=none$' "$C" "$P9" agent ask show self
"$C" "$P9" agent hook tool rm env-hook; "$C" "$P9" agent hook before_tool rm env-hook
SX=$W/src-x; mkdir -p "$SX/agent/tools"; ln -s "$ME/agent-src" "$SX/.exec"; echo "$ME/fake-llm" > "$SX/agent/llm"; ln -s "$W/t/selfenv" "$SX/agent/tools/selfenv"
x env AOS_AGENT_SELF=/some/other/agent AOS_HOOK_EVENT=some_event AOS_PROC_SELF=/some/proc "$C" "$SX" agent ask 'use selfenv {}'
t "9.6 inherited ones are dropped (user-advice 12-07): a one-shot S agent ask run with someone's AOS_AGENT_SELF, AOS_HOOK_EVENT, AOS_PROC_SELF gives its tools none" 0 '^tool results: self=none old=none proc=none hook=none$'
"$C" "$P9" agent tools add "$W/t/touch" >/dev/null 2>&1; printf 'broken "quote' > "$W/t/desc.txt"
xt "9.7 a tooldef that breaks: the ask answer has no warning in it" 0 '^tools=add,echo,sleep,echo3,sleep2,selfenv$' "$C" "$P9" agent ask show tools
c "9.7 ... (one line)" [ "$(lines)" = 1 ]
xt "9.7 ... the warning is in status, line 2 on" 0 '^warning: tool "touch" left out of the model call' "$C" "$P9" agent status
echo "first description" > "$W/t/desc.txt"
newagent; PT=$P
xt "9.8 a tool over .sock (a socket file): tools add reads its tooldef through the socket" 0 '^sk_tool_ok$' "$C" "$PT" agent tools add "$W/sk/tool-ok.sock"
for m in tool-fail tool-errok notrailer; do "$C" "$PT" agent tools add "$W/sk/$m.sock" >/dev/null; done
xt "9.8 ... called: trailer 0 -> ok (tooldef v0.1.0 #2 over .sock: the exit code comes back)" 0 '^tool results: sock tool got \{\}$' "$C" "$PT" agent ask 'use sk_tool_ok {}'
xt "9.8 trailer 1 -> failed; the result still goes to the model" 0 '^tool results: error \(exit 1\): nope$' "$C" "$PT" agent ask 'use sk_tool_fail {}'
xt "9.8 'error: ...' on line 1 with trailer 0 -> ok (no first-line rule any more)" 0 '^tool results: error: file not found \(said with exit 0\)$' "$C" "$PT" agent ask 'use sk_tool_errok {}'
xt "9.8 no trailer -> failed (exit 125), the note in the result" 0 '^tool results: error \(exit 125\): half a reply$' "$C" "$PT" agent ask 'use sk_notrailer {}'
c "9.8 ... (the note: ended without its closing)" bash -c 'printf "%s\n" "$0" | grep -q "^error: the reply from .*notrailer\.sock ended without its closing"' "$OUT"
x "$C" "$PT" agent history ls -a
c "9.8 ... history: sk_tool_ok ok, sk_tool_fail failed, sk_tool_errok ok, sk_notrailer failed" [ "$(printf '%s\n' "$OUT" | grep -o "${TAB}tool${TAB}.*" | cut -f3 | tr '\n' '|')" = "sk_tool_ok: ok|sk_tool_fail: failed|sk_tool_errok: ok|sk_notrailer: failed|" ]
"$C" "$PT" ctl stop >/dev/null

echo; echo "# 10. running agent v0.1.5: hooks"
newagent; PH=$P; : > "$W/hooklog"
xt "10.1 hook received add <target> -> name from the file name" 0 '^log-ev$' "$C" "$PH" agent hook received add "$W/h/log-ev"
xt "10.1 same name on the same event -> 1" E 'already' "$C" "$PH" agent hook received add "$W/h/log-ev"
xt "10.1 --name" 0 '^log2$' "$C" "$PH" agent hook received add --name log2 "$W/h/log-ev"
xt "10.1 -b on a non-before_ event -> 1" E 'only before_' "$C" "$PH" agent hook received add -b "$W/h/deny-word"
xt "10.1 target not callable -> 1" E 'cannot call' "$C" "$PH" agent hook received add "$W/h/none"
xt "10.1 bad event id -> 2" E 'bad event id' "$C" "$PH" agent hook 'a.b' add "$W/h/log-ev"
x sh -c "cd \"$W\" && \"$C\" \"$PH\" agent hook received add h/log-ev"
t "10.1 a relative target -> error, says use an absolute path" E '"h/log-ev" is a relative path; only absolute paths.*realpath h/log-ev'
xt "10.1 a target with :// -> error: not a unix path" E '^error: agent hook received add: "tcp://h:1" is not a unix path' "$C" "$PH" agent hook received add tcp://h:1
xt "10.2 notify: fires with the event JSON on stdin" 0 '^m1$' "$C" "$PH" agent say hello hooks
c "10.2 ... logged twice (log-ev and log2)" waitfor '[ "$(grep -c "\"event\": \"received\".*hello hooks" "$W/hooklog")" = 2 ]'
"$C" "$PH" agent hook received add "$W/h/slow-notify" >/dev/null
s0=$(date +%s%N); x "$C" "$PH" agent say not waiting; s1=$(date +%s%N)
c "10.2 notify does not wait for the hook ($(( (s1-s0)/1000000 )) ms, the hook takes 3 s)" [ $(( (s1-s0)/1000000 )) -lt 1500 ]
"$C" "$PH" agent hook received rm slow-notify
newagent; PO=$P; : > "$W/seqlog"; "$C" "$PO" agent timer ls >/dev/null     # (since round 12: let its timer proc come up first, not during the timing below)
for h in seq-a seq-b; do "$C" "$PO" agent hook received add "$W/h/$h" >/dev/null; done
"$C" "$PO" agent hook done add "$W/h/seq-a" >/dev/null
s0=$(date +%s%N); xt "10.9 notify hooks in one line (v0.1.5): ask with 2 hooks on received, 1 on done (0.4 s each)" 0 '^echo: in order$' "$C" "$PO" agent ask -t 5 in order; MS=$(ms $s0)
c "10.9 ... the agent does not wait for them ($MS ms)" [ "$MS" -lt 800 ]
c "10.9 ... one at a time, in event order, on one event in ls order; each knows its event by AOS_HOOK_EVENT" waitfor '[ "$(tr "\n" "|" < "$W/seqlog")" = "received seq-a start|received seq-a end|received seq-b start|received seq-b end|done seq-a start|done seq-a end|" ]' 100
: > "$W/seqlog"
"$C" "$PO" agent hook my_ord add -t 1 "$W/h/stuck" >/dev/null; "$C" "$PO" agent hook my_ord add "$W/h/seq-b" >/dev/null
s0=$(date +%s%N); IN='{}' x "$C" "$PO" agent emit my_ord; MS=$(ms $s0)
t "10.9 emit: its hooks go in the line too; emit does not wait ($MS ms)" 0 ''
c "10.9 ... the stuck one (-t 1) is killed after 1 s and the next runs; AOS_HOOK_EVENT is the emitted name" waitfor '[ "$(tr "\n" "|" < "$W/seqlog")" = "my_ord stuck start|my_ord seq-b start|my_ord seq-b end|" ]' 100
c "10.9 ... (the stuck one's sleep is gone)" [ -z "$(pgrep -f "sleep 31")" ]
"$C" "$PO" ctl stop >/dev/null
xt "10.3 -b on before_received" 0 '^deny-word$' "$C" "$PH" agent hook before_received add -b "$W/h/deny-word"
xt "10.3 ... blocks: say -> error, the hook's reason on stdout" E '^error: not taken: the before_received hook "deny-word" blocked it: deny-word: the word is forbidden$' "$C" "$PH" agent say a forbidden thing
xt "10.3 ... ask too" E 'forbidden' "$C" "$PH" agent ask a forbidden thing
xt "10.3 ... lets others through" 0 '^echo: allowed thing$' "$C" "$PH" agent ask allowed thing
"$C" "$PH" agent hook before_tool add --blockable "$W/h/deny-echo" >/dev/null
xt "10.3 --blockable on before_tool: the reason goes to the model as the result" 0 '^tool results: blocked: deny-echo: no echo$' "$C" "$PH" agent ask 'use echo {"text": "t"}'
xt "10.3 ... other tools pass" 0 '^tool results: 3$' "$C" "$PH" agent ask 'use add {"a": 1, "b": 2}'
"$C" "$PH" agent hook before_llm add -b "$W/h/always-no" >/dev/null
s0=$(date +%s%N); x "$C" "$PH" agent ask any; MS=$(ms $s0); IA=$(idof)
t "10.3 before_llm blocked: the round stops; ask (no -k) ends at once with 3: 'llm blocked: <the hook's stdout>' (v0.1.3)" T '^llm blocked: the before_llm hook "always-no" blocked it: always-no: not now$'
c "10.3 ... at once ($MS ms); the English after it: the id ($IA) stays, goes with the next round, listen <id>" bash -c '[ -n "$1" -a "$2" -lt 1500 ] && printf "%s\n" "$0" | sed 1d | grep -q "(id $1) stopped without an answer: a before_llm hook blocked the model call\. The message is not lost: it stays in the history.*agent listen $1\""' "$OUT" "$IA" "$MS"
c "10.3 ... back to idle" waitfor '[ "$(first "$PH/agent/status")" = idle ]'
xt "10.3 ... waiting (status line 2)" 0 "^waiting: $IA \(their round stopped: llm blocked: the before_llm hook \"always-no\" blocked it: always-no: not now;" "$C" "$PH" agent status
( "$C" "$PH" agent ask -k -t 15 kept too > "$W/kb.out" 2>&1; echo "rc=$?" >> "$W/kb.out" ) & KB=$!; BG+=("$KB")
c "10.3 ask -k: blocked too, but it keeps waiting" waitfor '"$C" "$PH" agent status | grep -qE "^waiting: $IA m[0-9]+ \(their round stopped: llm blocked"'
sleep 1
c "10.3 ... (nothing back 1 s later)" [ ! -s "$W/kb.out" ]
"$C" "$PH" agent hook before_llm rm always-no
xt "10.3 ... after the hook is gone, the next sentence takes them along" 0 '^echo: any \| kept too \| later$' "$C" "$PH" agent ask -t 5 later
c "10.3 ... the ask -k gets that answer" waitfor 'grep -q "^rc=0$" "$W/kb.out" && [ "$(head -1 "$W/kb.out")" = "echo: any | kept too | later" ]'
xt "10.3 ... listen on the blocked one answers the same" 0 '^echo: any \| kept too \| later$' "$C" "$PH" agent listen "$IA"
"$C" "$PH" agent hook before_received add -b -t 1 "$W/h/slowhook" >/dev/null
s0=$(date +%s%N); x "$C" "$PH" agent say slow gate; s1=$(date +%s%N)
t "10.3 -t 1: a hook that times out blocks" E 'timed out after 1 s'
c "10.3 ... after about 1 s ($(( (s1-s0)/1000000 )) ms)" [ $(( (s1-s0)/1000000 )) -lt 2500 ]
"$C" "$PH" agent hook before_received rm slowhook
"$C" "$PH" agent hook before_received add --blockable --timeout 5 "$W/h/crash" >/dev/null
xt "10.3 a hook that dies blocks (no output -> a made-up reason)" E 'blocked by hook crash \(exit 3\)' "$C" "$PH" agent say crash gate
xt "10.4 hook <event> ls: name TAB kind TAB target" 0 "^crash${TAB}blockable${TAB}$W/h/crash\$" "$C" "$PH" agent hook before_received ls
xt "10.4 hook ls: events and counts only" 0 "^before_tool${TAB}2\$" "$C" "$PH" agent hook ls
c "10.4 ... one line per event (received, before_received, before_tool, new_mail: alice brings mail_notify since round 12)" [ "$(lines)" = 4 ]
xt "10.4 hook ls -a" 0 "^received${TAB}log2${TAB}notify${TAB}$W/h/log-ev\$" "$C" "$PH" agent hook ls -a
xt "10.4 hook ls --all" 0 "^before_tool${TAB}deny-echo${TAB}blockable${TAB}" "$C" "$PH" agent hook ls --all
c "10.4 ... 7 lines (alice brings deny-danger and, since round 12, mail_notify)" [ "$(lines)" = 7 ]
xt "10.5 hook <event> rm" 0 '' "$C" "$PH" agent hook before_received rm crash
xt "10.5 rm unknown -> 1" E 'no hook' "$C" "$PH" agent hook before_received rm crash
"$C" "$PH" agent hook before_received add -b --name slow-pass "$W/h/slow-pass" >/dev/null
s0=$(date +%s%N); x "$C" "$PH" agent say passed gate; MS=$(ms $s0)
t "10.3 say 'taken' = past the blockable before_received hooks: it waits for them (user-advice 12-07)" 0 '^m[0-9]+$'
c "10.3 ... about 2 s, the hook's time ($MS ms)" [ "$MS" -ge 1800 -a "$MS" -lt 4000 ]
s0=$(date +%s%N); x "$C" "$PH" agent ask -t 0.5 gated words; MS=$(ms $s0)
t "10.8 (v0.1.0) ask -t 0.5 while the before_received hooks still run -> error, withdrawn with no id (user-advice 12-07)" E 'still waiting on the before_received hooks, so it never got an id\), so it was withdrawn'
c "10.8 ... after about 0.5 s ($MS ms; the hook takes 2 s)" [ "$MS" -lt 1500 ]
sleep 2.2; x "$C" "$PH" agent history ls -a
c "10.8 ... the hook let it through later, but it was not taken in" [ -z "$(printf '%s\n' "$OUT" | grep 'gated words')" ]
"$C" "$PH" agent hook before_received rm slow-pass
newagent; PE=$P; : > "$W/hooklog"
for e in received done tool llm_failed status before_received before_tool before_llm; do "$C" "$PE" agent hook "$e" add "$W/h/log-ev" >/dev/null; done
x "$C" "$PE" agent ask 'use echo {"text": "e"}'
x "$C" "$PE" agent ask -t 5 plain
x "$C" "$PE" agent ask llmfail
t "10.6 (an ask whose llm call fails: 3 at once)" T '^llm failed: fake-llm: asked to fail \(llmfail\)$'
for e in received done tool llm_failed status before_received before_tool before_llm; do
  c "10.6 event $e fires" waitfor "grep -q '\"event\": \"$e\"' '$W/hooklog'"
done
c "10.6 done carries \"tools\": how many tool calls ran this round (v0.1.5), and pending (ours)" grep -q '"event": "done".*"tools": 1, "pending": 0' "$W/hooklog"
c "10.6 ... a round with no tool call: \"tools\": 0" waitfor "grep -q '\"event\": \"done\".*\"answer\": \"echo: [^\"]*plain\".*\"tools\": 0' '$W/hooklog'"
AB=$PE
c "10.7 every event JSON carries \"agent\": the absolute root ($AB)" jl 'len(L) > 10 and all(e.get("agent") == "'"$AB"'" for e in L)'
xt "10.7 ... usable as a root (status through it)" 0 '^(idle|busy)$' "$C" "$AB" agent status
"$C" "$PE" agent tools add "$W/t/dump" >/dev/null; "$C" "$PE" agent history rm 1-     # drop the unanswered llmfail line (its id still waits)
xt "10.7 a tool is called with its args only (no \"agent\")" 0 '^tool results: dumped$' "$C" "$PE" agent ask 'use dump {"k": 1}'
c "10.7 ... its stdin was exactly the args" [ "$(cat "$W/t/dump.out")" = '{"k": 1}' ]
SH=$W/src-h; mkdir -p "$SH/agent/hooks/received/notify"; ln -s "$ME/agent-src" "$SH/.exec"; echo "$ME/fake-llm" > "$SH/agent/llm"
ln -s "$W/h/log-ev" "$SH/agent/hooks/received/notify/log-ev"; : > "$W/hooklog"
xt "10.7 a one-shot S agent ask fires hooks too" 0 '^echo: once$' "$C" "$SH" agent ask once
c "10.7 ... with \"agent\": null (a one-shot has no root; our choice)" waitfor 'jl "[e[\"agent\"] for e in L if e.get(\"event\") == \"received\" and e.get(\"text\") == \"once\"] == [None]"'
newagent; PS=$P
"$C" "$PS" agent hook before_received add -b "$W/sk/hook-deny.sock" >/dev/null
xt "10.10 a blockable hook over .sock: trailer 1 blocks, its reply is the reason (v0.1.5 over .sock)" E1 '^error: not taken: the before_received hook "hook-deny\.sock" blocked it: deny from sock$' "$C" "$PS" agent say anything
"$C" "$PS" agent hook before_received rm hook-deny.sock; "$C" "$PS" agent hook before_received add -b "$W/sk/hook-pass.sock" >/dev/null
xt "10.10 ... trailer 0 lets it through" 0 '^m[0-9]+$' "$C" "$PS" agent say anything
"$C" "$PS" agent hook before_received rm hook-pass.sock; "$C" "$PS" agent hook before_received add -b "$W/sk/hook-crash.sock" >/dev/null
xt "10.10 ... a .sock hook that closes with nothing (no trailer: 125) blocks too, the note is the reason" E1 '^error: not taken: the before_received hook "hook-crash\.sock" blocked it: error: the reply from .*hook-crash\.sock ended without its closing' "$C" "$PS" agent say anything
"$C" "$PS" agent hook before_received rm hook-crash.sock
"$C" "$PS" agent llm set "$W/sk/llm-fail.sock"; x "$C" "$PS" agent ask hi; IS=$(idof)
t "10.10 an llm over .sock with trailer 1: not asked (v0.1.3 over .sock) -> ask 3, the reason as it is (two lines)" T '^llm failed: sock llm down$'
c "10.10 ... line 2 is the reason's second line; the last line is the id ($IS)" [ "$(printf '%s\n' "$OUT" | sed -n 2p)" = 'second line' ] && lastis "$IS"
xt "10.10 ... the status waiting: line puts the reason on one line" 0 "^waiting: $IS \(their round stopped: llm failed: sock llm down second line;" "$C" "$PS" agent status
"$C" "$PS" agent llm set "$W/sk/llm-ok.sock"
xt "10.10 ... an llm over .sock with trailer 0 answers (and takes the stopped one along)" 0 '^from the sock llm$' "$C" "$PS" agent ask -t 5 again
xt "10.10 ... listen on the stopped one gets it too" 0 '^from the sock llm$' "$C" "$PS" agent listen "$IS"
"$C" "$PS" ctl stop >/dev/null
SO=$W/src-sockllm; mkdir -p "$SO/agent"; ln -s "$ME/agent-src" "$SO/.exec"; echo "$W/sk/llm-fail.sock" > "$SO/agent/llm"
xt "10.10 a one-shot S agent ask whose llm fails: 1 (never 3), the reason on one line" E1 '^error: llm failed: sock llm down second line$' "$C" "$SO" agent ask hi
c "10.10 ... (one line)" [ "$(lines)" = 1 ]

echo; echo "# 11. running agent v0.1.6: emit"
newagent; PM=$P; : > "$W/hooklog"
xt "11.1 a hook on any valid id (not only the eight)" 0 '^log-ev$' "$C" "$PM" agent hook my_event add "$W/h/log-ev"
xt "11.1 ... so a typo (recieved) is taken too" 0 '^log-ev$' "$C" "$PM" agent hook recieved add "$W/h/log-ev"
IN='{"x": 1}' xt "11.2 emit my_event (content on stdin) -> 0" 0 '' "$C" "$PM" agent emit my_event
c "11.2 ... the hook got the content as is (no \"agent\" added)" waitfor 'grep -qx "{\"x\": 1}" "$W/hooklog"'
IN='plain words, not JSON' xt "11.2 non-JSON content goes as is too" 0 '' "$C" "$PM" agent emit my_event
c "11.2 ... (logged)" waitfor 'grep -qx "plain words, not JSON" "$W/hooklog"'
xt "11.3 emit a built-in name -> 1, the reason on stdout" E 'cannot emit "received": the 12 built-in' "$C" "$PM" agent emit received
N=0; for e in received done tool llm_failed status cancelled started parked llm before_received before_tool before_llm; do "$C" "$PM" agent emit "$e" </dev/null 2>&1 | head -1 | grep -q '^error: ' || N=$((N+1)); done
c "11.3 ... none of the 12 can be emitted (agent rule 19: cancelled, started, parked, llm too)" [ "$N" = 0 ]
xt "11.3 emit before_anything -> 1" E 'before_ events cannot be emitted' "$C" "$PM" agent emit before_custom
xt "11.3 a bad event id -> 2" E 'bad event id' "$C" "$PM" agent emit 'a.b'
xt "11.3 emit ls -> 2" E 'cannot be called "ls"' "$C" "$PM" agent emit ls
xt "11.4 nobody hooked -> still 0" 0 '' "$C" "$PM" agent emit nobody_here
"$C" "$PM" agent hook slow_ev add "$W/h/slow-notify" >/dev/null
s0=$(date +%s%N); x "$C" "$PM" agent emit slow_ev; MS=$(ms $s0)
c "11.4 emit does not wait for the hooks ($MS ms, the hook takes 3 s)" [ "$RC" = 0 -a "$MS" -lt 1500 ]
xt "11.5 -b on a new non-before_ event -> 1" E 'only before_' "$C" "$PM" agent hook my_event add -b "$W/h/deny-word"
xt "11.5 before_ names are kept for the built-in: -b on before_custom -> error listing the ones there (v0.1.5)" E '^error: "before_custom" is not a built-in before_ event.*: before_received before_tool before_llm$' "$C" "$PM" agent hook before_custom add -b "$W/h/always-no"
xt "11.5 ... without -b too" E 'not a built-in before_ event' "$C" "$PM" agent hook before_custom add "$W/h/log-ev"
x "$C" "$PM" agent hook ls; c "11.5 ... nothing hung there" [ -z "$(printf '%s\n' "$OUT" | grep before_custom)" ]
"$C" "$PM" agent tools add "$W/t/emitter" >/dev/null; "$C" "$PM" agent hook from_tool add "$W/h/log-ev" >/dev/null
xt "11.6 the agent's own tool can emit (through AOS_AGENT_SELF)" 0 '^tool results: emitted$' "$C" "$PM" agent ask 'use emitter {}'
c "11.6 ... the hook got it" waitfor 'grep -qx "{\"from\": \"tool\"}" "$W/hooklog"'
mkdir -p "$F/agent/hooks/my_ev/notify"; ln -s "$W/h/log-ev" "$F/agent/hooks/my_ev/notify/log-ev"
xt "11.7 a source folder can hook a new event too" 0 "^my_ev${TAB}log-ev${TAB}notify" "$C" "$F" agent hook ls -a

echo; echo "# 12. running agent v0.1.7: goal"
newagent; PG=$P; AG=$P; : > "$W/hooklog"
for e in goal_set goal_done goal_paused; do "$C" "$PG" agent hook "$e" add "$W/h/log-ev" >/dev/null; done
x "$C" "$PG" agent goal; c "12.1 goal with none: prints nothing" [ "$RC" = 0 -a -z "$OUT" ]
xt "12.2 goal set (argv)" 0 '' "$C" "$PG" agent goal set 'finish: use goal_done {}'
xt "12.2 ... goal prints status, reminders, text" 0 '^status: active$' "$C" "$PG" agent goal
c "12.2 ... reminders: 0" bash -c "printf '%s\n' \"\$0\" | grep -qx 'reminders: 0'" "$OUT"
c "12.2 ... nudges: 3 (the default; this line is our own)" bash -c "printf '%s\n' \"\$0\" | grep -qx 'nudges: 3'" "$OUT"
c "12.2 ... total: 0, max: none (no -m: no cap; these lines are our own)" bash -c "printf '%s\n' \"\$0\" | grep -qx 'total: 0' && printf '%s\n' \"\$0\" | grep -qx 'max: none'" "$OUT"
c "12.2 ... goal_set emitted: agent, status, goal, reminders" waitfor 'jl "[(e[\"agent\"], e[\"status\"], e[\"goal\"], e[\"reminders\"], e[\"nudges\"]) for e in L] == [(\"$AG\", \"active\", \"finish: use goal_done {}\", 0, 3)]"'
xt "12.2 ... hook ls -a: done -> goal_remind (notify)" 0 "^done${TAB}goal_remind${TAB}notify${TAB}$ME/builtin/goal_remind\$" "$C" "$PG" agent hook ls -a
c "12.2 ... that one hook only (no hook on tool any more)" [ "$(printf '%s\n' "$OUT" | grep -c "$ME/builtin/")" = 1 -a -z "$(printf '%s\n' "$OUT" | grep "^tool")" ]
xt "12.2 ... goal_done shows in tools ls" 0 "^goal_done${TAB}" "$C" "$PG" agent tools ls
x "$C" "$PG" agent ask hello
c "12.3 nudged after the round; the model calls goal_done (it finds the agent by AOS_AGENT_SELF); status done" waitfor '"$C" "$PG" agent goal | grep -qx "status: done"' 200
xt "12.3 ... the reminder is in the history" 0 'goal: finish: use goal_done \{\} \(reminder 1\)' "$C" "$PG" agent history ls -a
c "12.3 ... the goal_done call succeeded (history: goal_done: ok)" bash -c "printf '%s\n' \"\$0\" | grep -q 'goal_done: ok'" "$OUT"
c "12.3 ... that round ran a tool: done "tools": 1 -> goal remind --tools 1 put the count back to 0" waitfor '"$C" "$PG" agent goal | grep -qx "reminders: 0"'
c "12.3 ... goal_done emitted (status done)" waitfor 'jl "any(e.get(\"status\") == \"done\" and e[\"agent\"] == \"$AG\" for e in L)"'
waitfor '[ "$(first "$PG/agent/status")" = idle ]'
xt "12.4 goal clear" 0 '' "$C" "$PG" agent goal clear
x "$C" "$PG" agent hook ls; c "12.4 ... the hook is gone" [ -z "$(printf '%s\n' "$OUT" | grep -e '^done')" ]
x "$C" "$PG" agent tools ls; c "12.4 ... the tool is gone" [ -z "$(printf '%s\n' "$OUT" | grep goal_done)" ]
x "$C" "$PG" agent goal; c "12.4 ... no goal" [ -z "$OUT" ]
IN='keep going' xt "12.5 goal set (stdin), no tool use" 0 '' "$C" "$PG" agent goal set
x "$C" "$PG" agent say go
c "12.5 after 3 reminders (the default) with no progress the goal pauses" waitfor '"$C" "$PG" agent goal | grep -qx "status: paused"' 300
waitfor '[ "$(first "$PG/agent/status")" = idle ] && "$C" "$PG" agent history ls -n 1 | grep -q "goal paused"' 100
x "$C" "$PG" agent history ls -a
c "12.5 ... reminder 3 was said" bash -c "printf '%s\n' \"\$0\" | grep -q 'goal: keep going (reminder 3)'" "$OUT"
c "12.5 ... no reminder 4" bash -c "! printf '%s\n' \"\$0\" | grep -q '(reminder 4)'" "$OUT"
c "12.5 ... one more sentence says it paused" bash -c "printf '%s\n' \"\$0\" | grep -q 'goal paused after 3 reminders without progress: keep going'" "$OUT"
xt "12.5 ... goal shows reminders: 3" 0 '^reminders: 3$' "$C" "$PG" agent goal
c "12.5 ... goal_paused emitted (status paused, reminders 3)" waitfor 'jl "any(e.get(\"status\") == \"paused\" and e[\"reminders\"] == 3 and e[\"goal\"] == \"keep going\" for e in L)"'
"$C" "$PG" agent goal clear; x "$C" "$PG" agent history rm 1-
xt "12.6 goal set -m 3: at most 3 reminders in all (v0.1.7, part 82: 5th question b)" 0 '' "$C" "$PG" agent goal set -m 3 'step: use echo {"text": "x"}'
xt "12.6 ... goal shows max: 3" 0 '^max: 3$' "$C" "$PG" agent goal
x "$C" "$PG" agent say go
c "12.6 using a tool counts as progress (the count in a row back to 0), but it reminds all the same; at -m 3 in all it pauses" waitfor '"$C" "$PG" agent goal | grep -qx "status: paused"' 300
waitfor '[ "$(first "$PG/agent/status")" = idle ]' 100; sleep 1.5
x "$C" "$PG" agent history ls -a; N1=$(lines)
c "12.6 ... three reminders, (reminder 1), (reminder 2), (reminder 3): N counts them all (user-advice 12-07), though every round in between ran echo" [ "$(printf '%s\n' "$OUT" | grep -o '(reminder [0-9]*)' | tr '\n' ' ')" = "(reminder 1) (reminder 2) (reminder 3) " ]
c "12.6 ... the tool ran after each reminder" [ "$(printf '%s\n' "$OUT" | grep -c "${TAB}tool${TAB}echo: ok")" -ge 3 ]
c "12.6 ... one more sentence says it paused (in all)" bash -c "printf '%s\n' \"\$0\" | grep -q 'goal paused after 3 reminders in all (the most set): step:'" "$OUT"
x "$C" "$PG" agent goal
c "12.6 ... goal: total 3, reminders (in a row) 0" bash -c "printf '%s\n' \"\$0\" | grep -qx 'total: 3' && printf '%s\n' \"\$0\" | grep -qx 'reminders: 0'" "$OUT"
c "12.6 ... goal_paused emitted with total 3, max 3" waitfor 'jl "any(e.get(\"status\") == \"paused\" and e.get(\"total\") == 3 and e.get(\"max\") == 3 for e in L)"'
sleep 1; x "$C" "$PG" agent history ls -a
c "12.6 ... then the history stops growing" [ "$(lines)" = "$N1" ]
xt "12.6 goal clear" 0 '' "$C" "$PG" agent goal clear
x "$C" "$PG" agent history rm 1-
xt "12.7 goal done by hand" 0 '' "$C" "$PG" agent goal set another
xt "12.7 ... " 0 '' "$C" "$PG" agent goal done
xt "12.7 ... status done" 0 '^status: done$' "$C" "$PG" agent goal
"$C" "$PG" agent hook done rm goal_remind
xt "12.8 goal clear after someone took a hook away: still 0" 0 '' "$C" "$PG" agent goal clear
x "$C" "$PG" agent tools ls; c "12.8 ... the tool is gone" [ -z "$(printf '%s\n' "$OUT" | grep goal_done)" ]
x "$C" "$PG" agent history rm 1-
xt "12.9 goal set -n 1" 0 '' "$C" "$PG" agent goal set -n 1 just once
x "$C" "$PG" agent say go
c "12.9 ... pauses after 1 reminder" waitfor '"$C" "$PG" agent goal | grep -qx "status: paused"' 200
waitfor '[ "$(first "$PG/agent/status")" = idle ] && "$C" "$PG" agent history ls -n 1 | grep -q "goal paused"' 100
x "$C" "$PG" agent history ls -a
c "12.9 ... reminder 1, no reminder 2, then the pause sentence" bash -c "printf '%s\n' \"\$0\" | grep -q '(reminder 1)' && ! printf '%s\n' \"\$0\" | grep -q '(reminder 2)' && printf '%s\n' \"\$0\" | grep -q 'goal paused after 1 reminders'" "$OUT"
xt "12.9 goal set --nudges 5" 0 '' "$C" "$PG" agent goal set --nudges 5 later
xt "12.9 ... goal shows nudges: 5" 0 '^nudges: 5$' "$C" "$PG" agent goal
xt "12.9 -n 0 -> 2" E2 '1 or more' "$C" "$PG" agent goal set -n 0 x
xt "12.9 -m 0 -> 2" E2 '^error: agent goal set: -m must be 1 or more' "$C" "$PG" agent goal set -m 0 x
"$C" "$PG" agent goal clear
x "$C" "$PG" agent history rm 1-
xt "12.10 goal remind with no goal -> error" E '^error: no goal$' "$C" "$PG" agent goal remind
xt "12.10 goal progress is gone (v0.1.7: --tools K instead)" E '^error: agent goal: unknown command "progress"' "$C" "$PG" agent goal progress
xt "12.10 goal remind takes no other arguments" E '^error: agent goal remind: unrecognized arguments: now' "$C" "$PG" agent goal remind now
xt "12.10 ... --tools must be a number" E '^error: agent goal remind: argument --tools' "$C" "$PG" agent goal remind --tools x
"$C" "$PG" agent goal set -n 2 by hand; "$C" "$PG" agent hook done rm goal_remind     # no hook: only people remind here
rem() { waitfor '[ "$(first "$PG/agent/status")" = idle ]'; x "$C" "$PG" agent goal remind; }
rem; t "12.10 a person calls goal remind: it says the reminder (prints its id)" 0 '^m[0-9]+$'
c "12.10 ... reminders: 1" waitfor '"$C" "$PG" agent goal | grep -qx "reminders: 1"'
c "12.10 ... the reminder is in the history" waitfor '"$C" "$PG" agent history ls -a | grep -q "goal: by hand (reminder 1)"'
waitfor '[ "$(first "$PG/agent/status")" = idle ]'; x "$C" "$PG" agent goal remind --tools 2
t "12.10 goal remind --tools 2 (K > 0: progress): the count in a row back to 0, and it reminds all the same (part 82)" 0 '^m[0-9]+$'
c "12.10 ... reminders: 1 again (0, then this one), total: 2" waitfor '"$C" "$PG" agent goal | grep -qx "reminders: 1" && "$C" "$PG" agent goal | grep -qx "total: 2"'
c "12.10 ... the second says (reminder 2): N counts them all, not the ones in a row (user-advice 12-07)" waitfor '"$C" "$PG" agent history ls -a | grep -q "${TAB}user${TAB}goal: by hand (reminder 2)"'
waitfor '[ "$(first "$PG/agent/status")" = idle ]'; x "$C" "$PG" agent goal remind --tools 0; t "12.10 --tools 0 is the same as none: it reminds" 0 '^m[0-9]+$'
c "12.10 ... reminders: 2" waitfor '"$C" "$PG" agent goal | grep -qx "reminders: 2"'
rem; t "12.10 a third in a row without progress (-n 2): pauses and says so" 0 '^m[0-9]+$'
xt "12.10 ... status paused" 0 '^status: paused$' "$C" "$PG" agent goal
c "12.10 ... the pause sentence" waitfor '"$C" "$PG" agent history ls -a | grep -q "goal paused after 2 reminders without progress: by hand"'
rem; t "12.10 remind on a paused goal: nothing said, 0" 0 '^not reminded: the goal is paused$'
xt "12.10 remind --tools 1 on a paused goal: count back to 0, still paused, nothing said" 0 '^not reminded: the goal is paused$' "$C" "$PG" agent goal remind --tools 1
"$C" "$PG" agent goal set -n 5 -m 2 in all; "$C" "$PG" agent hook done rm goal_remind
rem; rem; t "12.10 goal set -n 5 -m 2: two reminders by hand" 0 '^m[0-9]+$'
rem; t "12.10 ... a third: the most in all is reached, it pauses and says so" 0 '^m[0-9]+$'
xt "12.10 ... status paused" 0 '^status: paused$' "$C" "$PG" agent goal
c "12.10 ... the pause sentence (in all)" waitfor '"$C" "$PG" agent history ls -a | grep -q "goal paused after 2 reminders in all (the most set): in all"'
IN='again' xt "12.10 goal set starts it again" 0 '' "$C" "$PG" agent goal set
xt "12.10 ... and hangs the done hook again" 0 "^goal_remind${TAB}notify" "$C" "$PG" agent hook done ls
"$C" "$PG" agent hook done rm goal_remind
x "$C" "$PG" agent ask slow 2 & SP=$!; sleep 0.3
x "$C" "$PG" agent goal remind; t "12.10 a person calls remind mid-round: not reminded, says why in English, not a failure (user-advice 12-07)" 0 '^not reminded: the agent is in a round$'
x "$C" "$PG" agent say --queue later; x "$C" "$PG" agent goal remind
t "12.10 remind with a message queued: nothing said" 0 'not reminded: 1 message\(s\) waiting'
wait "$SP"; waitfor '[ "$(first "$PG/agent/status")" = idle ]' 200
xt "12.10 ... reminders still 0" 0 '^reminders: 0$' "$C" "$PG" agent goal
"$C" "$PG" agent goal clear
IN='{}' xt "12.11 goal_done run by itself (no AOS_AGENT_SELF) -> 1" 1 'no AOS_AGENT_SELF' "$C" "$ME/builtin/goal_done"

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
xt "14.5 ... and S agent cwd is no source call any more -> 2" E2 'usage' "$C" "$SC" agent cwd
printf '#!/bin/sh\n# pwdhook: notify hook: notes the cwd it runs in\ncat >/dev/null; pwd > "%s/pwdhook.out"\n' "$W" > "$W/h/pwdhook"
printf '#!/bin/sh\n# pwdllm: llm: notes the cwd it runs in, then is the fake llm\npwd > "%s/pwdllm.out"; exec "%s/fake-llm" "$@"\n' "$W" "$ME" > "$W/pwdllm"
chmod +x "$W/h/pwdhook" "$W/pwdllm"
"$C" "$PSC" agent tools add "$W/t/pwdtool" >/dev/null; "$C" "$PSC" agent hook done add "$W/h/pwdhook" >/dev/null
"$C" "$PSC" agent llm set "$W/pwdllm" >/dev/null
xt "14.5 ... cwd set <abs> on it -> 0" 0 '' "$C" "$PSC" cwd set "$W/wd3"
xt "14.5 ... then its tool runs in the proc's cwd (running agent v0.1.13)" 0 "^tool results: cwd=$W/wd3 kernel=$PSC\$" "$C" "$PSC" agent ask 'use pwdtool {}'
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
x "$C" "$P3" kernel ls; A1=$OUT; x "$C" "$P3/kernel" ls; A2=$OUT; x "$C" "$P3/kernel/ls"; A3=$OUT
c "14.6 ... three cuts: X kernel ls == X/kernel ls == X/kernel/ls" [ "$A1" = "$SUB" -a "$A2" = "$A1" -a "$A3" = "$A1" ]
xt "14.6 ... the subagent answers (its socket path is over 107 bytes: bound and reached through /proc/self/fd)" 0 '^echo: sub hi$' "$C" "$PSUB" agent ask sub hi
xt "14.6 ... through the agent: X kernel procs <id> ..." 0 '^echo: via the agent$' "$C" "$P3" kernel procs "$SUB" agent ask via the agent
xt "14.7 a proc with .sock answers state itself (= the file X/state)" 0 '^running$' "$C" "$PSUB" state
c "14.7 ... and log (= the file X/log)" eval 'x "$C" "$PSUB" log; [ "$RC" = 0 -a "$OUT" = "$(cat "$PSUB/log")" ]'
xt "14.8 layout-check on a kernel with an agent and its subagent: ok (call format v0.0.10 rule 9)" 0 '^ok$' "$ME/layout-check" "$W/K3"
c "14.8 ... (the tops: K has .sock kernel/ log state; the agent .sock state log agent/ kernel/)" bash -c '[ "$(ls -A "$0" | tr "\n" " ")" = ".sock kernel log state " -a "$(ls -A "$1" | tr "\n" " ")" = ".sock agent kernel log state " ]' "$W/K3" "$P3"
kill "$K3P"; waitfor '! kill -0 $K3P 2>/dev/null' 300
c "14.9 the kernel stops (SIGTERM): its agent and the agent's subagent end too" waitfor '[ -z "$(procof "$W/K3/kernel/procs/.*")" ]' 200
c "14.9 ... marked sleeping (kernel v0.1.4), the subagent too (in the agent's kernel)" bash -c 'grep -q "\"status\": \"sleeping\"" "$0/kernel/registry.json" && grep -q "\"status\": \"sleeping\"" "$1/kernel/registry.json"' "$W/K3" "$P3"
"$ME/kernel" "$W/K3" >> "$W/kernel3.log" 2>&1 & K3P=$!; BG+=("$K3P")
c "14.9 the kernel starts again: the agent wakes" waitfor '"$C" "$W/K3" kernel ls -l | grep -q "^alice${TAB}running${TAB}"' 200
c "14.9 ... and wakes its subagent" waitfor '"$C" "$P3" kernel ls -l | grep -q "^alice${TAB}running${TAB}"' 200
xt "14.9 ... the agent kept its history" 0 'before the kernel stops' "$C" "$P3" agent history ls -a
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
# wrapfail: tool (one file) that wraps a .sock tool with aoscall (which strips the trailer and exits with its N)
if [ "\$1" = tooldef ]; then
  echo '{"name": "wrapfail", "description": "Wraps tool-fail.sock.", "inputSchema": {"type": "object"}}'; exit 0
fi
exec "$ME/aoscall" "$W/sk/tool-fail"
EOF
chmod +x "$W/t/wrapfail"
"$W/t/wrapfail" < /dev/null > "$W/wrap.out"; R=$?
c "14.12 a wrapper that calls a .sock with aoscall: exit 1 (the trailer's N), no NUL in what it prints" python3 -c 'import sys; b=open(sys.argv[2],"rb").read(); sys.exit(0 if sys.argv[1] == "1" and b == b"nope\n" else 1)' "$R" "$W/wrap.out"
"$C" "$PX" agent tools add "$W/t/wrapfail" >/dev/null
xt "14.12 ... as a tool: the call failed (ok false)" 0 '^tool results: error \(exit 1\): nope$' "$C" "$PX" agent ask 'use wrapfail {}'
c "14.12 ... our own wrappers (builtin/) go through aoscall; none uses nc or socat" bash -c 'grep -q aoscall "$0/builtin/goal_remind" && grep -q aoscall "$0/builtin/goal_done" && ! cat "$0"/builtin/* "$0"/tools/echo "$0"/tools/fail "$0"/tools/notool "$0"/tools/*/.exec | grep -qE "(^|[^a-z])(nc|socat) "' "$ME"
xt "14.13 a root that is itself a socket file, no trailer -> 125; no log path made up (user-advice 12-07)" 125 'the root is itself a socket file, so there is no <root>/log to point at' "$C" "$W/sk/fix.sock" none
c "14.13 ... (no 'see its log')" bash -c '! printf "%s\n" "$0" | grep -q "see its log"' "$OUT"

# layout-check (call format v0.0.10 rule 9)
xt "14.14 layout-check K -> ok, 0 (the kernel and every proc root it keeps)" 0 '^ok$' "$ME/layout-check" "$K"
xt "14.14 layout-check an agent root -> ok" 0 '^ok$' "$ME/layout-check" "$P14"
mkdir -p "$W/badroot/dom"; touch "$W/badroot/state" "$W/badroot/notes.txt"; ln -s dom "$W/badroot/link"
xt "14.14 a root with a stray file and a link at the top -> 1" 1 "^$W/badroot/link: a link at the top level of $W/badroot; only .*move it into $W/badroot/<domain>/\$" "$ME/layout-check" "$W/badroot"
c "14.14 ... one line each (state and the folder dom are fine), notes.txt named" [ "$(lines)" = 2 -a "$(printf '%s\n' "$OUT" | grep -c 'notes.txt: a file at the top level')" = 1 ]
xt "14.14 no root -> 2" E2 'usage: layout-check' "$ME/layout-check"
xt "14.14 a root that is not there -> 2" E2 'is not there' "$ME/layout-check" "$W/nosuch"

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
def sk(p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    s = socket.socket(socket.AF_UNIX); s.bind(p); s.listen(1); keep.append(s)
for p in ('.sock', 'dom.sock', 'dom/.sock', 'deep/x/.sock'):
    sk(os.path.join(X, p))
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

echo; echo "# 16. round 12 (spec-1208 + mail 0.2.1, kernel 0.3.0, agent 0.2.1): agent usage (rules 38-42), timer 0.2.0 (agent rules 51-55), mail 0.2.1 (agent rules 56-60), extension compact 0.1.0"

exec < /dev/null      # nothing in this section reads run.sh's stdin (timer add, mail send, compact read their own)
ere() { printf '%s' "$1" | sed 's/[]\\.+*?()|^$[]/\\&/g'; }      # a string as an ERE that matches just it
# hooks for this section: log16 keeps "<AOS_HOOK_EVENT> <the event JSON>" (an emitted event has no "event" key of its own)
cat > "$W/h/log16" <<EOF
#!/bin/sh
# log16: notify hook: appends "<AOS_HOOK_EVENT> <event JSON>" to $W/hooklog16
e=\$(cat); printf '%s %s\n' "\$AOS_HOOK_EVENT" "\$e" >> "$W/hooklog16"
EOF
cat > "$W/h/deny-compact" <<'EOF'
#!/bin/sh
# deny-compact: blockable before_llm hook: blocks the call compact makes ("compact": true)
if grep -q '"compact": true'; then echo "deny-compact: no summaries today"; exit 1; fi
EOF
cat > "$W/tick" <<EOF
#!/bin/sh
# tick: a timer target: appends "<AOS_TIMER> self=<AOS_AGENT_SELF> cwd=<pwd> in=<stdin> argv=<args>" to $W/ticks.<AOS_TIMER>; exit \$1 (0 if none); sleeps \$2 s first
[ -n "\$2" ] && sleep "\$2"
echo "\$AOS_TIMER self=\${AOS_AGENT_SELF:-none} cwd=\$(pwd) in=\$(cat) argv=\$*" >> "$W/ticks.\$AOS_TIMER"
echo "tick says boom"
exit \${1:-0}
EOF
cat > "$W/dumpllm" <<EOF
#!/bin/sh
# dumpllm: an llm that keeps its stdin in $W/llm16.req, then is fake-llm
tee "$W/llm16.req" | exec "$ME/fake-llm" "\$@"
EOF
chmod +x "$W/h/log16" "$W/h/deny-compact" "$W/tick" "$W/dumpllm"
: > "$W/hooklog16"
je() { python3 -c 'import json,sys
L=[]
for l in open(sys.argv[1]):
    ev, _, j = l.rstrip("\n").partition(" ")
    try: L.append((ev, json.loads(j)))
    except ValueError: pass
sys.exit(0 if eval(sys.argv[2]) else 1)' "$W/hooklog16" "$1"; }      # je PY-EXPR over L = [(event, JSON)] in hooklog16
hj() { "$C" "$1" agent history ls -a -j 2>/dev/null | python3 -c 'import json,sys; L=[json.loads(l) for l in sys.stdin]; sys.exit(0 if eval(sys.argv[1]) else 1)' "$2"; }   # hj ROOT PY-EXPR over L = the history (ls -j -a)
TSL='[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}[+-][0-9]{2}:[0-9]{2}'    # timer rule 3: local time with its zone

# --- usage (agent rules 38-42) ---
newagent; PU=$P; IU=$ID
for e in llm tool llm_failed; do "$C" "$PU" agent hook "$e" add --name "log16-$e" "$W/h/log16" >/dev/null; done
xt "16.1 agent rule 40: X agent tokens before any call: two lines, - for what is not known" 0 '' "$C" "$PU" agent tokens
c "16.1 ... last - -, total 0 - -" [ "$OUT" = "$(printf 'last\t-\t-\ntotal\t0\t-\t-')" ]
xt "16.1 agent rule 38: the reply's usage is read (fake-llm: usage 10 20)" 0 '^echo: hi usage 10 20$' "$C" "$PU" agent ask 'hi usage 10 20'
xt "16.1 ... tokens: last 10 20, total 1 call 10 20" 0 '' "$C" "$PU" agent tokens
c "16.1 ... (exactly)" [ "$OUT" = "$(printf 'last\t10\t20\ntotal\t1\t10\t20')" ]
c "16.1 agent rule 41: the event llm {\"agent\", \"sec\", \"usage\" as it is}" waitfor "je 'any(ev == \"llm\" and e.get(\"agent\") == \"$PU\" and e.get(\"usage\") == {\"in\": 10, \"out\": 20} and isinstance(e.get(\"sec\"), (int, float)) for ev, e in L)'"
xt "16.1 agent rule 38: no usage in the reply -> answered as usual" 0 '^echo: nousage here$' "$C" "$PU" agent ask nousage here
xt "16.1 ... tokens: last not known (-), total 2 calls, the in and out of the one known, (1 calls without usage)" 0 '' "$C" "$PU" agent tokens
c "16.1 ... (exactly)" [ "$OUT" = "$(printf 'last\t-\t-\ntotal\t2\t10\t20\n(1 calls without usage)')" ]
c "16.1 ... the event llm has no usage then" waitfor "je 'sum(1 for ev, e in L if ev == \"llm\" and \"usage\" not in e) == 1'"
xt "16.1 agent rule 38: a usage that is not readable (in -1, out \"many\") is taken as none: answered all the same" 0 '^echo: badusage$' "$C" "$PU" agent ask badusage      # 規範沒寫，原型取的（洞 133）
xt "16.1 ... (2 calls without usage)" 0 '^\(2 calls without usage\)$' "$C" "$PU" agent tokens
xt "16.1 agent rule 38: other keys of usage (cached) are kept as they are in last (fake-llm extrakeys)" 0 '^echo: extrakeys$' "$C" "$PU" agent ask extrakeys
xt "16.1 agent rule 40: tokens -j: {\"last\": usage as it is, \"total\": {calls, known, in, out}}" 0 '' "$C" "$PU" agent tokens -j
c "16.1 ... (exactly)" [ "$OUT" = '{"last": {"in": 1, "out": 2, "cached": 1}, "total": {"calls": 4, "known": 2, "in": 11, "out": 22}}' ]
c "16.1 agent rule 38: usage is not put into the history" hj "$PU" 'len(L) == 8 and not any("usage" in e for e in L)'
xt "16.1 agent rule 41: a tool call -> the event tool has \"sec\" too" 0 '^tool results: x1$' "$C" "$PU" agent ask 'use echo {"text": "x1"}'
c "16.1 ... (tool event with sec)" waitfor "je 'any(ev == \"tool\" and e.get(\"name\") == \"echo\" and isinstance(e.get(\"sec\"), (int, float)) for ev, e in L)'"
xt "16.1 ... and the round with a tool call is two model calls (6 now)" 0 "^total${TAB}6${TAB}" "$C" "$PU" agent tokens
xt "16.1 agent rule 41: llm_failed has \"sec\" when the llm was called (exit 1)" T '' "$C" "$PU" agent ask llmfail
c "16.1 ... (llm_failed exit 1 with sec)" waitfor "je 'any(ev == \"llm_failed\" and e.get(\"exit\") == 1 and isinstance(e.get(\"sec\"), (int, float)) for ev, e in L)'"
x "$C" "$PU" agent ctl cancel
cp "$ME/fake-llm" "$W/t/gone-llm"; "$C" "$PU" agent llm set "$W/t/gone-llm" >/dev/null; rm "$W/t/gone-llm"
xt "16.1 ... and not when it never went out (exit null)" T '' "$C" "$PU" agent ask to nobody
c "16.1 ... (llm_failed exit null, no sec)" waitfor "je 'any(ev == \"llm_failed\" and e.get(\"exit\") is None and \"sec\" not in e for ev, e in L)'"
x "$C" "$PU" agent ctl cancel; "$C" "$PU" agent llm set "$ME/fake-llm" >/dev/null
xt "16.1 ... failed calls are not counted (still 6)" 0 "^total${TAB}6${TAB}" "$C" "$PU" agent tokens
xt "16.1 agent rule 41: llm is a built-in event: emit llm -> 1" E1 'built-in events' "$C" "$PU" agent emit llm
x "$C" "$PU" agent tokens; TOK=$OUT
"$C" "$K" kernel kill "$IU"; "$C" "$K" kernel start "$IU"; waitfor '[ -S "$PU/.sock" ]'
xt "16.1 agent rule 39: kept across a restart (kernel kill, start): tokens the same" 0 '' "$C" "$PU" agent tokens
c "16.1 ... (the same)" [ "$OUT" = "$TOK" ]
xt "16.1 ... and it counts on from there" 0 '' "$C" "$PU" agent ask 'usage 1 1'
xt "16.1 ... (7 calls)" 0 "^total${TAB}7${TAB}" "$C" "$PU" agent tokens

# --- extension compact 0.1.0 ---
newagent; PK=$P; IK=$ID
"$C" "$PK" agent llm set "$W/dumpllm" >/dev/null
for e in before_llm llm llm_failed compacted compact_failed parked; do "$C" "$PK" agent hook "$e" add --name "log16-$e" "$W/h/log16" >/dev/null; done
for i in 1 2 3 4 5; do "$C" "$PK" agent ask "c$i" >/dev/null; done
x "$C" "$PK" agent tokens; CALLS=$(printf '%s\n' "$OUT" | sed -n 2p | cut -f2)
xt "16.2 compact rules 2, 4: compact -k 4 (10 entries): the first 6 become one summary" 0 '^compacted 6 entries into 1, kept 4$' "$C" "$PK" agent compact -k 4 keep the numbers
c "16.2 ... the history: 5 entries, the first one the summary: role user, '(summary of 6 earlier entries, compacted <time>)' then the text" hj "$PK" 'len(L) == 5 and L[0]["role"] == "user" and set(L[0]) == {"role", "text"} and __import__("re").fullmatch(r"\(summary of 6 earlier entries, compacted '"$TS"'\)\nsummary of 6 entries: user:c1 / assistant:echo: c1 / .*", L[0]["text"], 16) and L[1]["text"] == "c4"'
c "16.2 compact rule 3: the call: system, the 6 entries + one user line asking for a summary in English + the instructions, tools [], no round" python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); h=r["history"]; assert r["tools"] == [] and "round" not in r and r["system"].startswith("You are alice") and len(h) == 7 and h[-1]["role"] == "user" and h[-1]["text"].startswith("Write a summary of the conversation above") and h[-1]["text"].endswith("\nkeep the numbers") and h[0]["text"] == "c1", r' "$W/llm16.req"
c "16.2 compact rule 7: the event compacted {\"agent\", \"replaced\": 6, \"kept\": 4} (through emit)" waitfor "je 'any(ev == \"compacted\" and e == {\"agent\": \"$PK\", \"replaced\": 6, \"kept\": 4} for ev, e in L)'"
c "16.2 compact rules 3, 12: before_llm and llm carry \"compact\": true" waitfor "je 'any(ev == \"before_llm\" and e.get(\"compact\") is True for ev, e in L) and any(ev == \"llm\" and e.get(\"compact\") is True and \"usage\" in e for ev, e in L)'"
xt "16.2 compact rule 11: last is not known after it; total counts the summary's call" 0 "^last${TAB}-${TAB}-\$" "$C" "$PK" agent tokens
c "16.2 ... (total $((CALLS + 1)) calls)" [ "$(printf '%s\n' "$OUT" | sed -n 2p | cut -f2)" = $((CALLS + 1)) ]
xt "16.2 ... the next model call makes last known again" 0 '' "$C" "$PK" agent ask 'usage 3 4'
xt "16.2 ... (last 3 4)" 0 "^last${TAB}3${TAB}4\$" "$C" "$PK" agent tokens
xt "16.2 compact rule 2: fewer than 2 entries to replace -> 0, 'nothing to compact', no event" 0 '^nothing to compact$' "$C" "$PK" agent compact -k 6
c "16.2 ... (still one compacted event)" je 'sum(1 for ev, e in L if ev == "compacted") == 1'
xt "16.2 ... and it went on (idle, not paused)" 0 '^idle$' "$C" "$PK" agent status
# status while it runs, one at a time, a pause from before stays
("$C" "$PK" agent compact -k 0 sumslow 2 > "$W/cmp1.out"; echo "rc=$?" >> "$W/cmp1.out") &
c "16.2 compact rule 1: while it runs, status line 1 paused, then a line compacting" waitfor '[ "$("$C" "$PK" agent status | head -2 | tr "\n" " ")" = "paused compacting " ]'
xt "16.2 ... one at a time: a second compact -> 1" E1 'one is running already' "$C" "$PK" agent compact
s0=$(date +%s%N); x "$C" "$PK" agent say 'said while compacting'; IDC=$OUT
c "16.2 ... a say while it runs is taken at once (it is ctl pause: new messages wait)" [ "$(ms $s0)" -lt 1500 ]
c "16.2 ... compact waits until done: 0, compacted" waitfor 'grep -qx "rc=0" "$W/cmp1.out" && grep -q "^compacted 7 entries into 1, kept 0$" "$W/cmp1.out"' 100
xt "16.2 compact rule 5: then it goes on: the message said meanwhile is answered" 0 'said while compacting$' "$C" "$PK" agent listen "$IDC"
"$C" "$PK" agent ctl pause >/dev/null
xt "16.2 compact rule 1: paused before (by someone else) -> not paused again, and stays paused after" 0 '^compacted 3 entries into 1, kept 0$' "$C" "$PK" agent compact -k 0
xt "16.2 ... (status paused)" 0 '^paused$' "$C" "$PK" agent status
"$C" "$PK" agent ctl resume >/dev/null
# not between a call and its results; not what is not answered yet
newagent; PK2=$P; IK2=$ID
"$C" "$PK2" agent ask x1 >/dev/null; "$C" "$PK2" agent ask 'use echo {"text": "a"}' >/dev/null
xt "16.2 compact rule 2: a cut between an assistant with calls and its tool result moves to before that assistant (-k 2 -> 3 entries, not 4)" 0 '^compacted 3 entries into 1, kept 3$' "$C" "$PK2" agent compact -k 2
c "16.2 ... (the assistant with the call is kept, then its tool result)" hj "$PK2" 'L[1].get("calls") and L[2]["role"] == "tool"'
xt "16.2 ... a round that stopped (llm failed): its sentence is not answered yet" T '' "$C" "$PK2" agent ask llmfail here
xt "16.2 compact rule 2: what is not answered yet stays, and all after it (-k 0: 4 entries before it)" 0 '^compacted 4 entries into 1, kept 1$' "$C" "$PK2" agent compact -k 0
c "16.2 ... (the stopped sentence is still there, last)" hj "$PK2" 'len(L) == 2 and L[1]["text"] == "llmfail here"'
x "$C" "$PK2" agent ctl cancel; "$C" "$PK2" agent history rm 1     # (the summary holds "use echo ...": fake-llm would call it)
for e in llm_failed compact_failed; do "$C" "$PK2" agent hook "$e" add --name "log16-$e" "$W/h/log16" >/dev/null; done
# failures: the history is not touched
for i in 1 2 3; do "$C" "$PK2" agent ask "f$i" >/dev/null; done
x "$C" "$PK2" agent history ls -a -j; H0=$OUT
xt "16.2 compact rule 6: the llm fails -> 1, the reason; the history as it was" E1 '^error: compact failed: llm failed: fake-llm: asked to fail the summary \(sumfail\)' "$C" "$PK2" agent compact -k 0 sumfail
c "16.2 ... (the same history)" [ "$("$C" "$PK2" agent history ls -a -j)" = "$H0" ]
c "16.2 ... the event compact_failed {\"agent\", \"reason\"}; llm_failed with \"compact\": true" waitfor "je 'any(ev == \"compact_failed\" and e.get(\"agent\") == \"$PK2\" and \"asked to fail\" in e.get(\"reason\", \"\") for ev, e in L) and any(ev == \"llm_failed\" and e.get(\"agent\") == \"$PK2\" and e.get(\"compact\") is True and e.get(\"exit\") == 1 for ev, e in L)'"
xt "16.2 ... the llm exits 3 -> 1 at once (not parked)" E1 'compact failed: the llm exited 3' "$C" "$PK2" agent compact -k 0 sumpark      # 規範沒寫，原型取的（洞 129）
c "16.2 ... no parked event, nothing waiting in status" bash -c '! grep -q "^parked " "$0" && [ "$("$1" "$2" agent status)" = idle ]' "$W/hooklog16" "$C" "$PK2"
xt "16.2 ... the reply has calls -> 1" E1 'compact failed: the reply for the summary has calls' "$C" "$PK2" agent compact -k 0 sumcalls
xt "16.2 ... an empty summary -> 1" E1 'compact failed: the summary is empty' "$C" "$PK2" agent compact -k 0 sumempty
"$C" "$PK2" agent hook before_llm add -b "$W/h/deny-compact" >/dev/null
xt "16.2 compact rule 7: no before_compact; a before_llm -b that looks at \"compact\": true blocks it -> 1" E1 'deny-compact: no summaries today' "$C" "$PK2" agent compact -k 0
xt "16.2 ... while the agent's own rounds go through" 0 '^echo: f4$' "$C" "$PK2" agent ask f4
"$C" "$PK2" agent hook before_llm rm deny-compact >/dev/null
x "$C" "$PK2" agent history ls -a -j; H0=$OUT
("$C" "$PK2" agent compact -k 0 sumslow 2 > "$W/cmp2.out"; echo "rc=$?" >> "$W/cmp2.out") &
waitfor '"$C" "$PK2" agent status | grep -qx compacting'
IN='changed meanwhile' x "$C" "$PK2" agent history set 1
c "16.2 compact rule 4: the history changed while it was asked (history set) -> 1, not replaced" waitfor 'grep -qx "rc=1" "$W/cmp2.out" && grep -q "compact failed: the history changed" "$W/cmp2.out"' 100
c "16.2 ... (only the set is in)" hj "$PK2" 'len(L) == 8 and L[0]["text"] == "changed meanwhile"'
("$C" "$PK2" agent compact -k 0 sumslow 2 > "$W/cmp3.out"; echo "rc=$?" >> "$W/cmp3.out") & CP=$!
waitfor '"$C" "$PK2" agent status | grep -qx compacting'; pkill -f "aoscall $PK2 agent compact"
c "16.2 compact rule 6: the caller went away half way -> it is done all the same" waitfor 'hj "$PK2" "len(L) == 1 and L[0][\"text\"].startswith(\"(summary of 8 earlier entries\")"' 100
wait "$CP" 2>/dev/null
for i in 1 2 3; do "$C" "$PK2" agent ask "g$i" >/dev/null; done
x "$C" "$PK2" agent history ls -a -j; H0=$OUT
("$C" "$PK2" agent compact -k 0 sumslow 3 > "$W/cmp4.out"; echo "rc=$?" >> "$W/cmp4.out") &
waitfor '"$C" "$PK2" agent status | grep -qx compacting'
xt "16.2 compact rule 6: ctl stop half way" 0 '' "$C" "$PK2" ctl stop      # 規範沒寫，原型取的（洞 130）
c "16.2 ... the caller gets 'agent stopped' (1)" waitfor 'grep -qx "rc=1" "$W/cmp4.out" && grep -q "^error: agent stopped$" "$W/cmp4.out"' 100
waitfor 'lsl "$K" "$IK2${TAB}stopped${TAB}$S"' 100; "$C" "$K" kernel start "$IK2" >/dev/null; waitfor '[ -S "$PK2/.sock" ]'
c "16.2 compact rule 9: started again, nothing of it goes on: the history as when it stopped" [ "$("$C" "$PK2" agent history ls -a -j)" = "$H0" ]
# compact rule 8: the shipped hook (not hung by default)
newagent; PKA=$P
xt "16.2 compact rule 8: builtin/compact_auto is not hung by default" 0 '' "$C" "$PKA" agent hook ls
c "16.2 ... (no llm line)" bash -c '! printf "%s\n" "$0" | grep -q "^llm"' "$OUT"
echo 50 > "$PKA/agent/compact_at"
"$C" "$PKA" agent hook llm add "$ME/builtin/compact_auto" >/dev/null; "$C" "$PKA" agent hook compacted add --name log16 "$W/h/log16" >/dev/null
for i in 1 2 3 4; do "$C" "$PKA" agent ask "usage 10 1 a$i" >/dev/null; done
c "16.2 ... hung on llm with the line 50 ($PKA/agent/compact_at): below it, nothing" bash -c '! grep -q "\"agent\": \"$1\"" "$0"' "$W/hooklog16" "$PKA"      # 規範沒寫，原型取的（洞 131）
"$C" "$PKA" agent ask 'usage 100 1 over' >/dev/null
c "16.2 ... a call with in 100 > 50: the hook calls compact (-k 6: 6 kept; 4 replaced, or 3 when it came before the round ended)" waitfor "je 'any(ev == \"compacted\" and e[\"agent\"] == \"$PKA\" and e[\"kept\"] == 6 and e[\"replaced\"] in (3, 4) for ev, e in L)'" 100
c "16.2 ... once (the summary's own llm event, \"compact\": true, is left alone)" bash -c 'sleep 1; [ "$(grep -c "\"agent\": \"$1\"" "$0")" = 1 ]' "$W/hooklog16" "$PKA"

# --- timer 0.2.0 (agent rules 51-55) ---
newagent; PT=$P; IT=$ID
"$C" "$PT" agent hook timer_failed add --name log16 "$W/h/log16" >/dev/null
xt "16.3 timer rule 3: ls with no timer -> 0, nothing" 0 '' "$C" "$PT" agent timer ls
c "16.3 ... (empty)" [ -z "$OUT" ]
IN='stdin kept' xt "16.3 timer rule 2: add --every 1 -- <target> argv -> 0, the last line the name (t1)" 0 '^t1$' "$C" "$PT" agent timer add --every 1 -- "$W/tick" 0
xt "16.3 timer rule 3: ls: name TAB next (local, with zone) TAB schedule TAB missed TAB last exit (- not called yet) TAB target" 0 "^t1${TAB}${TSL}${TAB}every 1${TAB}once${TAB}-${TAB}$W/tick 0\$" "$C" "$PT" agent timer ls
c "16.3 timer rule 4: it calls the target: AOS_TIMER=t1, AOS_AGENT_SELF=the agent, cwd = the agent's, the stdin given at add, the argv" waitfor "grep -qx 't1 self=$PT cwd=$PT in=stdin kept argv=0' '$W/ticks.t1'" 60
c "16.3 ... every 1 s" waitfor '[ "$(wc -l < "$W/ticks.t1")" -ge 3 ]' 80
xt "16.3 ... the last exit is 0 now" 0 "^t1${TAB}${TSL}${TAB}every 1${TAB}once${TAB}0${TAB}" "$C" "$PT" agent timer ls
mkdir -p "$W/tcwd"; "$C" "$PT" cwd set "$W/tcwd"
c "16.3 timer rule 4: cwd = the agent's cwd now (after cwd set)" waitfor "grep -q 'cwd=$W/tcwd ' '$W/ticks.t1'" 60
xt "16.3 timer rule 1: the timer proc is not in a kernel: X kernel ls is empty" 0 '' "$C" "$PT" kernel ls
c "16.3 ... (empty), and K kernel ls has no timer either" bash -c '[ -z "$0" ] && ! "$1" "$2" kernel ls | grep -qi timer' "$OUT" "$C" "$K"
c "16.3 ... it is a process of its own (./timerproc $PT)" [ -n "$(pgrep -f "timerproc $PT\$")" ]
xt "16.3 timer rule 3: rm t1 -> 0" 0 '' "$C" "$PT" agent timer rm t1
N1=$(wc -l < "$W/ticks.t1"); sleep 1.5
c "16.3 ... no more calls; ls empty" bash -c '[ "$(wc -l < "$0")" -le $(($1 + 1)) ] && [ -z "$("$2" "$3" agent timer ls)" ]' "$W/ticks.t1" "$N1" "$C" "$PT"
xt "16.3 ... rm a name that is not there -> 1" E1 'no timer named "t1"' "$C" "$PT" agent timer rm t1
xt "16.3 timer rule 2: names go on, never used again (t2, not t1)" 0 '^t2$' "$C" "$PT" agent timer add --every 1h -- "$W/tick"
xt "16.3 ... --name N" 0 '^my-timer$' "$C" "$PT" agent timer add --name my-timer --every 10m -- "$W/tick"
xt "16.3 ... the name taken -> 1" E1 'is taken' "$C" "$PT" agent timer add --name my-timer --every 10m -- "$W/tick"
xt "16.3 ... a name that is not an event id (hook rule 3) -> 2" E2 'bad name' "$C" "$PT" agent timer add --name 'a.b' --every 10m -- "$W/tick"
xt "16.3 ... D: 10m (ls shows the schedule)" 0 "^my-timer${TAB}${TSL}${TAB}every 10m${TAB}once${TAB}-${TAB}$W/tick\$" "$C" "$PT" agent timer ls
xt "16.3 ... D 0 -> 2" E2 'bad D "0"' "$C" "$PT" agent timer add --every 0 -- "$W/tick"
xt "16.3 ... D 1.5 -> 2 (whole seconds)" E2 'bad D' "$C" "$PT" agent timer add --every 1.5 -- "$W/tick"
xt "16.3 ... D 10x -> 2" E2 'bad D' "$C" "$PT" agent timer add --after 10x -- "$W/tick"
xt "16.3 ... both --every and --after -> 2" E2 'give one of' "$C" "$PT" agent timer add --every 1 --after 1 -- "$W/tick"
xt "16.3 ... none of them -> 2" E2 'give one of' "$C" "$PT" agent timer add -- "$W/tick"
xt "16.3 ... no '--' before the target -> 2 (our reading: '--' is a must)" E2 '"--" before the target is a must' "$C" "$PT" agent timer add --every 1 "$W/tick"      # 規範沒寫，原型取的（洞 115）
xt "16.3 ... a relative target -> 2 (absolute paths only, kernel rule 9)" E2 'relative path' "$C" "$PT" agent timer add --every 1 -- tick
xt "16.3 ... a one-time --at that is past -> 1" E1 'is past already' "$C" "$PT" agent timer add --at 2020-01-01T00:00 -- "$W/tick"
xt "16.3 ... --at past with --every 1d: on that grid, the next one to come" 0 '^t3$' "$C" "$PT" agent timer add --at 2020-01-01T09:00 --every 1d -- "$W/tick"
WANT=$(python3 -c 'import datetime,time; t=datetime.datetime(2020,1,1,9,0).timestamp(); n=time.time(); k=int((n-t)//86400)+1; print(datetime.datetime.fromtimestamp(t+k*86400).astimezone().isoformat(timespec="seconds"))')
xt "16.3 ... (next $WANT)" 0 "^t3${TAB}$(ere "$WANT")${TAB}at " "$C" "$PT" agent timer ls
xt "16.3 ... --at with a zone (ISO 8601): next in local time" 0 '^t4$' "$C" "$PT" agent timer add --at 2099-01-01T00:00:00+00:00 -- "$W/tick"
WANT=$(python3 -c 'import datetime; print(datetime.datetime.fromisoformat("2099-01-01T00:00:00+00:00").astimezone().isoformat(timespec="seconds"))')
xt "16.3 ... ($WANT)" 0 "^t4${TAB}$(ere "$WANT")${TAB}at $(ere "$WANT")${TAB}once${TAB}-${TAB}" "$C" "$PT" agent timer ls
xt "16.3 ... --at 09:00 (the next 09:00)" 0 '^t5$' "$C" "$PT" agent timer add --at 09:00 -- "$W/tick"
WANT=$(python3 -c 'import datetime; n=datetime.datetime.now().astimezone(); t=n.replace(hour=9, minute=0, second=0, microsecond=0); t = t if t > n else (n + datetime.timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0); print(t.isoformat(timespec="seconds"))')
xt "16.3 ... ($WANT)" 0 "^t5${TAB}$(ere "$WANT")${TAB}" "$C" "$PT" agent timer ls
xt "16.3 timer rule 3: ls -j: one JSON a line" 0 '' "$C" "$PT" agent timer ls -j      # 規範沒寫，原型取的（洞 120）
c "16.3 ... (5 lines, names t2 my-timer t3 t4 t5)" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert [x["name"] for x in L] == ["t2", "my-timer", "t3", "t4", "t5"] and L[1]["schedule"] == "every 10m" and L[1]["last"] is None' "$OUT"
for n in t2 my-timer t3 t4 t5; do "$C" "$PT" agent timer rm "$n"; done
xt "16.3 timer rule 2: --after 1 is called once, then off the list" 0 '^t6$' "$C" "$PT" agent timer add --after 1 -- "$W/tick" 0      # 規範沒寫，原型取的（洞 117）
c "16.3 ... called once" waitfor '[ "$(wc -l < "$W/ticks.t6" 2>/dev/null)" = 1 ]' 60
c "16.3 ... and gone from ls (still once after 1.5 s)" bash -c 'sleep 1.5; [ -z "$("$0" "$1" agent timer ls)" ] && [ "$(wc -l < "$2")" = 1 ]' "$C" "$PT" "$W/ticks.t6"
xt "16.3 timer rule 2: the target is not checked at add" 0 '^t7$' "$C" "$PT" agent timer add --after 1 -- "$W/nosuch-target"
c "16.3 timer rule 6: a target that cannot be called fails: timer_failed {\"agent\", \"name\", \"target\", \"exit\", \"output\"}" waitfor "je 'any(ev == \"timer_failed\" and e.get(\"agent\") == \"$PT\" and e.get(\"name\") == \"t7\" and e.get(\"target\") == \"$W/nosuch-target\" and e.get(\"exit\") == 127 for ev, e in L)'" 60
IN='secret-stdin' xt "16.3 timer rule 6: exit non-0 -> failed, not tried again" 0 '^t8$' "$C" "$PT" agent timer add --after 1 -- "$W/tick" 3
c "16.3 ... timer_failed exit 3, output = its last lines" waitfor "je 'any(ev == \"timer_failed\" and e.get(\"name\") == \"t8\" and e.get(\"exit\") == 3 and e.get(\"output\") == \"tick says boom\" for ev, e in L)'" 60
xt "16.3 timer rule 2: -t 1 and a target that takes 3 s: timed out = failed" 0 '^t9$' "$C" "$PT" agent timer add --after 1 -t 1 -- "$W/tick" 0 3
c "16.3 ... timer_failed exit 124" waitfor "je 'any(ev == \"timer_failed\" and e.get(\"name\") == \"t9\" and e.get(\"exit\") == 124 for ev, e in L)'" 80
c "16.3 timer rule 7: the log: '<time> timer: t8 failed (exit 3): ...' (and t7, t9); the stdin given at add is not in it" bash -c 'grep -qE "^$1 timer: t8 failed \(exit 3\): $2/tick 3\$" "$0/log" && grep -qE "^$1 timer: t7 failed \(exit 127\)" "$0/log" && grep -qE "^$1 timer: t9 failed \(timed out after 1 s\)" "$0/log" && ! grep -q "secret-stdin\|stdin kept\|tick says boom" "$0/log"' "$PT" "$TS" "$W"
c "16.3 ... a call that went well is not logged (t1, t6: no line)" bash -c '! grep -qE "timer: (t1|t6) " "$0/log"' "$PT"
c "16.3 ... its own start: '<time> timer: started (0 timer(s))'" grep -qE "^$TS timer: started \(0 timer\(s\)\)\$" "$PT/log"
xt "16.3 timer rule 4: a call that has not ended when the next time comes: that time is skipped" 0 '^t10$' "$C" "$PT" agent timer add --every 1 -- "$W/tick" 0 2.5      # 規範沒寫，原型取的（洞 116）
c "16.3 ... ('t10 skipped' in the log)" waitfor 'grep -qE "^$TS timer: t10 skipped: its last call has not ended\$" "$PT/log"' 100
"$C" "$PT" agent timer rm t10
xt "16.3 timer rule 4 / agent rule 36: the target X agent say (no --from) gets --from X (the agent the timer is in)" 0 '^t11$' "$C" "$PT" agent timer add --after 1 -- "$PT" agent say said by the timer
c "16.3 ... (in the history with from)" waitfor "hj '$PT' 'any(e.get(\"text\") == \"said by the timer\" and e.get(\"from\") == \"$PT\" for e in L)'" 60
"$C" "$PT" agent ctl pause >/dev/null
xt "16.3 timer rule 8: paused: the timer calls all the same (say -> waits for the next round)" 0 '^t12$' "$C" "$PT" agent timer add --after 1 -- "$PT" agent say while paused
c "16.3 ... (t12 called: off the list; the agent still paused)" waitfor '[ -z "$("$C" "$PT" agent timer ls)" ] && [ "$(ast "$PT")" = paused ]' 60
"$C" "$PT" agent ctl resume >/dev/null
c "16.3 ... answered after resume" waitfor "hj '$PT' 'any(e.get(\"text\") == \"echo: while paused\" for e in L)'" 60
# missed (timer rule 5), kept (agent rule 52)
"$C" "$PT" agent timer add --name mo --every 2 --missed once -- "$W/tick" >/dev/null
"$C" "$PT" agent timer add --name ms --every 5 --missed skip -- "$W/tick" >/dev/null
"$C" "$PT" agent timer add --name os --after 2 -- "$W/tick" >/dev/null
"$C" "$PT" agent timer add --name keepme --every 1d -- "$W/tick" 5 >/dev/null
x "$C" "$PT" agent timer ls; LS0=$(printf '%s\n' "$OUT" | grep '^keepme' | cut -f1,3-)
"$C" "$K" kernel kill "$IT"; rm -f "$W/ticks.mo" "$W/ticks.ms" "$W/ticks.os"
c "16.3 agent rules 9, 53: the agent stopped: its timer proc too" waitfor '[ -z "$(pgrep -f "timerproc $PT\$")" ]'
sleep 5.5
c "16.3 ... nothing called while it is stopped" bash -c '[ ! -e "$0/ticks.mo" -a ! -e "$0/ticks.ms" -a ! -e "$0/ticks.os" ]' "$W"
"$C" "$K" kernel start "$IT"; waitfor '[ -S "$PT/.sock" ]'
c "16.3 timer rule 5: missed while stopped, --missed once: called once when it is back" waitfor '[ "$(wc -l < "$W/ticks.mo" 2>/dev/null)" = 1 ]' 60      # 規範沒寫，原型取的（洞 116）
c "16.3 ... the one called once (--after) is called however late, and gone" waitfor '[ "$(wc -l < "$W/ticks.os" 2>/dev/null)" = 1 ] && ! "$C" "$PT" agent timer ls | grep -q "^os"' 60
c "16.3 ... --missed skip: not called now" [ ! -e "$W/ticks.ms" ]
c "16.3 timer rule 7: the log says so (missed, called once / not called / called now)" bash -c 'grep -qE "^$1 timer: mo missed [0-9]+ time\(s\); calling it once now \(--missed once\)\$" "$0/log" && grep -qE "^$1 timer: ms missed [0-9]+ time\(s\); not calling it \(--missed skip\)\$" "$0/log" && grep -qE "^$1 timer: os missed its time" "$0/log"' "$PT" "$TS"
c "16.3 ... then back on the grid: ms is called at its next time" waitfor '[ -e "$W/ticks.ms" ]' 120
xt "16.3 agent rule 52: the list is kept (name, schedule, missed, last exit, target)" 0 '' "$C" "$PT" agent timer ls
c "16.3 ... (keepme the same)" [ "$(printf '%s\n' "$OUT" | grep '^keepme' | cut -f1,3-)" = "$LS0" ]
xt "16.3 ... the names go on after a restart (t13)" 0 '^t13$' "$C" "$PT" agent timer add --every 1d -- "$W/tick"
for n in mo ms keepme t13; do "$C" "$PT" agent timer rm "$n"; done
# agent rule 53: a running call is ended when the agent stops; the order at start
"$C" "$PT" agent timer add --name long --after 1 -t 60 -- "$W/tick" 0 30 >/dev/null
waitfor '[ -n "$(pgrep -f "$W/tick 0 30")" ]' 60
"$C" "$K" kernel kill "$IT"
c "16.3 agent rule 53: stopped while the timer calls a target: the call is ended" waitfor '[ -z "$(pgrep -f "$W/tick 0 30")" ]' 60
"$C" "$K" kernel start "$IT"; waitfor '[ -S "$PT/.sock" ]'
SSTT=$W/src-tstart; mkdir -p "$SSTT/agent/hooks/started/notify"; ln -s "$ME/agent-src" "$SSTT/.exec"; echo "$ME/fake-llm" > "$SSTT/agent/llm"
cat > "$SSTT/agent/hooks/started/notify/add-timer" <<EOF
#!/bin/sh
# add-timer: started hook: adds a timer right away (agent rule 53: the timer is opened after started; the call waits for it)
a=\$(python3 -c 'import json,sys; print(json.load(sys.stdin)["agent"])')
"$ME/aoscall" "\$a" agent timer add --name from-started --every 1d -- /bin/true < /dev/null > "$W/tstart.out"; echo "rc=\$?" >> "$W/tstart.out"
EOF
chmod +x "$SSTT/agent/hooks/started/notify/add-timer"
newagent "$SSTT"; PTS=$P
c "16.3 agent rule 53: a timer call from the started hook (before the timer proc is up) waits for it: 0" waitfor 'grep -qx "rc=0" "$W/tstart.out" && grep -qx from-started "$W/tstart.out"' 100      # 規範沒寫，原型取的（洞 119）
xt "16.3 ... (it is in the list)" 0 "^from-started${TAB}" "$C" "$PTS" agent timer ls
# agent rules 54, 55
TP=$(pgrep -f "timerproc $PT\$"); kill -9 $TP
c "16.3 agent rule 54: the timer proc dies: the agent starts it again" waitfor '[ -n "$(pgrep -f "timerproc $PT\$")" ] && [ "$(pgrep -f "timerproc $PT\$")" != "$TP" ]' 100
xt "16.3 ... (timer ls works)" 0 '' "$C" "$PT" agent timer ls
"$C" "$K" kernel kill "$IT"; mv "$PT/agent/timer" "$PT/agent/timer.away"; echo 'not a folder' > "$PT/agent/timer"
"$C" "$K" kernel start "$IT"; waitfor '[ -S "$PT/.sock" ]'
c "16.3 agent rule 54: it does not come up 3 times in a row: not started again, a warning in status" waitfor '"$C" "$PT" agent status | grep -q "^warning: timer: the timer proc did not come up 3 times in a row"' 100      # 規範沒寫，原型取的（洞 118）
xt "16.3 ... X agent timer ... -> 1, said in English" E1 'did not come up 3 times in a row' "$C" "$PT" agent timer ls
c "16.3 ... the log says so" grep -qE "^$TS agent: the timer proc did not come up 3 times in a row; not starting it again\$" "$PT/log"
"$C" "$K" kernel kill "$IT"; rm "$PT/agent/timer"; mv "$PT/agent/timer.away" "$PT/agent/timer"; "$C" "$K" kernel start "$IT"; waitfor '[ -S "$PT/.sock" ]'
xt "16.3 ... started again (kernel start): it is back" 0 '' "$C" "$PT" agent timer ls
waitfor '[ -n "$(pgrep -f "timerproc $PT\$")" ]'; TP=$(pgrep -f "timerproc $PT\$"); APID=$(procof "$PT")
kill -9 $APID
c "16.3 agent rule 55: the agent is gone (kill -9): its timer proc ends by itself" waitfor '! kill -0 '"$TP"' 2>/dev/null' 100
waitfor 'lsl "$K" "$IT${TAB}stopped${TAB}$S"'; "$C" "$K" kernel start "$IT" >/dev/null; waitfor '[ -S "$PT/.sock" ]'

# --- mail 0.2.1 (agent rules 56-60) ---
newagent; MA=$P; IMA=$ID; newagent; MB=$P; IMB=$ID; newagent; MC=$P
for r in "$MA" "$MB" "$MC"; do "$C" "$r" agent hook new_mail add --name log16 "$W/h/log16" >/dev/null; done
"$C" "$MB" agent hook started add --name log16 "$W/h/log16" >/dev/null
c "16.4 agent rule 57: X/agent/mail/.exec is there (a link to ./mail-exec)" [ -L "$MB/agent/mail/.exec" -a "$(readlink "$MB/agent/mail/.exec")" = "$ME/mail-exec" ]
xt "16.4 agent rule 59: the source's default notify hook on new_mail is mail_notify" 0 "^mail_notify${TAB}notify${TAB}$S/agent/hooks/new_mail/notify/mail_notify\$" "$C" "$MB" agent hook new_mail ls
xt "16.4 mail rule 8: ls with no letter -> 0, nothing" 0 '' "$C" "$MB" agent mail ls
LET='{"id": 7, "from": "/some/sender", "to": "/elsewhere", "at": "2026-12-08T01:02:03Z", "status": "REQUEST", "title": "a put by hand", "text": "body", "extra": [1, 2]}'
IN=$LET xt "16.4 mail rule 4: put a letter (JSON on stdin) -> 0, nothing on stdout (\"to\", \"from\" not checked: rule 1, 4)" 0 '' "$C" "$MB" agent mail put
c "16.4 ... (nothing printed)" [ -z "$OUT" ]
xt "16.4 mail rule 8: ls: n TAB in TAB new TAB status TAB from TAB at TAB title" 0 "^1${TAB}in${TAB}new${TAB}REQUEST${TAB}/some/sender${TAB}2026-12-08T01:02:03Z${TAB}a put by hand\$" "$C" "$MB" agent mail ls
c "16.4 mail rule 9: the event new_mail {\"agent\", \"letters\": [{\"n\", \"from\", \"status\", \"title\"}]}" waitfor "je 'any(ev == \"new_mail\" and e == {\"agent\": \"$MB\", \"letters\": [{\"n\": 1, \"from\": \"/some/sender\", \"status\": \"REQUEST\", \"title\": \"a put by hand\"}]} for ev, e in L)'"      # 規範沒寫，原型取的（洞 127）
c "16.4 mail rule 9 / agent rule 59: mail_notify says it to the agent itself, --from itself" waitfor "hj '$MB' 'any(e.get(\"from\") == \"$MB\" and e.get(\"text\") == \"[mail] 1 new: #1 REQUEST from /some/sender: a put by hand. Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.\" for e in L)'" 100
IN='not json' xt "16.4 mail rule 4: put that is not JSON -> 1, said why; not taken" E1 'not taken: not JSON' "$C" "$MB" agent mail put
IN='[1]' xt "16.4 ... not a JSON object -> 1" E1 'not a JSON object' "$C" "$MB" agent mail put
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "DONE"}' xt "16.4 ... no title -> 1" E1 'no "title"' "$C" "$MB" agent mail put      # 規範沒寫，原型取的（洞 122）
IN='{"id": 1, "from": "/a", "to": "/b", "at": "x", "status": "MAYBE", "title": "t"}' xt "16.4 ... a status not of the six -> 1" E1 'not one of the six' "$C" "$MB" agent mail put
xt "16.4 ... (still one letter)" 0 '' "$C" "$MB" agent mail ls
c "16.4 ... (one line)" [ "$(lines)" = 1 ]
IN=$LET xt "16.4 agent rule 56: put also as X/agent/mail put (the .exec hands it to the running agent)" 0 '' "$C" "$MB/agent/mail" put      # 規範沒寫，原型取的（洞 121）
xt "16.4 ... (letter 2)" 0 "^2${TAB}in${TAB}new${TAB}" "$C" "$MB" agent mail ls
IN=$'Please look\nfirst line\nsecond line' xt "16.4 mail rule 7: send --to (stdin: the title line, then the text) --keep -> 0, the last line its number" 0 '^1$' "$C" "$MA" agent mail send --to "$MB" --status REQUEST --keep
xt "16.4 mail rules 1, 2: the receiver has it: from = the sender's root, id = its number there, at UTC" 0 "^3${TAB}in${TAB}new${TAB}REQUEST${TAB}$MA${TAB}$TS${TAB}Please look\$" "$C" "$MB" agent mail ls -n 1
x "$C" "$MB" agent mail show --keep -j 3
c "16.4 mail rule 8: show -j: the letter as it is (id 1, to, text)" python3 -c 'import json,sys; l=json.loads(sys.argv[1]); assert l["id"] == 1 and l["from"] == sys.argv[2] and l["to"] == sys.argv[3] and l["text"] == "first line\nsecond line" and set(l) == {"id", "from", "to", "at", "status", "title", "text"}, l' "$OUT" "$MA" "$MB"
xt "16.4 ... show --keep makes a received one seen" 0 "^3${TAB}in${TAB}seen${TAB}" "$C" "$MB" agent mail ls
xt "16.4 mail rule 8: the sender kept it (out, -)" 0 "^1${TAB}out${TAB}-${TAB}REQUEST${TAB}$MB${TAB}$TS${TAB}Please look\$" "$C" "$MA" agent mail ls
IN='the body only' xt "16.4 mail rule 7: the title in argv, then stdin is all text; no --keep" 0 '^2$' "$C" "$MA" agent mail send --to "$MB" --status PROGRESS half way there
xt "16.4 ... not kept here (the number is taken all the same: 3 is next)" 0 '' "$C" "$MA" agent mail ls -a
c "16.4 ... (only letter 1 here)" [ "$(lines)" = 1 ]
IN='{"title": "with keys", "text": "t", "outputs": ["/x/report.md"], "decide": "a or b", "anything": {"k": 1}}' xt "16.4 mail rule 7: -j: a JSON object with title, text and other keys" 0 '^3$' "$C" "$MA" agent mail send -j --to "$MB" --status NEEDS-USER --keep
x "$C" "$MB" agent mail show --keep -j 5
c "16.4 mail rule 2: the other keys are kept as they are" python3 -c 'import json,sys; l=json.loads(sys.argv[1]); assert l["outputs"] == ["/x/report.md"] and l["decide"] == "a or b" and l["anything"] == {"k": 1} and l["status"] == "NEEDS-USER", l' "$OUT"
IN='{"title": "t", "id": 9}' xt "16.4 mail rule 7: -j with id -> 1 (filled in by the mailbox)" E1 'cannot be given in the JSON' "$C" "$MA" agent mail send -j --to "$MB" --status DONE
IN='{"title": "t", "from": "/me"}' xt "16.4 mail rule 1: -j with from -> 1 (the sender is always the owner)" E1 '"from" cannot be given' "$C" "$MA" agent mail send -j --to "$MB" --status DONE
xt "16.4 mail rule 1: send takes no --from -> 2" E2 'unrecognized arguments: --from' "$C" "$MA" agent mail send --to "$MB" --status DONE --from /me t
xt "16.4 mail rule 3: a status not of the six -> 2" E2 'must be one of' "$C" "$MA" agent mail send --to "$MB" --status MAYBE t
xt "16.4 mail rule 7: neither --to nor --re -> 2" E2 'give --to' "$C" "$MA" agent mail send --status DONE t
xt "16.4 ... --to relative -> 2" E2 'relative path' "$C" "$MA" agent mail send --to x/y --status DONE t
xt "16.4 ... no title -> 1" E1 'no title' "$C" "$MA" agent mail send --to "$MB" --status DONE
xt "16.4 mail rule 7: --re <n>: back to its from, re = that letter's id" 0 '^6$' "$C" "$MB" agent mail send --re 3 --status DONE --keep done it
xt "16.4 ... the sender got it (its letter 4 here, re 1)" 0 "^4${TAB}in${TAB}new${TAB}DONE${TAB}$MB${TAB}" "$C" "$MA" agent mail ls -n 1
xt "16.4 mail rule 8: show (a key: value a line, the text last; re: the letter still here, its number and title)" 0 '' "$C" "$MA" agent mail show 4      # 規範沒寫，原型取的（洞 120）
c "16.4 ... (n, dir, the keys; re 1 -> 're letter: #1 Please look')" bash -c 'printf "%s\n" "$0" | head -2 | tr "\n" " " | grep -qx "n: 4 dir: in " && printf "%s\n" "$0" | grep -qx "re: 1" && printf "%s\n" "$0" | grep -qx "re letter: #1 Please look" && printf "%s\n" "$0" | grep -qx "status: DONE" && printf "%s\n" "$0" | grep -qx "title: done it"' "$OUT"
xt "16.4 mail rule 8: show without --keep: then it is gone" E1 'no letter 4' "$C" "$MA" agent mail show 4
c "16.4 mail rule 9: new_mail carries re" waitfor "je 'any(ev == \"new_mail\" and e[\"agent\"] == \"$MA\" and e[\"letters\"][0].get(\"re\") == 1 for ev, e in L)'"
IN='{"title": "answer elsewhere", "reply_to": "'"$MC"'"}' x "$C" "$MA" agent mail send -j --to "$MB" --status REQUEST
NRT=$("$C" "$MB" agent mail ls -n 1 | cut -f1)
xt "16.4 mail rule 7: --re to a letter with reply_to goes there" 0 '' "$C" "$MB" agent mail send --re "$NRT" --status DONE ok
xt "16.4 ... (MC has it)" 0 "^1${TAB}in${TAB}new${TAB}DONE${TAB}$MB${TAB}" "$C" "$MC" agent mail ls
xt "16.4 mail rule 7: --re a number that is not here -> 1" E1 'no received letter 99' "$C" "$MB" agent mail send --re 99 --status DONE x
xt "16.4 ... --re a letter it sent (out) -> 1" E1 'it is one you sent' "$C" "$MB" agent mail send --re 6 --status DONE x      # 規範沒寫，原型取的（洞 123）
xt "16.4 mail rule 7: to a root nothing answers at -> non-0, said why; not kept" E 'did not take the letter' "$C" "$MA" agent mail send --to "$W/nobody-here" --status DONE --keep lost
c "16.4 mail rule 11: one line in the log, the number and the receiver only (no title)" bash -c 'grep -qE "^$2 mail: letter [0-9]+ to $1 was not taken \(exit 127\)\$" "$0/log" && ! grep -q "lost" "$0/log"' "$MA" "$W/nobody-here" "$TS"
xt "16.4 mail rule 6: in and out share one row of numbers, on and never again" 0 '' "$C" "$MA" agent mail ls -a
c "16.4 ... (they only go up)" python3 -c 'import sys; ns=[int(l.split("\t")[0]) for l in sys.argv[1].splitlines()]; assert ns == sorted(ns) and len(set(ns)) == len(ns), ns' "$OUT"
xt "16.4 mail rule 8: ls --new (only received, not seen)" 0 '' "$C" "$MB" agent mail ls --new
c "16.4 ... (no seen, no out)" bash -c '! printf "%s\n" "$0" | grep -qE "${TAB}(seen|out)${TAB}"' "$OUT"
xt "16.4 ... ls --out" 0 "^[0-9]+${TAB}out${TAB}-${TAB}" "$C" "$MB" agent mail ls --out
c "16.4 ... (all out)" bash -c '! printf "%s\n" "$0" | grep -q "${TAB}in${TAB}"' "$OUT"
xt "16.4 ... ls -n 1: the last one" 0 '' "$C" "$MB" agent mail ls -n 1
c "16.4 ... (one line)" [ "$(lines)" = 1 ]
xt "16.4 ... ls -j: the letter + n, dir, seen" 0 '' "$C" "$MB" agent mail ls -j -n 1      # 規範沒寫，原型取的（洞 120）
c "16.4 ... (n, dir, seen)" python3 -c 'import json,sys; l=json.loads(sys.argv[1]); assert l["dir"] in ("in", "out") and isinstance(l["n"], int) and "seen" in l and "title" in l' "$OUT"
xt "16.4 mail rule 8: rm <n> -> gone" 0 '' "$C" "$MB" agent mail rm 1
xt "16.4 ... rm a number that is not there -> 1" E1 'no letter 1' "$C" "$MB" agent mail rm 1      # 規範沒寫，原型取的（洞 126）
xt "16.4 ... show a number that is not there -> 1" E1 'no letter 1' "$C" "$MB" agent mail show 1
# stopped: put falls to the .exec (mail rule 4, agent rules 57, 58)
x "$C" "$MB" agent mail ls -a; MBLS=$OUT
"$C" "$K" kernel kill "$IMB"
xt "16.4 mail rule 4: send to a stopped agent: 0, put's English line, then the number" 0 "^$MB is not running; the letter will be read when it starts\\.\$" "$C" "$MA" agent mail send --to "$MB" --status PROGRESS while you sleep
c "16.4 ... (the last line the number)" bash -c '[ "$(printf "%s\n" "$0" | tail -1 | grep -cE "^[0-9]+$")" = 1 ]' "$OUT"
c "16.4 ... the .exec put it in the spool (one file)" [ "$(ls "$MB/agent/mail/spool" | wc -l)" = 1 ]
xt "16.4 mail rule 4: other mail commands need it running: ls -> 1, said in English" E1 'is not running, so "mail ls" cannot be done now' "$C" "$MB" agent mail ls
IN='[2]' xt "16.4 ... a bad letter is refused by the .exec too -> 1" E1 'not a JSON object' "$C" "$MB/agent/mail" put
for i in 1 2 3 4 5; do IN="{\"id\": $i, \"from\": \"/s$i\", \"to\": \"$MB\", \"at\": \"2026-12-08T00:00:0${i}Z\", \"status\": \"REQUEST\", \"title\": \"batch $i\"}" x "$C" "$MB" agent mail put; done
echo 'not a letter' > "$MB/agent/mail/spool/00000000000000000001-junk.json"
: > "$W/hooklog16"; "$C" "$K" kernel start "$IMB"; waitfor '[ -S "$MB/.sock" ]'
c "16.4 agent rule 58: started again: the 6 letters put while it was stopped are in, numbered" waitfor '[ "$("$C" "$MB" agent mail ls -a --new | wc -l)" -ge 6 ]'
c "16.4 mail rule 5: the one it could not read is deleted; one line in the log, the reason only" bash -c 'grep -qE "^$1 mail: deleted a letter it could not read \(not JSON\)\$" "$0/log" && [ -z "$(ls "$0/agent/mail/spool")" ]' "$MB" "$TS"
c "16.4 mail rule 9 / agent rule 58: one new_mail with the 6, after started" waitfor "je 'len([1 for ev, e in L if e.get(\"agent\") == \"$MB\"]) >= 2 and [ev for ev, e in L if e.get(\"agent\") == \"$MB\"][:2] == [\"started\", \"new_mail\"] and [len(e[\"letters\"]) for ev, e in L if ev == \"new_mail\" and e.get(\"agent\") == \"$MB\"] == [6]'"      # 規範沒寫，原型取的（洞 128）
c "16.4 mail rule 9: mail_notify lists at most 5" waitfor "hj '$MB' 'any(e.get(\"text\", \"\").startswith(\"[mail] 6 new: \") and e[\"text\"].count(\"#\") == 5 and \"(and 1 more: mail ls --new)\" in e[\"text\"] for e in L)'" 100
xt "16.4 agent rule 58: the mailbox is kept across the restart (the letters from before, the same numbers)" 0 '' "$C" "$MB" agent mail ls -a
c "16.4 ... (the old lines are still there)" bash -c 'printf "%s\n" "$1" | while IFS= read -r l; do printf "%s\n" "$0" | grep -qxF -- "$l" || exit 1; done' "$OUT" "$MBLS"
xt "16.4 mail rule 9: mail_notify can be taken away (hook new_mail rm mail_notify)" 0 '' "$C" "$MB" agent hook new_mail rm mail_notify
# agent rule 60: the .sock files go first thing when it stops
"$C" "$MB" agent hook status add --name slow "$W/h/slow-notify" >/dev/null
MBP=$(procof "$MB"); "$C" "$MB" ctl stop >/dev/null
c "16.4 agent rule 60: ctl stop: X/.sock and X/agent/.sock are gone while it still ends its work" bash -c '[ ! -e "$0/.sock" -a ! -e "$0/agent/.sock" ] && kill -0 "$1" 2>/dev/null' "$MB" "$MBP"
IN='{"id": 1, "from": "/late", "to": "/x", "at": "2026-12-08T00:00:00Z", "status": "DONE", "title": "late one"}' xt "16.4 ... a put meanwhile goes to the .exec (the spool)" 0 'is not running; the letter will be read when it starts' "$C" "$MB" agent mail put
waitfor 'gone "$MBP"' 100; "$C" "$K" kernel start "$IMB" >/dev/null; waitfor '[ -S "$MB/.sock" ]'
xt "16.4 ... and is read when it starts" 0 "${TAB}late one\$" "$C" "$MB" agent mail ls -n 1
xt "16.4 layout-check: mail and timer are under X/agent/ (ok)" 0 '^ok$' "$ME/layout-check" "$MB" "$PT"

echo; echo "# 13. the end: stop everything, nothing left"
xt "13.1 kernel ls before the end" 0 '' "$C" "$K" kernel ls
KIDS=$(printf '%s\n' "$OUT" | wc -l)
kill "$KP"; waitfor '! kill -0 $KP 2>/dev/null' 200
c "13.1 the kernel ended on SIGTERM" bash -c "! kill -0 $KP 2>/dev/null"
c "13.1 its $KIDS procs ended with it (put to sleep; subagents too)" waitfor '[ -z "$(procof "$K/kernel/procs/.*")" ]' 200
kill "$SKP" 2>/dev/null; wait "$SKP" 2>/dev/null       # the test .sock servers
sleep 0.5
LEFT=$(pgrep -af "$W|$ME/" | grep -v -e "^$$ " -e 'run\.sh' -e pgrep)
c "13.2 no process left behind" [ -z "$LEFT" ]
[ -n "$LEFT" ] && printf '     left: %s\n' "$LEFT"
echo "     pgrep -af \"<scratch>|<this folder>/\" (but run.sh): ${LEFT:-nothing}"
BUGS=$(find "$W" -name '*log' -type f -exec grep -h ': BUG \|^Traceback' {} + 2>/dev/null)
c "13.3 no handler raised an exception (the servers log a BUG line for one)" [ -z "$BUGS" ]
[ -n "$BUGS" ] && printf '     %s\n' "$BUGS"

echo
echo "TOTAL: $PASS PASS, $FAIL FAIL ($(( $(date +%s) - T0 )) s; scratch $W)"
[ "$FAIL" = 0 ]
