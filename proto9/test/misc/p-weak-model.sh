#!/usr/bin/env bash
# p-weak-model.sh: the llm for a weak model on a scripted upstream: what it does by itself, what it offers the model at each step, and what it never does.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init weak-model "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r SPID=
trap '[ -n "$SPID" ] && kill $SPID 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
# the upstream: "kind" is asked for -> the file kind; else one line of the file say ({"tool", "args"}) is used up, or the first tool on offer
# with "x" in every free field. log: a line a call, "judge", "plain" or the tools on offer (write_file:<the names it may write>).
cat > "$W/srv.py" <<'EOS'
import http.server, json, os, sys
W = sys.argv[1]
def fill(s):
    return s['const'] if 'const' in s else s['enum'][0] if 'enum' in s else {k: fill(v) for k, v in s['properties'].items()} if 'properties' in s else 'x'
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['content-length'])))
        f = (b.get('response_format') or {}).get('json_schema')
        if not f: line, ans = 'plain', 'a summary'
        elif f['name'] == 'kind': line, ans = 'judge', json.dumps({'kind': open(W + '/kind').read().strip()})
        else:
            on = {s['properties']['tool']['const']: s for s in f['schema']['anyOf']}
            paths = lambda s: ','.join(s['properties']['args']['properties']['path'].get('enum', ['*']))
            line = ' '.join(t + (':' + paths(s) if t == 'write_file' else '') for t, s in on.items())
            q = open(W + '/say').read().splitlines() if os.path.exists(W + '/say') else []
            if q: open(W + '/say', 'w').write('\n'.join(q[1:]))
            ans = q[0] if q and q[0] else json.dumps(fill(list(on.values())[0]))
        open(W + '/log', 'a').write(line + '\n')
        r = json.dumps({'choices': [{'message': {'content': ans}}], 'usage': {'prompt_tokens': 10, 'completion_tokens': 2}}).encode()
        self.send_response(200); self.send_header('content-length', str(len(r))); self.end_headers(); self.wfile.write(r)
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
open(W + '/port', 'w').write(str(s.server_address[1]))
s.serve_forever()
EOS
python3 "$W/srv.py" "$W" & SPID=$!
for i in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
URL=http://127.0.0.1:$(cat "$W/port")/v1/chat/completions; LLM=$H/lib/llm/openai-step
aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R"); X=$R/kernel/procs/s; A=$R/kernel/procs/ann
for n in s ann; do
  aos req "$R" kernel exec --name $n --cwd "$W/work" "$H/src/fsm-text" >/dev/null 2>&1
  for i in $(seq 100); do aos req "$R/kernel/procs/$n" agent status >/dev/null 2>&1 && break; sleep 0.1; done
