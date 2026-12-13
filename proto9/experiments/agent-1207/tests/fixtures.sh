# tests/fixtures.sh: what run.sh sets up under the scratch folder $W before section 1 (sourced): scratch hooks and tools, the test servers (.in/.out, .sock, a fake OpenAI server script, rawchk), the kernel $K and newagent. Not a script of its own.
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
cat >/dev/null; printf '{"from": "tool"}' | "$AOSD/aos" req "\$AOS_AGENT_SELF" agent emit from_tool && echo emitted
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
# envproc: a bare proc for kernel exec: records its argv count and AOS_PROC_SELF, writes state (running, proc 0.4.x) there, then sleeps
echo "argc=\$# self=\${AOS_PROC_SELF:-none} kernel=\${AOS_KERNEL:-none} cwd=\$(pwd)" > "$W/envproc.out"
echo running > "\$AOS_PROC_SELF/state"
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
    def do_GET(self):     # litellm --models: GET /v1/models (12-13)
        ok = self.path == '/v1/models'
        ids = ('gpt-x', 'chatgpt-gpt-luna', 'deepseek-chat', 'ollama-qwen', 'lm-studio-x')
        b = json.dumps({'object': 'list', 'data': [{'id': i, 'object': 'model'} for i in ids]} if ok else {'error': 'no'}).encode()
        self.send_response(200 if ok else 404); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b)))
        self.end_headers(); self.wfile.write(b)
s = HTTPServer(('127.0.0.1', 0), H)
open(os.path.join(D, 'oai.port.tmp'), 'w').write(str(s.server_address[1])); os.replace(os.path.join(D, 'oai.port.tmp'), os.path.join(D, 'oai.port'))
s.serve_forever()
EOF
mkdir -p "$W/look/sub"; d=look; printf '#!/bin/sh\necho "%s-exec: $*"\n' "$d" > "$W/$d/.exec"; printf '#!/bin/sh\necho "sub-exec: $*"\n' > "$W/$d/sub/.exec"; chmod +x "$W/$d/.exec" "$W/$d/sub/.exec"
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
# llmenv: an llm that answers with the AOS_AGENT_SELF and AOS_KERNEL it got
cat > "$W/llmenv" <<'EOF'
#!/bin/sh
cat > /dev/null; printf '{"text": "self=%s kernel=%s"}\n' "${AOS_AGENT_SELF:-none}" "${AOS_KERNEL:-none}"
EOF
chmod +x "$W/llmenv"
newagent() { x "$C" "$K" kernel exec "${1:-$S}"; ID=$(printf '%s\n' "$OUT" | tail -1); P=$K/kernel/procs/$ID; }
# sockprog SOCK: a one-line shell $W/sp/<same file name> that sends the request words to SOCK (aos req); prints its path.
# A hook, tool or llm is registered as a program, so a .sock is registered through a shell like this one.
sockprog() { local p=$W/sp/$(basename "$1"); mkdir -p "$W/sp"; printf '#!/bin/sh\nexec "%s/aos" req "%s" "$@"\n' "$AOSD" "$1" > "$p"; chmod +x "$p"; printf '%s\n' "$p"; }
