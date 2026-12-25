#!/usr/bin/env bash
# p-llm-ask.sh: what an llm call may bring to the llm kernel: pictures checked before they are read or passed on, "system" and "text" strings only, a body not too large and not too slow.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-ask "$1" "$2"
rm -rf "$W"; mkdir -p "$W/src/llm" "$W/pic"
SPID=
trap '[ -n "$SPID" ] && kill $SPID 2>/dev/null; aos-shutdown "$W/r" >/dev/null 2>&1' EXIT
cat > "$W/srv.py" <<'EOP'
import http.server, sys
class H(http.server.BaseHTTPRequestHandler):      # keeps every body it is sent, one a line; answers "ok"
    def do_POST(self):
        got = self.rfile.read(int(self.headers.get('content-length') or 0))
        with open(sys.argv[2], 'ab') as fh:
            fh.write(got + b'\n')
        b = b'{"choices":[{"message":{"content":"ok"}}]}'
        self.send_response(200); self.send_header('content-length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
open(sys.argv[1], 'w').write(str(s.server_address[1]))
s.serve_forever()
EOP
: > "$W/sent"
python3 "$W/srv.py" "$W/port" "$W/sent" & SPID=$!
for i in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
URL=http://127.0.0.1:$(cat "$W/port")/v1
printf '#!/bin/sh\ncat > /dev/null\necho x >> "%s"\necho %s\n' "$W/sent" "'{\"text\":\"ok\"}'" > "$W/behind"; chmod +x "$W/behind"
cat > "$W/src/llm/conf.json" <<EOF
{"models": [{"name": "up", "about": "asked by L", "media": ["image"], "openai": {"url": "$URL", "model": "m"}},
  {"name": "text", "about": "asked by L, no pictures", "openai": {"url": "$URL", "model": "m"}},
  {"name": "behind", "about": "a program", "media": ["image"], "llm": ["$W/behind"]}]}
EOF
ln -s "$H/lib/llm/kernel/llm-kernel" "$W/src/.exec"
python3 - "$W/pic" <<'EOP'
import os, struct, sys, zlib
d = sys.argv[1] + '/'
def png(w, h, more=b''):
    def chunk(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b'\0' * 4)) + chunk(b'IEND', b'') + more)
open(d + 'ok.png', 'wb').write(png(1, 1))
open(d + 'big.png', 'wb').write(png(1, 1, b'\0' * (5 << 20)))
open(d + 'five.png', 'wb').write(png(1, 1, b'\0' * ((5 << 20) - 200)))
open(d + 'wide.png', 'wb').write(png(6000, 6000))
open(d + 'cut.png', 'wb').write(png(1, 1)[:12])
open(d + 'secret.txt', 'w').write('SECRET-WORDS\n')
os.mkfifo(d + 'fifo')
os.symlink('ok.png', d + 'link.png')
EOP
# all that is started below has at most 3 GB of address space: a kernel that reads an endless file again fails here, not the machine
if ! out=$(ulimit -v 3000000; aos-boot "$W/r" 2>&1); then fail=$((fail+1)); echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; finish; exit; fi
R=$(realpath "$W/r")
aos req "$R" kernel exec --name L --log L.log "$W/src" >/dev/null; L=$R/kernel/procs/L
for i in $(seq 100); do aos req "$L" llm status >/dev/null 2>&1 && break; sleep 0.1; done
# the cap must be on L itself, or the endless file below is not asked for
if grep -Eq '^Max address space +3072000000 ' "/proc/$(aos req "$R" kernel ls -j | python3 -c 'import json,sys
for l in sys.stdin:
    d = json.loads(l)
    for p in d if isinstance(d, list) else [d]:
        if str(p.get("id")) == "L": print(p.get("pid"))')/limits" 2>/dev/null; then CAPPED=1; pass=$((pass+1)); echo "PASS capped"
