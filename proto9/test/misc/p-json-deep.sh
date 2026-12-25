#!/usr/bin/env bash
# p-json-deep.sh: JSON from outside nested over 100 levels is refused in one English line, exactly 100 is taken, and nothing the agent keeps breaks.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init json-deep "$1" "$2"
rm -rf "$W"; mkdir -p "$W/ok" "$W/dt100/dt" "$W/dt101/dt" "$W/dt2000/dt"
R=$W/r
trap 'if [ -d "$R" ]; then timeout 20 aos-shutdown "$R" >/dev/null 2>&1; fi; rm -rf "$W"' EXIT
SAY='nested more than 100 deep'

bad() { fail=$((fail+1)); echo "FAIL $1"; finish; exit 1; }
# run CMD...: $rc, and stdout+stderr in $W/out
run() { "$@" >"$W/out" 2>&1; rc=$?; }
# ok NAME CONDITION...: PASS when the condition holds; else FAIL with the last rc and the start of the last output
ok() {
  local name=$1; shift
  if "$@"; then pass=$((pass+1)); echo "PASS $name"
  else fail=$((fail+1)); echo "FAIL $name"; printf '  | rc=%s\n' "$rc"; head -n 4 "$W/out" | cut -c1-180 | sed 's/^/  | /'; fi
}
has() { grep -qF -- "$1" "$W/out"; }
said() { [ "$rc" = 0 ] && has "$1"; }                  # exit 0 and the words
refused() { [ "$rc" != 0 ] && has "$SAY" && { [ -z "$1" ] || has "$1"; }; }
q() { timeout 20 aos req "$@"; }
# deep N HEAD TAIL: HEAD, N "[", N "]", TAIL
deep() { python3 -I -c 'import sys; n=int(sys.argv[1]); print(sys.argv[2] + "["*n + "]"*n + sys.argv[3])' "$@"; }
waitfor() { local i; for ((i=0; i<100; i++)); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done; return 1; }
# start SRC: a new agent from SRC with the fake llm; sets k (id) and X (root)
start() {
  k=$(q "$R" kernel exec --log log "$1") || bad "kernel-exec $1"
  X=$R/kernel/procs/$k
  waitfor q "$X" agent status || bad "agent-status $1"
  q "$X" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null || bad llm-set
}

echo '{"name":"ok","description":"d","inputSchema":{"type":"object"}}' > "$W/ok/tooldef.json"
printf '#!/bin/sh\ncat | wc -c\n' > "$W/ok/.exec"; chmod +x "$W/ok/.exec"
# tooldef N deep in all: the object and inputSchema are 2 of the levels
for n in 100 101 2000; do
  deep $((n-2)) '{"name":"dt","description":"d","inputSchema":{"type":"object","x":' '}}' > "$W/dt$n/dt/tooldef.json"
  cp "$W/ok/.exec" "$W/dt$n/dt/.exec"
done
A100=$(deep 99 '{"a":' '}'); A101=$(deep 100 '{"a":' '}'); A2000=$(deep 1999 '{"a":' '}')

timeout 20 aos-boot "$R" >/dev/null 2>&1 || bad boot
R=$(realpath "$R") || bad root

# 1. tool args from the model
start "$H/src/fsm-text"
q "$X" agent tools add --name ok "$W/ok" >/dev/null || bad add-ok
run q "$X" agent ask "use ok $A100"; ok model-args-100 said 'tool results'
run q "$X" agent ask "use ok $A2000"; ok model-args-2000-refused refused 'llm reply is nested more than 100 deep'
run q "$X" agent history ls -a -j; ok model-history-after [ "$rc" = 0 ]
q "$X" agent ctl cancel >/dev/null 2>&1      # takes the stalled round away
run q "$X" agent ask hello; ok model-ask-after said 'echo: hello'

