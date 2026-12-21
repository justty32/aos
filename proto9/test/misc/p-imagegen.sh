#!/usr/bin/env bash
# p-imagegen.sh: the images-out llm (aos-spec/llm/image-gen.md): openai-image-gen on a fake Responses server, assistant images in openai-image's chat body, fake-llm drawpic, kernel media_out.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init imagegen "$1" "$2"
rm -rf "$W"; mkdir -p "$W/d/resp" "$W/tmp"
export TMPDIR=$W/tmp      # the programs' picture folders are under it, not the shared /tmp
SPID=
trap '[ -n "$SPID" ] && kill $SPID 2>/dev/null; aos-shutdown "$W/r" >/dev/null 2>&1' EXIT
L=$H/lib/llm; G=$L/openai-image-gen; F=$L/fake-llm; UID_=$(id -u); MD=$TMPDIR/aos-openai-media-$UID_; FD=$TMPDIR/aos-fake-media-$UID_
cat > "$W/srv.py" <<'EOS2'
import http.server, sys, os
D = sys.argv[2]
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        b = self.rfile.read(int(self.headers.get('content-length') or 0))
        n = self.path.strip('/')
        for k, v in (('last.body', b), ('paths', None)):
            open(os.path.join(D, k), 'ab' if v is None else 'wb').write(v if v is not None else (n + '\n').encode())
        open(os.path.join(D, 'last.auth'), 'w').write(self.headers.get('authorization') or '')
        f = os.path.join(D, 'resp', n)
        st = int(open(f + '.status').read()) if os.path.exists(f + '.status') else 200
        body = open(f + '.json', 'rb').read()
        self.send_response(st)
        if n == 'r429':
            self.send_header('Retry-After', '7')
        self.send_header('content-length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
open(sys.argv[1], 'w').write(str(s.server_address[1]))
s.serve_forever()
EOS2
python3 "$W/srv.py" "$W/port" "$W/d" & SPID=$!
for i in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
URL=http://127.0.0.1:$(cat "$W/port")
KEY=sk-test-KEYKEYKEY-1234
printf '%s' "$KEY" > "$W/key"; chmod 600 "$W/key"

# the replies (the shapes a real upstream gave, and hand-written failures) and the requests
W=$W KEY=$KEY python3 - <<'EOS2'
import base64, json, os, struct, zlib
W, KEY = os.environ['W'], os.environ['KEY']
def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
def png(k): return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b'\x00' + bytes([k, 0, 0]))) + chunk(b'IEND', b'')
open(W + '/p.png', 'wb').write(png(1))
open(W + '/g.png', 'wb').write(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iE7fSQAAAABJRU5ErkJggg=='))
b64 = lambda b: base64.b64encode(b).decode()
call = lambda **kw: {'type': 'image_generation_call', 'id': 'ig_1', 'status': 'completed', 'action': 'generate', **kw}
img = lambda k: call(result=b64(png(k)))
msg = lambda t: {'type': 'message', 'role': 'assistant', 'status': 'completed', 'content': [{'type': 'output_text', 'text': t}]}
inc = {'status': 'incomplete', 'incomplete_details': {'reason': 'max_output_tokens'}}
usage = {'usage': {'input_tokens': 3980, 'output_tokens': 68, 'input_tokens_details': {'cached_tokens': 12}},
         'tool_usage': {'image_gen': {'input_tokens': 36, 'output_tokens': 515}}}
R = {
 'one': {'status': 'completed', 'output': [{'type': 'reasoning', 'id': 'rs_1'}, img(1), msg('here it is')], **usage},
 'empty-text': {'status': 'completed', 'output': [img(1), msg('')]}, 'notext': {'status': 'completed', 'output': [img(1)]},
 'two': {'status': 'completed', 'output': [img(1), img(2), msg('two')]}, 'ok': {'status': 'completed', 'output': [img(3), msg('ok')]},
 'nores-text': {'status': 'completed', 'output': [call(status='failed', result=None, error={'code': 'blocked', 'message': 'no ' + KEY}), msg('I tried')]},
 'nores-none': {'status': 'completed', 'output': [call(status='failed', result=None)]},
 'url': {'status': 'completed', 'output': [call(result='http://127.0.0.1:9/fetched.png'), msg('see the link')]},
 'badb64': {'status': 'completed', 'output': [call(result='!!!not base64!!!'), msg('x')]},
 'notimg': {'status': 'completed', 'output': [call(result=b64(b'hello, not a picture')), msg('x')]},
 'err200': {'error': {'message': 'boom from upstream', 'type': 'server_error', 'code': 'overloaded'}},
 'failed': {'status': 'failed', 'metadata': {'why': 'it broke'}, 'output': []},
 'incomplete': {**inc, 'output': [img(1), msg('partly')]}, 'incomplete-none': {**inc, 'output': []},
 'refusal': {'status': 'completed', 'output': [{'type': 'message', 'content': [{'type': 'refusal', 'refusal': 'I cannot draw that'}]}]},
 'call': {'status': 'completed', 'output': [{'type': 'function_call', 'id': 'fc_1', 'call_id': 'call_abc', 'name': 'echo', 'arguments': '{"text": "hi"}'}, msg('calling')]},
 'empty': {'status': 'completed', 'output': []}, 'notreply': {'hello': 'world'}, 'leak': {'error': {'message': 'bad key ' + KEY}},
}
for n, v in R.items():
    json.dump(v, open(f'{W}/d/resp/{n}.json', 'w'))
for n, st in (('r429', 429), ('r429b', 429), ('r500', 500)):
    open(f'{W}/d/resp/{n}.status', 'w').write(str(st))
    json.dump({'error': {'message': 'slow down ' + KEY}}, open(f'{W}/d/resp/{n}.json', 'w'))
pic = lambda p, **kw: {'type': 'image', 'mime': 'image/png', 'path': p, **kw}
P, U = W + '/p.png', lambda t: {'role': 'user', 'text': t}
echo = [{'id': 'c1', 'name': 'echo', 'args': {'text': 'a'}}]
Q = {
 'draw': {'history': [U('draw a blue circle')]},
 'sys': {'system': 'be brief', 'history': [U('draw')], 'round': [U('draw')]},
 'fn': {'history': [U('use echo'), {'role': 'assistant', 'text': 'sure', 'calls': echo + [{'id': 'c2', 'name': 'echo', 'args': {}}]},
        {'role': 'tool', 'id': 'c1', 'name': 'echo', 'text': 'a'}, {'role': 'tool', 'id': 'zz', 'name': 'x', 'text': 'orphan'}, U('go on')],
        'tools': [{'name': 'echo', 'description': 'say', 'inputSchema': {'type': 'object'}}, {'name': 'bad name', 'description': 'x'}]},
 'pics': {'history': [dict(U('draw a circle'), media=[pic(P, name='in.png')]), {'role': 'assistant', 'text': 'done', 'media': [pic(P), pic(P)]}, U('make it red')]},
 'picscall': {'history': [U('draw'), {'role': 'assistant', 'text': '', 'calls': echo, 'media': [pic(P)]}, {'role': 'tool', 'id': 'c1', 'name': 'echo', 'text': 'r'}, U('red')]},
 'picsonly': {'history': [U('draw'), {'role': 'assistant', 'media': [pic(P)]}, U('red')]},
 'badpic': {'history': [U('x'), {'role': 'assistant', 'text': 'y', 'media': [pic(W + '/nope.png')]}, U('z')]},
 'fresh': {'history': [U('old'), {'role': 'assistant', 'text': 'older', 'ids': ['a']}, U('new')], 'round': [U('new')]},
 'golden': {'system': 'be brief', 'history': [dict(U('hi \u00e9'), media=[pic(W + '/g.png', name='g.png')]),
   {'role': 'assistant', 'text': 'let me', 'calls': [{'id': 'a1', 'name': 'f', 'args': {'x': 1}}, {'name': 'g', 'args': {}}]},
   {'role': 'tool', 'id': 'a1', 'name': 'f', 'text': 'r1'}, {'role': 'tool', 'id': 'zz', 'name': 'h', 'text': 'orphan'}, U('again'),
   {'role': 'assistant', 'text': '', 'calls': [{'id': 'b1', 'name': 'f', 'args': {}}]}, U('next')],
   'tools': [{'name': 'f', 'description': 'd', 'inputSchema': {'type': 'object'}}, {'name': 'bad name', 'description': 'x'}]},
}
for n, v in Q.items():
    json.dump(v, open(f'{W}/q-{n}.json', 'w'))
EOS2

# openai-image's chat body without an assistant image is what it was before them: recorded from the code as it stood then
tr -d '\n' > "$W/gold.json" <<'EOG'
{"model": "m", "messages": [{"role": "system", "content": "be brief"}, {"role": "user", "content": [{"type": "text", "text": "hi é"}, {"type": "image_
url", "image_url": {"url": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iE7fSQAAAABJRU5ErkJggg=="}}]
}, {"role": "assistant", "content": "let me", "tool_calls": [{"id": "a1", "type": "function", "function": {"name": "f", "arguments": "{\"x\": 1}"}}, {
"id": "call_2_1", "type": "function", "function": {"name": "g", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": "a1", "content": "r1"}, {"role
": "tool", "tool_call_id": "call_2_1", "content": "(no result)"}, {"role": "user", "content": "[tool result h]: orphan"}, {"role": "user", "content": 
"again"}, {"role": "assistant", "content": null, "tool_calls": [{"id": "b1", "type": "function", "function": {"name": "f", "arguments": "{}"}}]}, {"ro
le": "tool", "tool_call_id": "b1", "content": "(no result)"}, {"role": "user", "content": "next"}], "tools": [{"type": "function", "function": {"name"
: "f", "description": "d", "parameters": {"type": "object"}}}], "reasoning_effort": "low", "temperature": 0.5, "max_tokens": 99}
EOG

pf() {   # pf NAME STATUS [INFO]: one result
  if [ "$2" = 0 ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; [ -n "$3" ] && printf '%s\n' "$3" | head -9 | sed 's/^/  | /'; fi
}
gen() {   # gen RESP REQ [flags]: openai-image-gen on /RESP with q-REQ.json -> OUT RC ERR
  local r=$1 q=$2; shift 2
  OUT=$("$G" --url "$URL/$r" --model m "$@" < "$W/q-$q.json" 2>"$W/err"); RC=$?; ERR=$(cat "$W/err")
}
chat() {   # chat PROG REQ [flags]: PROG on /chat -> OUT RC ERR
  local p=$1 q=$2; shift 2
  OUT=$("$L/$p" --url "$URL/chat" --model m "$@" < "$W/q-$q.json" 2>"$W/err"); RC=$?; ERR=$(cat "$W/err")
}
js() { printf '%s' "$OUT" | python3 -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if ($1) else 1)" 2>/dev/null; }   # js 'EXPR': d = stdout's JSON
bj() {   # bj 'EXPR': d = the last body sent; i = its input (Responses), m = its messages (chat); t, u, N: shorthands
  B="$W/d/last.body" python3 -c "import json,os,sys; d=json.load(open(os.environ['B'])); i=d.get('input'); m=d.get('messages'); t=lambda s: {'type':'input_text','text':s}
u=lambda s: {'role':'user','content':[t(s)]}; N='These are the images of your previous reply.'; sys.exit(0 if ($1) else 1)" 2>/dev/null
}
ok() { if [ "$RC" = "$2" ] && js "$3" && [ -z "$ERR" ]; then pf "$1" 0; else pf "$1" 1 "rc=$RC out=$OUT err=$ERR"; fi; }   # ok NAME RC EXPR
bad() {   # bad NAME RC REGEX: one line "openai-image-gen: ..." on stdout matching REGEX, nothing on stderr
  if [ "$RC" = "$2" ] && printf '%s' "$OUT" | grep -Eq "^openai-image-gen: .*$3" && [ "$(printf '%s\n' "$OUT" | wc -l)" = 1 ] && [ -z "$ERR" ]; then pf "$1" 0
  else pf "$1" 1 "rc=$RC out=$OUT err=$ERR"; fi
}
sent() { wc -l < "$W/d/paths" 2>/dev/null || echo 0; }

# --- body: input a list, system -> instructions, the image generation tool every time, function tools flat and not strict
gen ok draw
bj "i == [u('draw a blue circle')] and set(d) == {'model', 'input', 'tools'} and d['tools'] == [{'type': 'image_generation', 'output_format': 'png'}]"; pf body-list-and-gen-tool-without-round $?
gen ok sys --effort low --temperature 0.25 --max-tokens 77
bj "d['instructions'] == 'be brief' and i == [u('draw')] and d['tools'][-1] == {'type': 'image_generation', 'output_format': 'png'}"; pf body-system-instructions-gen-tool-with-round $?
bj "d['reasoning'] == {'effort': 'low'} and d['temperature'] == 0.25 and d['max_output_tokens'] == 77 and 'max_tokens' not in d"; pf body-flags $?
gen ok draw --model 'weird/model:1'; bj "d['model'] == 'weird/model:1'"; pf body-model-verbatim $?
gen ok fn
bj "i == [u('use echo'), {'role':'assistant','content':'sure'}, {'type':'function_call','call_id':'c1','name':'echo','arguments':'{\"text\": \"a\"}'}, 
{'type':'function_call','call_id':'c2','name':'echo','arguments':'{}'}, {'type':'function_call_output','call_id':'c1','output':'a'}, 
{'type':'function_call_output','call_id':'c2','output':'(no result)'}, u('[tool result x]: orphan'), u('go on')]"; pf body-calls-and-results $?
bj "d['tools'][0] == {'type':'function','name':'echo','description':'say','parameters':{'type':'object'},'strict':False} and len(d['tools']) == 2"; pf body-function-tool-strict-off $?
gen ok fresh --fresh; bj "i == [u('new')]"; pf body-fresh $?
gen ok pics   # an assistant's images: the user message right after it (and after its tool results), the words, then each image as a string
bj "i[1] == {'role':'assistant','content':'done'} and [p['type'] for p in i[2]['content']] == ['input_text','input_image','input_image'] and i[2]['content'][0] == t(N) and 
i[2]['content'][1]['image_url'].startswith('data:image/png;base64,') and i[3] == u('make it red') and i[0]['content'][1]['type'] == 'input_image'"; pf body-assistant-images-next-user $?
gen ok picscall
bj "[x.get('type') or x['role'] for x in i] == ['user','function_call','function_call_output','user','user'] and i[3]['content'][0] == t(N)"; pf body-assistant-images-after-tool-result $?
gen ok picsonly; bj "[x['role'] for x in i] == ['user','user','user'] and i[1]['content'][0] == t(N)"; pf body-assistant-only-images-no-empty-message $?
n=$(sent); gen ok badpic; bad body-bad-assistant-image-2 2 'message 2: image 1 cannot be read'; [ "$(sent)" = "$n" ]; pf body-bad-image-nothing-sent $?
gen ok draw --key-file "$W/key"   # the key: in the header only, masked wherever the upstream says it
[ "$(cat "$W/d/last.auth")" = "Bearer $KEY" ] && ! grep -q "$KEY" "$W/d/last.body" && ! printf '%s%s' "$OUT" "$ERR" | grep -q "$KEY"; pf key-header-only $?
for r in r500 leak nores-text; do gen $r draw --key-file "$W/key"; ! printf '%s' "$OUT" | grep -q "$KEY" && printf '%s' "$OUT" | grep -q '\*\*\*'; pf key-masked-$r $?; done

# --- reply: a picture (no words, empty words), two, calls; the file; usage
gen one draw
ok reply-one 0 "d['text'] == 'here it is' and len(d['media']) == 1 and list(d['media'][0]) == ['type','mime','path','bytes'] and d['media'][0]['mime'] == 'image/png' and 
d['media'][0]['bytes'] == $(stat -c %s "$W/p.png") and 'calls' not in d"
P1=$(printf '%s' "$OUT" | python3 -c "import json,sys; print(json.load(sys.stdin)['media'][0]['path'])")
[ "$(dirname "$P1")" = "$MD" ] && [ "$(stat -c %a "$MD")" = 700 ] && [ "$(stat -c %u "$MD")" = "$UID_" ] && cmp -s "$P1" "$W/p.png"; pf file-in-media-folder-0700-content $?
[ "$(ls -A "$MD" | grep -c '\.tmp$')" = 0 ] && [ "$(stat -c %a "$P1")" = 600 ] && [[ $(basename "$P1") =~ ^[0-9a-f]{16}\.png$ ]]; pf file-no-tmp-left-name-mode $?
js "d['usage'] == {'in': 3980, 'out': 68, 'cached': 12, 'cache_read': 12, 'tool_usage': {'image_gen': {'input_tokens': 36, 'output_tokens': 515}}}"; pf usage-tool-usage-apart $?
gen empty-text draw; ok reply-pic-empty-text 0 "d['text'] == '' and len(d['media']) == 1"
gen notext draw; ok reply-pic-no-message 0 "d['text'] == '' and len(d['media']) == 1 and 'usage' not in d"
gen two draw; ok reply-two-pictures 0 "len(d['media']) == 2 and d['media'][0]['path'] != d['media'][1]['path'] and d['text'] == 'two'"
gen call draw; ok reply-calls 0 "d['calls'] == [{'id': 'call_abc', 'name': 'echo', 'args': {'text': 'hi'}}] and d['text'] == 'calling' and 'media' not in d"
# --- a picture not made, one that cannot be kept, an upstream that failed
gen nores-text draw; ok not-made-with-text 0 "d['text'].startswith('I tried\n[the picture was not made: image_generation_call status failed: ') and d['text'].endswith(']') and 
'blocked' in d['text'] and 'media' not in d"
gen nores-none draw; bad not-made-no-text-fails 1 'no words, no calls and no picture \(image_generation_call status failed'
gen url draw; ok url-not-made 0 "d['text'].startswith('see the link\n[the picture was not made: ') and 'URL' in d['text'] and 'media' not in d"
gen badb64 draw; bad bad-base64-fails 1 'picture 1 from the model is not base64'
gen notimg draw; bad not-a-picture-fails 1 'picture 1 from the model: it is not a png, jpeg, gif or webp picture'
gen refusal draw; ok refusal-text-and-line 0 "d['text'] == 'I cannot draw that\n[the picture was not made: the model refused]'"
gen incomplete draw; ok incomplete-with-picture 0 "d['text'] == 'partly\n[the reply is incomplete: {\"reason\": \"max_output_tokens\"}]' and len(d['media']) == 1"
gen incomplete-none draw; bad incomplete-nothing-fails 1 'no words, no calls and no picture \(status incomplete\)'
gen empty draw; bad empty-output-fails 1 'no words, no calls and no picture'
gen err200 draw; bad http200-error 1 'answered with an error \(HTTP 200\) \(type server_error, code overloaded\): boom from upstream'
gen failed draw; bad status-failed 1 'the model did not finish \(status failed\): .*it broke'
gen notreply draw; bad not-a-reply 1 'not a Responses reply: .*hello'
gen r429 draw; bad http429-with-wait 1 'says too fast \(HTTP 429\); it asks to wait 7 s before the next try'
gen r429b draw; bad http429-no-wait-guessed 1 'says too fast \(HTTP 429\): [{]'
gen r500 draw; bad http500 1 'HTTP 500 from '
gen ok draw --url http://127.0.0.1:1/x; [ "$RC" = 1 ] && printf '%s' "$OUT" | grep -Eq '^openai-image-gen: (cannot reach|no connection)'; pf unreachable-1 $?
out=$("$G" --model m < "$W/q-draw.json" 2>&1); [ $? = 2 ] && printf '%s' "$out" | grep -q 'no --url'; pf no-url-2 $?
# --- the files: older than an hour goes at every call (a leftover temporary name too), within the hour stays
touch -d '2 hours ago' "$MD/old.png" "$MD/.old.png.123.tmp"; touch -d '30 minutes ago' "$MD/recent.png"
gen call draw; [ ! -e "$MD/old.png" ] && [ ! -e "$MD/.old.png.123.tmp" ] && [ -e "$MD/recent.png" ] && [ -e "$P1" ]; pf files-old-deleted-recent-kept-nothing-drawn $?
# a folder that is not ours is not used (1, nothing sent); a picture that cannot be written is 1, with no half file
SAVE=$TMPDIR; export TMPDIR=$W/tmp2; mkdir -p "$TMPDIR"; mkdir -m 755 "$TMPDIR/aos-openai-media-$UID_"; n=$(sent)
gen ok draw; bad folder-mode-not-ours 1 'the picture folder .* is not ours'; [ "$(sent)" = "$n" ]; pf folder-not-ours-nothing-sent $?
rm -rf "$TMPDIR/aos-openai-media-$UID_"; mkdir "$TMPDIR/real"; ln -s "$TMPDIR/real" "$TMPDIR/aos-openai-media-$UID_"
gen ok draw; bad folder-link-not-ours 1 'the picture folder .* is not ours'
export TMPDIR=$W/tmp3; mkdir -p "$TMPDIR"; sha=$(python3 -c "import hashlib; print(hashlib.sha256(open('$W/p.png','rb').read()).hexdigest()[:16])")
mkdir -m 700 "$TMPDIR/aos-openai-media-$UID_"; mkdir "$TMPDIR/aos-openai-media-$UID_/$sha.png"
gen one draw; bad cannot-write-fails 1 'picture 1 from the model: cannot write the picture to '; ! ls -A "$TMPDIR/aos-openai-media-$UID_" | grep -q tmp; pf cannot-write-no-tmp-left $?
export TMPDIR=$SAVE

# --- openai-image: no assistant image -> the body as before; with them -> the next user message; openai-text: refused (2)
echo '{"choices":[{"message":{"content":"fine"}}]}' > "$W/d/resp/chat.json"
chat openai-image golden --effort low --temperature 0.5 --max-tokens 99; [ "$RC" = 0 ] && cmp -s "$W/gold.json" "$W/d/last.body"; pf image-body-same-as-before $?
chat openai-image pics
bj "m[1] == {'role':'assistant','content':'done'} and m[2]['content'][0] == {'type':'text','text':N} and [p['type'] for p in m[2]['content']] == ['text','image_url','image_url'] and 
m[2]['content'][1]['image_url']['url'].startswith('data:image/png;base64,') and m[3] == {'role':'user','content':'make it red'}"; pf image-assistant-images-next-user $?
chat openai-image picscall
bj "[x['role'] for x in m] == ['user','assistant','tool','user','user'] and m[1]['tool_calls'][0]['id'] == 'c1' and m[3]['content'][0]['text'] == N"; pf image-assistant-images-after-tool-result $?
chat openai-image picsonly; bj "[x['role'] for x in m] == ['user','assistant','user','user'] and m[1]['content'] == ''"; pf image-assistant-only-images $?
n=$(sent); chat openai-image badpic; [ "$RC" = 2 ] && printf '%s' "$OUT" | grep -q 'message 2: image 1 cannot be read' && [ "$(sent)" = "$n" ]; pf image-bad-assistant-image-2 $?
n=$(sent); chat openai-text pics; [ "$RC" = 2 ] && printf '%s' "$OUT" | grep -q 'history message 1, history message 2 carry images' && [ "$(sent)" = "$n" ]; pf text-assistant-images-2 $?

# --- fake-llm: drawpic [N], badpic, sumpic: finished files in aos-fake-media-<uid>
fk() { printf '%s' "$1" | "$F"; }
o=$(fk '{"history":[{"role":"user","text":"hello drawpic"}]}'); printf '%s' "$o" | python3 -c "
import json,sys,os; d=json.load(sys.stdin); m=d['media']
sys.exit(0 if d['text'].startswith('echo: hello') and len(m)==1 and m[0]['mime']=='image/png' and m[0]['path'].startswith('$FD/')\
 and os.path.getsize(m[0]['path'])==m[0]['bytes'] and open(m[0]['path'],'rb').read(8)==b'\x89PNG\r\n\x1a\n' else 1)"; pf fake-drawpic-one $?
fk '{"history":[{"role":"user","text":"drawpic 3"}]}' | python3 -c "import json,sys; sys.exit(0 if len({x['path'] for x in json.load(sys.stdin)['media']}) == 3 else 1)"; pf fake-drawpic-three $?
fk '{"history":[{"role":"user","text":"hello"}]}' | python3 -c "import json,sys; sys.exit(0 if 'media' not in json.load(sys.stdin) else 1)"; pf fake-no-media-by-default $?
bp=$(fk '{"history":[{"role":"user","text":"badpic"}]}' | python3 -c "import json,sys; print(json.load(sys.stdin)['media'][0]['path'])")
[ -f "$bp" ] && ! head -c 4 "$bp" | grep -q PNG && ! ls -A "$FD" | grep -q tmp; pf fake-badpic-not-a-picture $?
fk '{"history":[{"role":"user","text":"hi"},{"role":"assistant","text":"x"},{"role":"user","text":"Write a summary of the conversation above sumpic"}]}' | python3 -c "
import json,sys; d=json.load(sys.stdin); sys.exit(0 if d['text'].startswith('summary of') and len(d['media'])==1 else 1)"; pf fake-sumpic $?
touch -d '2 hours ago' "$FD/old.png"; fk '{"history":[{"role":"user","text":"drawpic"}]}' >/dev/null; [ ! -e "$FD/old.png" ]; pf fake-old-files-deleted $?
fk '{"history":[{"role":"user","text":"a"},{"role":"assistant","text":"a","media":[{"type":"image","mime":"image/png",'\
'"path":"'"$W"'/p.png"}]},{"role":"user","text":"b"}]}' | grep -q '\[image image/png [0-9]*B\]'; pf fake-sees-assistant-image $?

# --- the llm kernel: media_out recorded and shown; the reply's media passed back as it is; only media_out: images in history refused
if ! out=$(aos-boot "$W/r" 2>&1); then fail=$((fail+1)); echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; finish; exit; fi
R=$W/r; K=$(aos req "$R" kernel exec "$H/src/fsm-text") && P=$R/kernel/procs/$K
for i in $(seq 100); do aos req "$P" agent status >/dev/null 2>&1 && break; sleep 0.1; done
mkdir -p "$P/llm"
cat > "$P/llm/conf.json" <<EOC
{"models":[
 {"name":"draw","about":"draws","media":["image"],"media_out":["image"],"llm":["$G","--url","$URL/ok","--model","m"]},
 {"name":"fakedraw","about":"fake draws","media":["image"],"media_out":["image"],"llm":["$F"]},
 {"name":"outonly","about":"gives only","media_out":["image"],"llm":["$F"]},
 {"name":"see","about":"sees","media":["image"],"llm":["$F"]},
 {"name":"plain","about":"text","llm":["$F"]},
 {"name":"direct","openai":{"url":"$URL/chat","model":"m"},"media_out":["image"]},
 {"name":"odd","llm":["$F"],"media_out":["audio"]}
]}
EOC
aos req "$P" ext add llm >/dev/null 2>&1
for i in $(seq 100); do aos req "$P" llm status >/dev/null 2>&1 && break; sleep 0.1; done
mo=$(aos req "$P" llm models 2>&1)
want=$(printf 'draw\timage\timage\tdraws\nfakedraw\timage\timage\tfake draws\noutonly\t-\timage\tgives only\nsee\timage\t-\tsees\nplain\t-\t-\ttext')
[ "$mo" = "$want" ]; pf kernel-models-columns-and-bad-entries-left-out $? "$mo"
mj=$(aos req "$P" llm models -j 2>&1 | head -1); [ "$mj" = '{"name": "draw", "media": ["image"], "media_out": ["image"], "about": "draws"}' ]; pf kernel-models-json $? "$mj"
call() { OUT=$(printf '%s' "$2" | aos req "$P" llm call --model "$1" --from p-imagegen 2>&1); RC=$?; ERR=; }   # call MODEL REQ-JSON -> OUT RC
call draw '{"history":[{"role":"user","text":"draw"}],"round":[{"role":"user","text":"draw"}]}'
ok kernel-call-media-as-it-is 0 "d['text'] == 'ok' and len(d['media']) == 1 and d['media'][0]['path'].startswith('$MD/') and open(d['media'][0]['path'], 'rb').read(4) == b'\x89PNG'"
call fakedraw '{"history":[{"role":"user","text":"drawpic 2"}]}'
ok kernel-fake-drawpic 0 "len(d['media']) == 2 and d['media'][0]['path'].startswith('$FD/') and d['text'] == 'echo: drawpic 2'"
AH='{"role":"assistant","text":"a","media":[{"type":"image","mime":"image/png","path":"'"$W"'/p.png"}]}'
call fakedraw '{"history":[{"role":"user","text":"a"},'"$AH"',{"role":"user","text":"b"}]}'; ok kernel-assistant-image-reaches-it 0 "'[image image/png' in d['text']"
call outonly '{"history":[{"role":"user","text":"a"},'"$AH"',{"role":"user","text":"b"}]}'
[ "$RC" = 2 ] && printf '%s' "$OUT" | grep -q 'does not accept images (history message 2)'; pf kernel-only-media-out-refuses-history-images $? "rc=$RC $OUT"
finish
