#!/usr/bin/env bash
# Test edge cases in replies from a local image generation endpoint.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init imagegen-odd "$1" "$2"
rm -rf "$W"; mkdir -p "$W/d/resp" "$W/tmp" || exit 1
export TMPDIR=$W/tmp      # Keep generated pictures inside the work folder.
SPID=
trap '[ -n "$SPID" ] && kill "$SPID" 2>/dev/null' EXIT
G=$H/lib/llm/openai-image-gen
cat > "$W/srv.py" <<'EOS2'
import http.server, os, sys

D = sys.argv[2]


class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get('content-length') or 0))
        n = self.path.strip('/')
        with open(os.path.join(D, 'resp', n + '.json'), 'rb') as f:
            body = f.read()
        self.send_response(200)
        self.send_header('content-length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
with open(sys.argv[1], 'w', encoding='utf-8') as f:
    f.write(str(s.server_address[1]))
s.serve_forever()
EOS2
python3 "$W/srv.py" "$W/port" "$W/d" & SPID=$!
for i in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
URL=http://127.0.0.1:$(cat "$W/port")

W=$W python3 - <<'EOS2' || exit 1
import base64, json, os, struct, zlib

W = os.environ['W']


def chunk(t, d):
    return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))


def png(k):
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b'\x00' + bytes([k, 0, 0]))) + chunk(b'IEND', b''))


def b64(b):
    return base64.b64encode(b).decode()


def msg(text):
    return {'type': 'message', 'role': 'assistant', 'content': [{'type': 'output_text', 'text': text}]}


call = {'type': 'function_call', 'call_id': 'c1'}
replies = {
    'nostatus': [{'type': 'image_generation_call', 'result': b64(png(1))}, msg('hi')],
    'emptyonly': [msg('')],
    'listargs': [dict(call, name='f', arguments='[1,2]')],
    'noname': [dict(call, arguments='{}')],
}
for name, output in replies.items():
    with open(f'{W}/d/resp/{name}.json', 'w', encoding='utf-8') as f:
        json.dump({'output': output}, f)
EOS2
printf '%s\n' '{"history":[{"role":"user","text":"draw"}]}' > "$W/in.json"

pf() {   # pf NAME STATUS: record one result using the shared counters.
  if [ "$2" = 0 ]; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    printf '  rc=%s out=%s err=%s\n' "$RC" "$OUT" "$ERR"
  fi
}
gen() {   # gen REPLY: capture stdout, exit code, and stderr.
  OUT=$("$G" --url "$URL/$1" --model m < "$W/in.json" 2>"$W/err"); RC=$?; ERR=$(cat "$W/err")
}
js() {
  printf '%s' "$OUT" | python3 -c "import json,os,sys; d=json.load(sys.stdin); sys.exit(0 if ($1) else 1)" 2>/dev/null
}

gen nostatus
[ "$RC" = 0 ] && [ -z "$ERR" ] && js "d['text'] == 'hi' and len(d['media']) == 1 and os.path.isfile(d['media'][0]['path'])"
pf nostatus $?
gen emptyonly
[ "$RC" != 0 ] && [ "$RC" != 3 ] && [ -z "$ERR" ] && [[ $OUT == *'the model returned no words, no calls and no picture' ]]
pf emptyonly $?
gen listargs
[ "$RC" = 0 ] && [ -z "$ERR" ] && js "d['calls'][0]['args'] == {'_unparsed_arguments': '[1,2]'}"
pf listargs $?
gen noname
[ "$RC" = 1 ] && [ -z "$ERR" ] && [[ $OUT == *'a function_call from the model has no name' ]]
pf noname $?
finish
