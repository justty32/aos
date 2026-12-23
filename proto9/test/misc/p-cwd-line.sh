#!/usr/bin/env bash
# p-cwd-line.sh: --tell-cwd of the direct llms on a running agent: the system text the upstream gets, with the flag and without.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init cwd-line "$1" "$2"
rm -rf "$W"; mkdir -p "$W/one" "$W/two"
R=$W/r SPID=
trap '[ -n "$SPID" ] && kill $SPID 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
cat > "$W/srv.py" <<'EOS'
import http.server, json, sys
class H(http.server.BaseHTTPRequestHandler):      # answers every call with the system text it got
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['content-length'])))
        r = json.dumps({'choices': [{'message': {'content': b['messages'][0]['content']}}]}).encode()
        self.send_response(200); self.send_header('content-length', str(len(r))); self.end_headers(); self.wfile.write(r)
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
open(sys.argv[1], 'w').write(str(s.server_address[1]))
s.serve_forever()
EOS
python3 "$W/srv.py" "$W/port" & SPID=$!
for i in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
URL=http://127.0.0.1:$(cat "$W/port")/v1/chat/completions
aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R"); X=$R/kernel/procs/c
aos req "$R" kernel exec --name c --cwd "$W/one" "$H/src/fsm-text" >/dev/null 2>&1
for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
echo 'be brief' | aos req "$X" agent system set
llm() { aos req "$X" agent llm set "$H/lib/llm/openai-text" --url "$URL" --model m "$@" >/dev/null; }
line() { echo "Your work folder is $1. Give tools file names relative to it, for example \"todo.md\", with no leading / or \$."; }
sent() { timeout 20 aos req "$X" agent ask -t 15 hello; }
llm; t off-by-itself 0 'be brief' '' sent
llm --tell-cwd; t names-the-cwd 0 $'be brief\n'"$(line "$W/one")" '' sent
aos req "$X" cwd set "$W/two"
t follows-cwd-set 0 $'be brief\n'"$(line "$W/two")" '' sent
t not-stored 0 'be brief' '' aos req "$X" agent system
for n in $(aos req "$X" agent tools ls | cut -f1); do aos req "$X" agent tools rm "$n"; done
t no-tool-no-line 0 'be brief' '' sent
finish
