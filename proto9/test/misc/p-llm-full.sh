#!/usr/bin/env bash
# p-llm-full.sh: all llm calls together: the llm kernel holds at most 256 MiB of stdin and picture files, the next caller waits, and is refused after its time.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-full "$1" "$2"
rm -rf "$W"; mkdir -p "$W/src/llm" "$W/small/llm" "$W/u"
SPID=
trap '[ -n "$SPID" ] && kill $SPID 2>/dev/null; aos-shutdown "$W/r" >/dev/null 2>&1' EXIT
cat > "$W/srv.py" <<'EOP'
import http.server, sys
class H(http.server.BaseHTTPRequestHandler):      # reads the body away, answers "ok"
    def do_POST(self):
        left = int(self.headers.get('content-length') or 0)
        while left > 0 and (got := self.rfile.read(min(left, 1 << 20))):
            left -= len(got)
        b = b'{"choices":[{"message":{"content":"ok"}}]}'
        self.send_response(200); self.send_header('content-length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
open(sys.argv[1], 'w').write(str(s.server_address[1]))
s.serve_forever()
EOP
python3 "$W/srv.py" "$W/port" & SPID=$!
for i in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
URL=http://127.0.0.1:$(cat "$W/port")/v1
printf '{"models": [{"name": "up", "about": "asked by L", "media": ["image"], "openai": {"url": "%s", "model": "m"}}]}\n' "$URL" > "$W/src/llm/conf.json"
cp "$W/src/llm/conf.json" "$W/small/llm/conf.json"
ln -s "$H/lib/llm/kernel/llm-kernel" "$W/src/.exec"
# the same kernel with 1 MiB for all calls together and 2 s to find room, so that a refusal does not take 60 s
cat > "$W/small/.exec" <<EOP
#!/usr/bin/env python3
import sys
K = '$H/lib/llm/kernel'
sys.dont_write_bytecode = True
sys.path[:0] = [K, '$H/lib/base']
import aos_path, llmkbody
if hasattr(llmkbody, 'Held'):
    llmkbody.BODY_WAIT = 2
    llmkbody.read.__defaults__ = (llmkbody.BODY_MAX, 2, None)
    llmkbody.Held.__init__.__defaults__ = (1 << 20,)
exec(compile(open(K + '/llm-kernel').read(), K + '/llm-kernel', 'exec'), {'__name__': '__main__', '__file__': K + '/llm-kernel'})
EOP
chmod +x "$W/small/.exec"
python3 - "$W/five.png" <<'EOP'
import struct, sys, zlib
def chunk(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
       + chunk(b'IDAT', zlib.compress(b'\0' * 4)) + chunk(b'IEND', b''))
open(sys.argv[1], 'wb').write(png + b'\0' * ((5 << 20) - 200))
EOP
cat > "$W/c.py" <<'EOP'
# c.py: what the python parts of p-llm-full.sh share: a caller by hand on a .sock, and a PASS/FAIL line.
import os, select, socket
M = 1 << 20
def say(name, ok, got=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '\n  ' + repr(got)[:400]), flush=True)
class Call:
    def __init__(self, sock, line, body=b''):
        here = os.getcwd(); os.chdir(os.path.dirname(sock))
        self.s = socket.socket(socket.AF_UNIX); self.s.connect('./' + os.path.basename(sock)); os.chdir(here)
        self.s.sendall(line)
        self.body, self.sent = memoryview(body), 0
    def push(self, stall=0.7):
        """Send on until all of the body is taken or nothing more is for stall s. -> the bytes taken now."""
        was = self.sent
        self.s.setblocking(False)
        while self.sent < len(self.body) and select.select([], [self.s], [], stall)[1]:
            try:
                self.sent += self.s.send(self.body[self.sent:self.sent + M])
            except BlockingIOError:
                pass
            except OSError:
                break
        self.s.setblocking(True)
        return self.sent - was
    def end(self):
        try:
            self.s.shutdown(socket.SHUT_WR)
        except OSError:
            pass
    def answer(self, wait=20):
        got = b''
        self.s.settimeout(wait)
        try:
            while b := self.s.recv(65536):
                got += b
        except OSError as e:
            got += repr(e).encode()
        return got
    def close(self):
        self.s.close()
EOP
# all that is started below has at most 3 GB of address space
if ! out=$(ulimit -v 3000000; aos-boot "$W/r" 2>&1); then fail=$((fail+1)); echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; finish; exit; fi
R=$(realpath "$W/r")
up() {   # up NAME SRC: an llm kernel NAME from SRC, answering
  aos req "$R" kernel exec --name "$1" --log "$1.log" "$2" >/dev/null
  for i in $(seq 100); do aos req "$R/kernel/procs/$1" llm status >/dev/null 2>&1 && break; sleep 0.1; done
}
count() {   # count FILE: its PASS and FAIL lines into pass and fail; a python part that died is a fail
  cat "$1"; pass=$((pass+$(grep -c '^PASS ' "$1"))); fail=$((fail+$(grep -c '^FAIL \|^Traceback' "$1")))
}
up L "$W/src"; up S "$W/small"