else CAPPED=; fail=$((fail+1)); echo "FAIL capped"; echo "  L has no address space limit: /dev/zero not tried"; fi
sent() { wc -l < "$W/sent"; }
# ask NAME WANT-RC WANT-OUT(fixed string) MODEL BODY: and unless WANT-RC is 0, nothing reached what is behind
ask() {
  local o rc n; n=$(sent)
  o=$(printf '%s' "$5" | timeout 20 aos req "$L" llm call --model "$4" 2>&1); rc=$?
  if [ "$rc" = "$2" ] && printf '%s' "$o" | grep -Fq -- "$3" && { [ "$rc" = 0 ] || [ "$(sent)" = "$n" ]; }; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  rc=%s sent=%s out=%s\n' "$rc" "$(($(sent)-n))" "$o" | cut -c1-600; fi
}
pic() { printf '{"history":[{"role":"user","text":"look","media":[{"type":"image","mime":"%s","path":"%s"}]}]}' "${2:-image/png}" "$1"; }
P=$W/pic
for m in up behind; do
  ask $m-ok 0 '"ok"' $m "$(pic "$P/ok.png")"
  ask $m-link 0 '"ok"' $m "$(pic "$P/link.png")"
  ask $m-five-mib 0 '"ok"' $m "$(pic "$P/five.png")"
  ask $m-not-a-picture 2 'message 1: image 1: "'"$P/secret.txt"'" is not a png, jpeg, gif or webp picture' $m "$(pic "$P/secret.txt")"
  ask $m-fifo 2 'is not a file' $m "$(pic "$P/fifo")"
  [ -n "$CAPPED" ] && ask $m-device 2 'is not a file' $m "$(pic /dev/zero)"
  ask $m-folder 2 'is not a file' $m "$(pic "$P")"
  ask $m-missing 2 'No such file' $m "$(pic "$P/none.png")"
  ask $m-too-large 2 'image too large' $m "$(pic "$P/big.png")"
  ask $m-pixels 2 'picture too large: 6000 x 6000' $m "$(pic "$P/wide.png")"
  ask $m-cut-short 2 'is a broken png picture' $m "$(pic "$P/cut.png")"
  ask $m-mime-differs 2 'says image/jpeg, but the file is image/png' $m "$(pic "$P/ok.png" image/jpeg)"
  ask $m-relative 2 'not an absolute path' $m "$(pic ok.png)"
  ask $m-nul 2 'no path of a file' $m "$(pic '/a\u0000b')"
  nine=$(python3 -c 'import json,sys; i={"type":"image","mime":"image/png","path":sys.argv[1]}; print(json.dumps({"history":[{"role":"user","text":"x","media":[i]*9}]}))' "$P/ok.png")
  ask $m-nine 2 'too many pictures: 9, limit 8' $m "$nine"
  many=$(python3 -c 'import json,sys; i={"type":"image","mime":"image/png","path":sys.argv[1]}; print(json.dumps({"history":[{"role":"user","text":"x","media":[i]*7}]*2}))' "$P/five.png")
  ask $m-in-all 2 'too large together' $m "$many"
done
full=$(python3 -c 'import json,sys; m={"text":"x","media":[{"type":"image","mime":"image/png","path":sys.argv[1]}]*8}
print(json.dumps({"history":[dict(m,role="user")],"round":[dict(m,id="1")]}))' "$P/five.png")
ask round-copies-not-counted-twice 0 '"ok"' behind "$full"
ask round-copy 2 'round item 1: image 1' behind '{"history":[{"role":"user","text":"x"}],"round":[{"id":"1","text":"x","media":[{"type":"image","mime":"image/png","path":"'"$P/secret.txt"'"}]}]}'
grep -q SECRET-WORDS "$W/sent"; [ $? = 1 ] && [ "$(grep -c U0VDUkVU "$W/sent")" = 0 ]; r=$?
if [ $r = 0 ]; then pass=$((pass+1)); echo "PASS secret-not-sent"; else fail=$((fail+1)); echo "FAIL secret-not-sent"; fi

PARTS='[{"type":"image_url","image_url":{"url":"file:///etc/hostname"}}]'
for m in text behind; do
  ask $m-system-parts 2 '"system" must be a string' $m '{"system":'"$PARTS"',"history":[{"role":"user","text":"x"}]}'
  ask $m-text-parts 2 'history message 2' $m '{"history":[{"role":"user","text":"x"},{"role":"user","text":'"$PARTS"'}]}'
  ask $m-text-parts-calls 2 'history message 1' $m '{"history":[{"role":"assistant","text":'"$PARTS"',"calls":[{"id":"a","name":"n","args":{}}]},{"role":"tool","id":"a","text":"r"}]}'
  ask $m-round-parts 2 'round item 1' $m '{"history":[{"role":"user","text":"x"}],"round":[{"id":"1","text":'"$PARTS"'}]}'
  ask $m-history-object 2 '"history" must be a list' $m '{"history":{"a":1}}'
  ask $m-history-words 2 '"history" must be a list' $m '{"history":["x"]}'
  ask $m-calls-number 2 '"calls"' $m '{"history":[{"role":"assistant","text":"x","calls":5}]}'
  ask $m-null-is-absent 0 '"ok"' $m '{"system":null,"history":[{"role":"assistant","text":null,"calls":[{"id":"a","name":"n","args":{}}]},{"role":"tool","id":"a","text":"r"}]}'
done
o=$(printf '%s' '{"system":'"$PARTS"',"history":[{"role":"user","text":"x"}]}' | "$H/lib/llm/openai-text" --url "$URL" --model m); rc=$?
if [ $rc = 2 ] && printf '%s' "$o" | grep -Fq '"system" must be a string'; then pass=$((pass+1)); echo "PASS direct-system-parts"
else fail=$((fail+1)); echo "FAIL direct-system-parts"; echo "  rc=$rc out=$o"; fi

# the body: 32 MiB at most, by either sock; one refused half sent still gets to read why
python3 - "$L/llm/.sock" "$L/.sock" <<'EOP' > "$W/body.out" 2>&1
import os, socket, sys
def go(path, line, chunks, wait=30):
    os.chdir(os.path.dirname(path))
    s = socket.socket(socket.AF_UNIX); s.settimeout(wait); s.connect('./.sock')
    s.sendall(line)
    try:
        for c in chunks:
            s.sendall(c)
        s.shutdown(socket.SHUT_WR)
    except OSError:      # refused before it was all sent: the answer is still there to read
        pass
    got = b''
    try:
        while True:
            b = s.recv(65536)
            if not b:
                break
            got += b
    except OSError as e:
        got += repr(e).encode()
    return got
def say(name, ok, got):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '\n  ' + repr(got[:400])))
aspect, top = sys.argv[1:]
M = 1 << 20
pad = lambda n: [b'{"history":[{"role":"user","text":"x"}],"pad":"'] + [b'a' * M] * n + [b'"}']
for name, path, line in (('aspect', aspect, b'call --model text\n'), ('top', top, b'llm call --model text\n')):
    g = go(path, line, pad(31)); say(f'body-31-mib-{name}', b'"ok"' in g and g.endswith(b'x 0\n'), g)
    g = go(path, line, pad(33)); say(f'body-33-mib-{name}', b'larger than 33554432 bytes' in g and b'\nx 2\n' in g, g)
