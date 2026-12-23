#!/usr/bin/env bash
# p-llm.sh: a broken HTTP 200 reply, malformed `tools`, or missing `text` gives the documented error from openai-text and the llm kernel (ledger line, no traceback);
# openai-text's --response-format and --tool-choice.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
SPID=
trap '[ -n "$SPID" ] && kill $SPID 2>/dev/null; aos-shutdown "$W/r" >/dev/null 2>&1' EXIT
cat > "$W/srv.py" <<'EOS'
import http.server, sys, json
BODIES = {
    'notjson': b'<html>oops</html>', 'array': b'[1,2]', 'nomsg': b'{"choices":[{}]}', 'nullmsg': b'{"choices":[{"message":null}]}',
    'strmsg': b'{"choices":[{"message":"hi"}]}', 'content': b'{"choices":[{"message":{"content":5}}]}',
    'argsnum': b'{"choices":[{"message":{"content":"","tool_calls":[{"id":"a","function":{"name":"x","arguments":7}}]}}]}',
    'callstr': b'{"choices":[{"message":{"content":"","tool_calls":["x"]}}]}',
    'good': b'{"choices":[{"message":{"content":"ok"}}]}',
}
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        got = self.rfile.read(int(self.headers.get('content-length') or 0))
        if self.path == '/echo':      # the answer: what the body asked for besides the messages
            got = {k: v for k, v in json.loads(got).items() if k in ('response_format', 'tool_choice')}
            b = json.dumps({'choices': [{'message': {'content': json.dumps(got, sort_keys=True)}}]}).encode()
        else:
            b = BODIES[self.path.strip('/')]
        self.send_response(200); self.send_header('content-length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
open(sys.argv[1], 'w').write(str(s.server_address[1]))
s.serve_forever()
EOS
python3 "$W/srv.py" "$W/port" & SPID=$!
for i in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
URL=http://127.0.0.1:$(cat "$W/port")
REQ='{"history":[{"role":"user","text":"hi"}]}'
TEXTLESS='{"history":[{"role":"user","content":"hi"}]}'
direct() {   # direct NAME WANT-RC WANT-OUT-REGEX [stdin]: stdout must be a one-line error, stderr empty
  local o e rc; o=$(printf '%s' "${4:-$REQ}" | "$H/lib/llm/openai-text" --url "$URL/$1" --model m 2>"$W/err"); rc=$?; e=$(cat "$W/err")
  if [ "$rc" = "$2" ] && printf '%s' "$o" | grep -Eq "$3" && [ -z "$e" ]; then pass=$((pass+1)); echo "PASS direct-$1"
  else fail=$((fail+1)); echo "FAIL direct-$1"; printf '  rc=%s out=%s err=%s\n' "$rc" "$o" "$(echo "$e" | tail -2)"; fi
}
for b in notjson array nomsg nullmsg strmsg content argsnum callstr; do direct $b 1 '^openai-text: .*not a chat completions reply'; done
direct good 0 '"text": "ok"'
direct good 2 '^openai-text: .*tools' '{"history":[],"tools":["x"]}'
direct good 2 '^openai-text: .*tools' '{"history":[],"tools":"abc"}'
direct good 2 'has no "text"' "$TEXTLESS"

# --response-format and --tool-choice reach the upstream as they are; a wrong one is 2 and nothing is sent (the server would answer)
echo '{"type":"json_object"}' >"$W/fmt"; echo '[1]' >"$W/fmt-list"
TOOLED='{"history":[{"role":"user","text":"hi"}],"tools":[{"name":"now","description":"d"}]}'
flags() {   # flags NAME WANT-RC WANT-OUT STDIN FLAG...: want is a fixed string in stdout
  local name=$1 rc=$2 want=$3 in=$4 o r; shift 4
  o=$(printf '%s' "$in" | "$H/lib/llm/openai-text" --url "$URL/echo" --model m "$@" 2>&1); r=$?
  if [ "$r" = "$rc" ] && printf '%s' "$o" | grep -Fq -- "$want"; then pass=$((pass+1)); echo "PASS flags-$name"
  else fail=$((fail+1)); echo "FAIL flags-$name"; printf '  rc=%s out=%s\n' "$r" "$o"; fi
}
flags none 0 '"text": "{}"' "$TOOLED"
flags format 0 '{\"response_format\": {\"type\": \"json_object\"}}' "$REQ" --response-format "$W/fmt"
flags format-missing 2 'cannot be read as JSON' "$REQ" --response-format "$W/none"
flags format-not-object 2 'does not hold a JSON object' "$REQ" --response-format "$W/fmt-list"
flags choice 0 '{\"tool_choice\": \"required\"}' "$TOOLED" --tool-choice required
flags choice-name 0 '\"function\": {\"name\": \"now\"}' "$TOOLED" --tool-choice now
flags choice-unknown 2 'not "other"; nothing was sent' "$TOOLED" --tool-choice other
flags choice-no-tools 0 '"text": "{}"' "$REQ" --tool-choice required
o=$("$H/lib/llm/openai-image-gen" --url "$URL/echo" --model m --tool-choice none </dev/null 2>&1); rc=$?
if [ "$rc" = 2 ] && printf '%s' "$o" | grep -Fq -- '--tool-choice'; then pass=$((pass+1)); echo "PASS flags-not-for-image-gen"
else fail=$((fail+1)); echo "FAIL flags-not-for-image-gen"; printf '  rc=%s out=%s\n' "$rc" "$o"; fi

# the kernel: a model on the fake upstream; the call fails with exit 1, a ledger line is written, no internal error
if ! out=$(aos-boot "$W/r" 2>&1); then fail=$((fail+1)); echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; finish; exit; fi
R=$W/r
K=$(aos req "$R" kernel exec "$H/src/fsm-text") && P=$R/kernel/procs/$K
for i in $(seq 100); do aos req "$P" agent status >/dev/null 2>&1 && break; sleep 0.1; done
mkdir -p "$P/llm"
models=
for b in nullmsg strmsg argsnum notjson; do models="$models{\"name\":\"$b\",\"openai\":{\"url\":\"$URL/$b\",\"model\":\"m\"}},"; done
printf '{"models":[%s{"name":"good","openai":{"url":"%s/good","model":"m"}}]}' "$models" "$URL" > "$P/llm/conf.json"
aos req "$P" ext add llm >/dev/null 2>&1
for i in $(seq 100); do aos req "$P" llm status >/dev/null 2>&1 && break; sleep 0.1; done
for b in nullmsg strmsg argsnum notjson; do
  o=$(printf '%s' "$REQ" | aos req "$P" llm call --model $b --from p-llm 2>&1); rc=$?
  n=$(cat "$P"/llm/ledger/* 2>/dev/null | grep -c "\"$b\"")
  if [ "$rc" = 1 ] && printf '%s' "$o" | grep -q "^llm kernel .*: model \"$b\" failed: not a chat completions reply" \
     && ! printf '%s' "$o" | grep -q 'internal error' && [ "$n" -ge 1 ]; then pass=$((pass+1)); echo "PASS kernel-$b"
  else fail=$((fail+1)); echo "FAIL kernel-$b"; printf '  rc=%s ledger=%s out=%s\n' "$rc" "$n" "$o"; fi
done
o=$(printf '%s' "$TEXTLESS" | aos req "$P" llm call --model good --from p-llm); rc=$?
if [ "$rc" = 2 ] && printf '%s' "$o" | grep -Fq 'has no "text"'; then pass=$((pass+1)); echo "PASS kernel-textless"
else fail=$((fail+1)); echo "FAIL kernel-textless"; printf '  rc=%s out=%s\n' "$rc" "$o"; fi
finish