# 2. tools call
start "$H/src/fsm-text"
q "$X" agent tools add --name ok "$W/ok" >/dev/null || bad add-ok-2
printf '%s' "$A100" > "$W/a100"; printf '%s' "$A101" > "$W/a101"; printf '%s' "$A2000" > "$W/a2000"
run q "$X" agent tools call ok < "$W/a100"; ok call-100 [ "$rc" = 0 ]
run q "$X" agent tools call ok < "$W/a101"; ok call-101-refused refused 'did not run'
run q "$X" agent tools call ok < "$W/a2000"; ok call-2000-refused refused 'did not run'

# 3. tooldef.json
for n in 101 2000; do
  run q "$X" agent tools add --name dt "$W/dt$n/dt"; ok "tooldef-$n-refused" refused tooldef.json
  q "$X" agent tools rm dt >/dev/null 2>&1
done
run q "$X" agent tools add --name dt "$W/dt100/dt"; ok tooldef-100-added [ "$rc" = 0 ]
run q "$X" agent tools get dt
printed() {      # it prints the definition, schema as given (indented or not)
  [ "$rc" = 0 ] && python3 -I -c '
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
sys.exit(b.get("inputSchema") != a["inputSchema"])' "$W/dt100/dt/tooldef.json" "$W/out" 2>/dev/null
}
ok tooldef-100-get printed
run q "$X" agent status; ok tools-agent-fine [ "$rc" = 0 ]