EOP
cat "$W/body.out"; pass=$((pass+$(grep -c '^PASS ' "$W/body.out"))); fail=$((fail+$(grep -vc '^PASS \|^  ' "$W/body.out")))
# the time limit, 1 s here, on a served socket; and a picture is judged as opened: swapped or growing after the first look
timeout 60 python3 - "$H/lib" "$W/pic" "$W" <<'EOP' > "$W/unit.out" 2>&1
import os, socket, sys, time
lib, pic, work = sys.argv[1:]
sys.path.insert(0, lib + '/base')
import resource
resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
import aos_path, aos_pic, aos_serve, llmkbody
from llmkbase import Bad
def say(name, ok, got):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '\n  ' + repr(got)[:400]))
say('limits', (llmkbody.BODY_MAX, llmkbody.BODY_WAIT) == (32 << 20, 60), (llmkbody.BODY_MAX, llmkbody.BODY_WAIT))
def handler(argv, stdin, out):
    try:
        got = llmkbody.read(stdin, 1000, 1)
    except Bad as e:
        out.write(str(e)); return 2
    time.sleep(1.5)      # over the limit: it is off once the body is there
    out.write(f'{len(got)} bytes'); return 0
os.chdir(work)
srv = aos_serve.serve('u.sock', handler)
def go(chunks, close, pause=0):
    s = socket.socket(socket.AF_UNIX); s.settimeout(20); s.connect('u.sock'); t = time.monotonic()
    s.sendall(b'call\n')
    try:
        for c in chunks:
            s.sendall(c); time.sleep(pause)
        if close:
            s.shutdown(socket.SHUT_WR)
    except OSError:
        pass
    got = b''
    while b := s.recv(65536):
        got += b
    return got, time.monotonic() - t
g, t = go([b'abc'], True); say('body-whole', g.endswith(b'3 bytes' + b'x 0\n') , g)
g, t = go([b'abc'], False); say('body-stalls', b'did not come whole within 1 s' in g and g.endswith(b'x 2\n') and t < 3, (g, t))
g, t = go([b'a'] * 40, True, 0.1); say('body-drips', b'did not come whole within 1 s' in g and g.endswith(b'x 2\n'), (g, t))
def load(p, take=None):
    try:
        return aos_pic.load(p, take)
    except aos_pic.PicBad as e:
        return str(e)
ok = open(pic + '/ok.png', 'rb').read()
p = work + '/turn.png'
def fresh():
    if os.path.lexists(p):
        os.unlink(p)
    open(p, 'wb').write(ok)
fresh()
g = load(p, lambda n: os.replace(pic + '/secret.txt', p)); say('swapped-after-open', g == ('image/png', ok), g)
fresh()
def grow(n):
    with open(p, 'ab') as fh:
        fh.write(b'\0' * (6 << 20))
g = load(p, grow); say('growing', isinstance(g, str) and 'more than 5242880 bytes' in g, g)
fresh()
real = os.open
def swap(path, *a, **k):      # between the look at the path and the open
    if path == p:
        os.replace(pic + '/fifo', p)
    return real(path, *a, **k)
os.open = swap
g = load(p); os.open = real; say('swapped-before-open', isinstance(g, str) and 'is not a file' in g, g)
EOP
cat "$W/unit.out"; pass=$((pass+$(grep -c '^PASS ' "$W/unit.out"))); fail=$((fail+$(grep -vc '^PASS \|^  ' "$W/unit.out")))
finish