# many callers never finishing; then whole calls held in the queue
PYTHONPATH=$W PYTHONDONTWRITEBYTECODE=1 timeout 90 python3 - "$R/kernel/procs/L" "$W/five.png" <<'EOP' > "$W/big.out" 2>&1
import json, subprocess, sys, time
from c import M, Call, say
L, pic = sys.argv[1:]
sock = L + '/llm/.sock'
def llm(*a, stdin=''):
    r = subprocess.run(['aos', 'req', L, 'llm', *a], input=stdin, capture_output=True, text=True, timeout=30)
    return r.returncode, r.stdout
def normal(name):
    rc, o = llm('call', '--model', 'up', stdin='{"history":[{"role":"user","text":"hi"}]}')
    say(name, rc == 0 and '"ok"' in o, (rc, o))
pad = b'{"history":[{"role":"user","text":"x"}],"pad":"' + b'a' * (30 * M)
calls = [Call(sock, b'call --model up\n', pad) for _ in range(12)]
for c in calls:
    c.push()
total = sum(c.sent for c in calls)
say('unfinished-held-at-256-mib', 240 * M <= total <= 266 * M, f'{total / M:.1f} MiB taken of 360')
for c in calls[:3]:
    c.close()
more = sum(c.push() for c in calls[3:])
say('unfinished-waiting-goes-on', more > 40 * M, f'{more / M:.1f} MiB more after three left')
for c in calls[3:]:
    c.close()
time.sleep(0.5)
normal('unfinished-then-normal')

def queue():
    return [l.split('\t')[0] for l in llm('queue')[1].splitlines() if '\t' in l]
def until(n, wait=15):
    end = time.monotonic() + wait
    while len(queue()) != n and time.monotonic() < end:
        time.sleep(0.2)
    return queue()
llm('hold')
media = [{'type': 'image', 'mime': 'image/png', 'path': pic}] * 8
body = json.dumps({'history': [{'role': 'user', 'text': 'look', 'media': media}], 'pad': 'a' * (30 * M)}).encode()
calls = []
for n in range(1, 5):      # each counts 70 MiB: three fit
    c = Call(sock, b'call --model up\n', body)
    c.push(5); c.end(); calls.append(c)
    if n < 4:
        q = until(n)
        say(f'held-queued-{n}', len(q) == n, q)
time.sleep(3)
q = queue()
say('held-fourth-not-queued', len(q) == 3, q)
llm('drop', q[0] if q else '1')
g = calls[0].answer()
say('held-dropped-gets-5', g.endswith(b'x 5\n'), g[-300:])
time.sleep(1)
q2 = until(3)
say('held-fourth-in-after-drop', len(q) == 3 and len(q2) == 3 and set(q[1:]) < set(q2) and q[0] not in q2, (q, q2))
for n in queue():
    llm('drop', n)
got = [c.answer()[-200:] for c in calls[1:]]
say('held-all-dropped', all(g.endswith(b'x 5\n') for g in got), got)
llm('go')
normal('held-then-normal')
EOP
count "$W/big.out"

# Held and Share by themselves, on a served socket: 1000 bytes in all
PYTHONPATH=$W PYTHONDONTWRITEBYTECODE=1 timeout 40 python3 - "$H/lib" "$W/u" <<'EOP' > "$W/unit.out" 2>&1
import os, sys, threading, time
lib, work = sys.argv[1:]
sys.path.insert(0, lib + '/base')
import aos_path, aos_serve, llmkbody, proclib
from c import Call, say
held = llmkbody.Held(1000)
stop, release = threading.Event(), threading.Event()
how = []
def handler(argv, stdin, out):
    share = held.share(lambda: 'stopping' if stop.is_set() else 'hup' if proclib.hung_up(out) else '')
    try:
        got = llmkbody.read(stdin, 1 << 20, float(argv[2]), share)
        if argv[1] == 'keep':
            release.wait(10)
        out.write(f'{len(got)} bytes'); return 0
    except llmkbody.NoRoom as e:
        how.append(e.how); out.write(e.how); return 1
    finally:
        share.free(); share.free()
os.chdir(work)
aos_serve.serve('u.sock', handler)
def call(n, kind='go', wait=1):
    c = Call(work + '/u.sock', f'call {kind} {wait}\n'.encode(), b'a' * n)
    c.push(); c.end(); return c