# 4. mail
start "$H/src/fsm-text"
# letter N: stdin of send -j, N deep in all (the letter object is one level)
letter() { deep $(($1-1)) "{\"title\":\"deep$1\",\"to\":\"$X\",\"x\":" '}' > "$W/letter$1"; }
letter 100; letter 101
run q "$X" agent mail send -j < "$W/letter100"; ok mail-send-100 [ "$rc" = 0 ]
q "$X" agent mail ls -a -j > "$W/box" 2>&1
n=$(python3 -I -c '
import json, sys
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r.get("title", r.get("letter", {}).get("title")) == "deep100":
        print(r["n"])' "$W/box" 2>/dev/null | head -n 1)
run q "$X" agent mail show -j "${n:-0}"
same() {
  [ "$rc" = 0 ] && python3 -I -c '
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
sys.exit(not all(b.get(k) == a[k] for k in a))' "$W/letter100" "$W/out" 2>/dev/null
}
ok mail-show-100-unchanged same
run q "$X" agent mail send -j < "$W/letter101"; ok mail-send-101-refused refused 'nothing sent'
S=$X/agent/mail/door/spool; mkdir -p "$S"
F=$(printf '%020d-%d.json' "$(date +%s%N)" $$)
deep 1999 "{\"id\":1,\"from\":\"$X\",\"to\":\"$X\",\"title\":\"hand\",\"x\":" '}' > "$S/.$F"; mv "$S/.$F" "$S/$F"
run q "$X" agent mail ls
waitfor grep -qF "deleted a letter it could not read ($SAY)" "$X/log"
grep -F 'could not read' "$X/log" > "$W/out"; ok mail-door-log has "deleted a letter it could not read ($SAY)"
ok mail-door-file-gone [ ! -e "$S/$F" ]
run q "$X" agent mail ls; ok mail-agent-fine [ "$rc" = 0 ]

# 5. aos-mcp: the agent's own refusal goes back under the request's id, so its client does not wait for ever
start "$H/src/fsm-text"
q "$X" agent ext add tools-call >/dev/null 2>&1; q "$X" agent ext add aos-mcp >/dev/null 2>&1
q "$X" agent tools add --name ok "$W/ok" >/dev/null || bad add-ok-5
{ printf '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"ok","arguments":%s}}\n' "$A2000"
  echo '{"jsonrpc":"2.0","id":2,"method":"ping"}'; } > "$W/mcp.in"
run timeout 20 "$H/lib/agent/aos-mcp/aos-mcp" "$X" < "$W/mcp.in"
ok mcp-2000-refused eval 'grep "\"id\": *1\b" "$W/out" | grep -qF "$SAY"'
ok mcp-next-answered eval 'grep "\"id\": *2\b" "$W/out" | grep -qF "\"result\""'

# 6. timers.json of the source
cp -r "$H/src/fsm-text" "$W/src"
python3 -I -c '
import json, sys
m = json.load(open(sys.argv[1]))
m["ext"].append("timer")
json.dump(m, open(sys.argv[1], "w"))' "$W/src/agent/meta.json" || bad src-meta
mkdir -p "$W/src/agent/timer"; T=$W/src/agent/timer/timers.json
deep 1999 '{"t":' '}' > "$T"
start "$W/src"
waitfor grep -qF "$T" "$X/log"
grep -F "$T" "$X/log" > "$W/out"; ok timers-warning has "$SAY"
run q "$X" agent ask hello; ok timers-agent-started said 'echo: hello'

# 7. an instance that already keeps a deep entry
start "$H/src/fsm-text"
q "$X" agent ask before >/dev/null || bad ask-before
q "$R" kernel sleep "$k" >/dev/null || bad kernel-sleep
python3 -I -c '
import json, sys
p = sys.argv[1]
d = json.load(open(p))
call = {"id": "c9-1", "name": "ok", "args": "@DEEP@"}
d["history"] += [{"role": "assistant", "text": "", "calls": [call]}, {"role": "tool", "id": "c9-1", "name": "ok", "ok": True, "text": "x"}]
deep = "{\"a\":" + "[" * 1999 + "]" * 1999 + "}"
text = json.dumps(d, ensure_ascii=False).replace("\"@DEEP@\"", deep)
open(p, "w").write(text)' "$X/agent/save.json" || bad edit-save
run q "$R" kernel start "$k"
up() { waitfor q "$X" agent status; }
ok old-starts up
run q "$X" agent history ls -a -j; ok old-history said 'c9-1'
run q "$X" agent ask hello; ok old-ask said 'echo: hello'

# 8. the functions themselves
unit() {
  timeout 20 python3 -B - "$H" "$W/claude" >"$W/out" 2>&1 <<'PY'
import sys
sys.path.insert(0, sys.argv[1] + '/lib/base')
sys.path.insert(0, sys.argv[1] + '/lib/llm')
import aos_path, aos_json, ecaclaude, oailib      # aos_path first: it puts the other folders on the path
import os

def nest(n, obj=False):
    return '{"a":' * n + '1' + '}' * n if obj else '[' * n + ']' * n

def too_deep(text, **kw):
    try:
        aos_json.loads(text, **kw)
    except aos_json.TooDeep:
        return True
    return False

bad = []
for obj in (False, True):
    if too_deep(nest(100, obj)) or not too_deep(nest(101, obj)) or too_deep(nest(103, obj), around=3) or not too_deep(nest(104, obj), around=3):
        bad.append(f'limits, objects={obj}')
if any(too_deep(t) for t in ('1', '"x"', 'null', '{}')):
    bad.append('scalars')
s = '{"a":' + nest(100) + '}'
if oailib.args_of(s) != {'_unparsed_arguments': s}:
    bad.append('args_of of a 101-deep string')
hooks = os.path.join(sys.argv[2], 'eca', 'claude', 'hooks.json')      # it is written into the CLI's settings, indented
os.makedirs(os.path.dirname(hooks))
for n, want in ((98, False), (99, True)):      # the object and the list around it are 2 more
    with open(hooks, 'w') as fh:
        fh.write('{"Stop": [' + nest(n) + ']}')
    try:
        ecaclaude.source_hooks(sys.argv[2])
        got = False
    except ecaclaude.Blocked as e:
        got = 'nested more than 100 deep' in str(e)
    if got != want:
        bad.append(f'hooks.json, {n + 2} deep')
if bad:
    sys.exit('; '.join(bad))
PY
  rc=$?; [ "$rc" = 0 ]
}
ok unit unit
finish
