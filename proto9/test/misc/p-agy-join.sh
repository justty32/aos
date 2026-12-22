#!/usr/bin/env bash
# p-agy-join.sh checks which agy turns accept joined prompts and how their replies and usage are combined.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init agy-join "$1" "$2"
LLM=$H/lib/agent/eca/eca-llm
STUB=$W/stub/agy
ROUND='{"round":[{"id":"m1","text":"work"}]}'
SLASH='{"round":[{"id":"m1","text":"/x"}]}'
NO_ROUND='{"history":[{"role":"user","text":"work"}]}'

chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s\n' "$3" | grep -Eq -- "$2"; then
    pass=$((pass+1)); printf 'PASS %s\n' "$1"
  else
    fail=$((fail+1)); printf 'FAIL %s\n  | want /%s/, got: %s\n' "$1" "$2" "$3"
  fi
}
setup_failed() { fail=$((fail+1)); printf 'FAIL %s\n' "$1"; finish; exit 1; }
rm -rf "$W"; mkdir -p "$W/stub" "$W/root/eca" || setup_failed setup-folders
cat > "$STUB" <<'PY' || setup_failed write-stub
#!/usr/bin/env python3
# This ACP stub lets the test offer a second prompt before answering the first.
import json
import os
from pathlib import Path
import select
import sys

WORK = Path(os.environ['AGY_STUB_DIR'])
# Read without lookahead so select sees the next request on the pipe.
INPUT = sys.stdin.buffer.raw


def read():
    line = INPUT.readline()
    if not line:
        return None
    with (WORK / 'agy.log').open('ab') as log:
        log.write(line)
    return json.loads(line)


def send(**message):
    print(json.dumps(dict(message, jsonrpc='2.0')), flush=True)


def answer(req, result):
    send(id=req['id'], result=result)


def chunk(req, text):
    update = {'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': text}}
    send(method='session/update', params={'sessionId': req['params']['sessionId'], 'update': update})


def end(req, tokens_in, tokens_out):
    answer(req, {'stopReason': 'end_turn', 'usage': {'inputTokens': tokens_in, 'outputTokens': tokens_out}})


def main(argv):
    if argv != ['acp']:
        sys.exit('expected agy acp')
    results = {'initialize': {'protocolVersion': 1}, 'session/new': {'sessionId': 's1'}, 'session/resume': {}, 'session/set_model': {}}
    while (req := read()) is not None:
        method = req['method']
        if method != 'session/prompt':
            answer(req, results[method])
            continue
        chunk(req, 'A1.')
        (WORK / 'in-turn').touch()
        second = read() if select.select([INPUT], [], [], 5)[0] else None
        if second is not None and second['method'] != 'session/prompt':
            sys.exit('expected a second session/prompt')
        end(req, 10, 1)
        if second is not None:
            chunk(second, ' B1.')
            end(second, 20, 2)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
PY
chmod +x "$STUB" || setup_failed chmod-stub

run() (
  cd "$1" || exit 1
  if [ "$3" = rootless ]; then unset AOS_AGENT_SELF; else export AOS_AGENT_SELF="$1/root"; fi
  export AGY_STUB_DIR="$1"
  exec timeout 20s "$LLM" agy --bin "$STUB" <<< "$2" > reply.json 2> stderr
)
exists() { if [ -e "$1" ]; then echo yes; else echo no; fi; }
reply_field() {
  python3 -I -c 'import json, sys; print(json.load(sys.stdin).get(sys.argv[1], ""))' "$2" < "$1/reply.json" 2>/dev/null
}
prompt_count() { grep -c '"method": "session/prompt"' "$1/agy.log" 2>/dev/null; }

run "$W" "$ROUND" rooted & bg=$!
for ((i=0; i<100; i++)); do [ -e "$W/in-turn" ] && break; sleep 0.1; done
D=$W/root/eca/interject
chk join-in-turn '^yes$' "$(exists "$W/in-turn")"
chk join-door '^yes$' "$(exists "$D")"
if [ -d "$D" ]; then
  printf '%s\n' '{"text":"also BANANA","from":"tester"}' > "$D/.m7.tmp" && mv "$D/.m7.tmp" "$D/m7.json"
fi
wait "$bg"; chk join-exit '^0$' "$?"
chk join-taken '^yes$' "$(exists "$D/m7.taken")"
chk join-closed '^yes$' "$(exists "$D/closed")"
chk join-prompt-count '^2$' "$(prompt_count "$W")"
chk join-second-prompt '"sessionId": "s1".*also BANANA' "$(grep '"method": "session/prompt"' "$W/agy.log" | sed -n 2p)"
chk join-reply 'A1\..*B1\.' "$(reply_field "$W" text)"
usage=$(reply_field "$W" usage)
chk join-usage-in "'in': 30[,}]" "$usage"
chk join-usage-out "'out': 3[,}]" "$usage"

for case_name in no-offer slash no-round rootless; do
  DIR=$W/$case_name; req=$ROUND; mode=rooted; closed=no
  mkdir -p "$DIR/root/eca" || setup_failed "$case_name-folders"
  case $case_name in no-offer) closed=yes;; slash) req=$SLASH;; no-round) req=$NO_ROUND;; rootless) mode=rootless;; esac
  run "$DIR" "$req" "$mode"; chk "$case_name-exit" '^0$' "$?"
  chk "$case_name-one-prompt" '^1$' "$(prompt_count "$DIR")"
  chk "$case_name-reply" '^A1\.$' "$(reply_field "$DIR" text)"
  if [ "$closed" = yes ]; then
    chk no-offer-closed '^yes$' "$(exists "$DIR/root/eca/interject/closed")"
  else
    chk "$case_name-no-door" '^$' "$(find "$DIR" -name interject -print)"
  fi
done
finish