def held_is(n):
    end = time.monotonic() + 3
    while held.n != n and time.monotonic() < end:
        time.sleep(0.02)
    return held.n == n
k = call(500, 'keep', 20)      # kept: a socket let go of is a caller gone
say('unit-counted', held_is(500), held.n)
t = time.monotonic(); g = call(600).answer(); t = time.monotonic() - t
say('unit-full-after-its-time', b'full' in g and g.endswith(b'x 1\n') and 0.8 < t < 3, (g, t))
say('unit-full-gave-back', held_is(500), held.n)
c = Call(work + '/u.sock', b'call go 20\n', b'a' * 200)
c.push()
say('unit-part-counted', held_is(700), held.n)
c.body, c.sent = memoryview(b'a' * 700), 0
c.push(); time.sleep(0.3); c.close()
say('unit-hup-gave-back', held_is(500) and how[-1:] == ['hup'], (held.n, how))
w = call(600, wait=10)
time.sleep(0.3); waiting = held.n == 500
release.set()
g = w.answer()
say('unit-waits-then-gets-in', waiting and b'600 bytes' in g and g.endswith(b'x 0\n'), (waiting, g))
say('unit-all-given-back-free-twice', held_is(0), held.n)
cs = [Call(work + '/u.sock', b'call go 5\n', b'a' * 400) for _ in range(4)]      # each a part, none whole: 1000 are full
for n in (300, 100):
    for c in cs:
        c.s.sendall(b'a' * n)
    time.sleep(0.3)
for c in cs:
    c.end()
t = time.monotonic(); g = [c.answer() for c in cs]; t = time.monotonic() - t
say('unit-many-parts-all-get-in', all(x.endswith(b'x 0\n') for x in g) and t < 3, (g, t))
release.clear()
k = call(900, 'keep', 20); held_is(900)
w = call(600, wait=30); time.sleep(0.3)
t = time.monotonic(); stop.set(); g = w.answer(); t = time.monotonic() - t
say('unit-stopping-ends-the-wait', b'stopping' in g and t < 1, (g, t))
release.set()
EOP
count "$W/unit.out"

# the refusal in a whole kernel (1 MiB, 2 s): what the caller gets, the ledger line
PYTHONPATH=$W PYTHONDONTWRITEBYTECODE=1 timeout 40 python3 - "$R/kernel/procs/S" <<'EOP' > "$W/small.out" 2>&1
import glob, json, subprocess, sys, time
from c import Call, say
S = sys.argv[1]
def aos(*a):
    return subprocess.run(['aos', 'req', S, *a], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30).stdout
def rows():
    return [json.loads(l) for f in glob.glob(S + '/llm/ledger/*') for l in open(f)]
def call(frm, n=600_000):
    c = Call(S + '/llm/.sock', f'call --model up --from {frm}\n'.encode(),
             json.dumps({'history': [{'role': 'user', 'text': 'x'}], 'pad': 'a' * n}).encode())
    c.push(); c.end(); return c
def queued():      # calls in llm queue: one that waits for room is not one of them
    return sum('\t' in l for l in aos('llm', 'queue').splitlines())
aos('llm', 'hold')
a = call('first'); time.sleep(0.5)      # kept: a socket let go of is a caller gone
t = time.monotonic()      # by aos req, as a caller in real life: it is still writing when the refusal comes
p = subprocess.run(['aos', 'req', S, 'llm', 'call', '--model', 'up', '--from', 'second'], capture_output=True, text=True, timeout=30,
                   input=json.dumps({'history': [{'role': 'user', 'text': 'x'}], 'pad': 'a' * 600_000}))
t = time.monotonic() - t
say('refused-rc-and-line', p.returncode == 1 and 'are too large together (over 1048576 bytes): nothing was sent, try again later' in p.stdout,
    (p.returncode, p.stdout, p.stderr, t))
r = [x for x in rows() if x['from'] == 'second']
say('refused-ledger', len(r) == 1 and r[0]['rc'] == 1 and r[0]['sent'] is False and r[0]['model'] == 'up', r)
c = call('third'); time.sleep(0.4); q = queued(); c.close(); time.sleep(0.5)
r = [x for x in rows() if x['from'] == 'third']
say('left-while-waiting-ledger', q == 1 and len(r) == 1 and r[0]['rc'] is None and r[0]['sent'] is False, r)
d = call('fourth'); time.sleep(0.4); q = queued()
aos('ctl', 'stop')
g = d.answer()
say('stopping-while-waiting', q == 1 and g.endswith(b'x 1\n') and b'stopping' in g, g)
EOP
count "$W/small.out"
finish