done
aos req "$A" agent hook new_mail rm mail_notify; aos req "$X" agent llm set "$LLM" --url "$URL" --model m >/dev/null
fresh() { aos req "$X" agent clear; rm -f "$W/log" "$W/say" "$W/work"/*; for f in "$@"; do printf '%s' "${f#*=}" >"$W/work/${f%%=*}"; done; }
ask() { timeout 30 aos req "$X" agent ask -t 25 -- "$1"; }
offered() { paste -sd'|' "$W/log" 2>/dev/null; }
said() { local a; a=$(ask "$1"); echo "${a%%[.,] *} / $(calls) / $(offered) / $(xargs <"$W/work/$2")"; }      # said WORDS FILE: the answer's start, what was called, what was offered, the file after
calls() { aos req "$X" agent history ls -a -j | grep -o '"calls": \[{"id": "[^"]*", "name": "[a-z_]*"' | sed 's/.*"name": "\(.*\)"/\1/' | paste -sd' '; }

fresh note.txt=blue; echo '{"tool":"finish","args":{"text":"It is blue."}}' >"$W/say"
t reads-the-named-file 0 'It is blue.' '' ask 'What is in note.txt?'
t then-only-an-answer 0 'read_file / finish' '' eval 'echo "$(calls) / $(offered)"'
fresh note.txt=blue
t writes-the-named-file 0 'x / read_file write_file / write_file:out.txt|finish / x' '' said 'Read note.txt and write the color into out.txt.' out.txt
fresh note.txt=blue; echo '{"tool":"write_file","args":{"path":"note.txt","content":"gone"}}' >"$W/say"      # an upstream that keeps to no schema
t off-the-offer-is-a-failure 0 'read_file / blue' '' eval 'ask "Copy note.txt to out.txt." >/dev/null; echo "$(calls) / $(cat "$W/work/note.txt")"; aos req "$X" agent ctl cancel >/dev/null'
fresh list.txt=one
t question-changes-nothing 0 'x / read_file / finish / one' '' said 'What did we add to list.txt last week?' list.txt
fresh list.txt=one; echo '{"tool":"write_file","args":{"path":"list.txt","content":"one\ntwo"}}' >"$W/say"
t adds-only-the-new-line 0 'one two' '' eval 'ask "Please add two to list.txt." >/dev/null; xargs <"$W/work/list.txt"'
fresh list.txt=one; echo '{"tool":"write_file","args":{"path":"list.txt","content":"the new text"}}' >"$W/say"
t adds-no-words-of-its-own 0 'Not done: the text to add to list.txt was there already or held words nobody gave / read_file / write_file:list.txt / one' '' said 'Please add two to list.txt.' list.txt
fresh 'conf.json={
  "a": 1,
  "b": 2
}
'
echo '{"tool":"change_line","args":{"line":"\"a\": 1,","to":"\"a\": 5"}}' >"$W/say"
t changes-one-line 0 'x / read_file write_file / change_line|finish / { a: 5, b: 2 }' '' said 'Change a to 5 in conf.json.' conf.json
t keeps-the-rest 0 $'{\n  "a": 5,\n  "b": 2\n}' '' cat "$W/work/conf.json"
fresh conf.txt=port=80; echo '{"tool":"change_line","args":{"line":"port=80","to":"port=99"}}' >"$W/say"
t invents-nothing 0 'Not done: the change to conf.txt would have held words nobody gave / read_file / change_line / port=80' '' said 'Set the port to 8080 in conf.txt.' conf.txt
fresh old.txt=one
t says-it-cannot 0 'Not done: no tool of mine deletes / read_file /  / one' '' said 'Please delete old.txt.' old.txt
fresh; echo '{"tool":"fin' >"$W/say"
t half-a-step-is-a-failure 0 'the model gave no whole step' '' eval 'ask hello | grep -o "the model gave no whole step"; aos req "$X" agent ctl cancel'

letter() {   # letter TEXT...: from ann, one a word; waits until s is idle again after opening the last
  local n=0 c; for c in "$@"; do echo "$c" | aos req "$A" agent mail send --to "$X" title >/dev/null; done
  for i in $(seq 150); do
    c=$(calls); [ "$(grep -o mail_show <<<"$c" | wc -l)" = $# ] && aos req "$X" agent status | grep -q ^idle && return; sleep 0.1
  done
}
got() { aos req "$A" agent mail ls -a | grep -c "	in	"; }
empty() { local n; for n in "$X" "$A"; do aos req "$n" agent mail ls -a | cut -f1 | while read -r i; do aos req "$n" agent mail rm "$i" </dev/null; done; done; }
fresh; letter 'Which day suits you? Please write back.'
t answers-a-letter 0 'mail_show mail_send / mail_send / 1' '' eval 'echo "$(calls) / $(offered) / $(got)"'
t answer-has-title 0 1 '' eval 'aos req "$A" agent mail ls -a | grep -c "Re: title"'
empty; fresh; letter 'Kim is away on Friday. No reply is needed.'
t no-answer-by-code 0 'mail_show /  / 0' '' eval 'echo "$(calls) / $(offered) / $(got)"'
empty; fresh; echo news >"$W/kind"; letter 'The disk was swapped at noon.'
t model-judges-news 0 'mail_show / judge / 0' '' eval 'echo "$(calls) / $(offered) / $(got)"'
empty; fresh; echo ask >"$W/kind"; letter 'The disk list is wrong, fix it.'
t model-judges-ask 0 'mail_show mail_send / judge|mail_send / 1' '' eval 'echo "$(calls | cut -d" " -f1,2) / $(offered | cut -d"|" -f1,2) / $(got)"'
empty; fresh conf.txt=port=80; echo ask >"$W/kind"; letter 'In conf.txt the port is set to 8080 now.'
t only-judged-changes-nothing 0 'judge|judge|mail_send / port=80' '' eval 'echo "$(offered | cut -d"|" -f1-3) / $(cat "$W/work/conf.txt")"'
empty

# a goal: made, marked done by code; a check that says no sends it back to write the file again
cat >"$W/check" <<'SH'; chmod +x "$W/check"
#!/bin/sh
grep -q good a.txt || { echo "a.txt does not say good"; exit 1; }
SH
fresh; printf '%s\n' '{"tool":"write_file","args":{"path":"a.txt","content":"bad"}}' '{"tool":"write_file","args":{"path":"a.txt","content":"good"}}' >"$W/say"
aos req "$X" agent goal set --check "$W/check" 'Put the word good into a.txt.' </dev/null
t goal-with-check 0 'write_file goal_done write_file goal_done / good / status: done' '' \
  eval 'ask "Please start on your goal now." >/dev/null; echo "$(calls) / $(cat "$W/work/a.txt") / $(aos req "$X" agent goal | head -1)"'
aos req "$X" agent goal clear

goal_on() { aos req "$X" agent goal set -- "$1" </dev/null; ask "Please start on your goal now." >/dev/null; echo "$(calls) / $(aos req "$X" agent goal | head -1)"; }
fresh app.txt=dark=no
t goal-to-read-is-done 0 'read_file goal_done / status: done' '' goal_on 'Read app.txt.'
aos req "$X" agent goal clear; fresh app.txt=dark=no      # the last one on this agent: its reminder may still come
t goal-not-understood-stays-open 0 'read_file / status: active' '' goal_on 'Get dark mode switched on: dark in app.txt has to be yes.'
REQ='{"system":"s","history":[{"role":"user","text":"hi"}],"tools":[]}'
rm -f "$W/log"
t no-tools-is-a-plain-call 0 '{"text": "a summary", "usage": {"in": 10, "out": 2}} plain' '' eval 'echo "$(echo "$REQ" | "$LLM" --url "$URL" --model m) $(offered)"'
t needs-a-url 2 1 '' eval 'echo "$REQ" | "$LLM" --model m | grep -c "^${LLM##*/}: no --url given"; exit_=${PIPESTATUS[1]}; (exit $exit_)'
finish
