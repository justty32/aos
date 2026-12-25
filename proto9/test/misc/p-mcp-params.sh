#!/usr/bin/env bash
# p-mcp-params.sh: aos-mcp answers odd requests (params not an object, bytes not UTF-8, too deep, lone surrogates) and goes on (no model).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init mcp-params "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r
trap 'timeout 10 aos-shutdown "$R" </dev/null >/dev/null 2>&1; true' EXIT
timeout 30 aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R"); X=$R/kernel/procs/g
q() { timeout 10 aos req "$@" </dev/null; }
q "$R" kernel exec --name g --cwd "$W/work" "$H/src/fsm-text" >/dev/null 2>&1
end=$((SECONDS+10)); until q "$X" agent status >/dev/null 2>&1 || [ "$SECONDS" -ge "$end" ]; do sleep 0.1; done
q "$X" agent ext add tools-call >/dev/null 2>&1
q "$X" agent ext add aos-mcp >/dev/null 2>&1
t 'agent carries aos-mcp' 0 $'aos-mcp\ntools-call' '' eval 'q "$X" agent ext ls | grep -xE "aos-mcp|tools-call" | sort'

# serve NAME: the lines of $W/NAME.in in one run of the server -> NAME.out, NAME.err, $rc
serve() { timeout 20 "$H/lib/agent/aos-mcp/aos-mcp" "$X" <"$W/$1.in" >"$W/$1.out" 2>"$W/$1.err"; rc=$?; }
# ans NAME ID: every reply with that id, one word each (an error's code, or ok)
ans() {
  python3 -I -c '
import json, sys
got = [json.loads(line) for line in open(sys.argv[1])]
print(*[r["error"]["code"] if "error" in r else "ok" for r in got if "id" in r and r["id"] == json.loads(sys.argv[2])])' "$W/$1.out" "$2"
}
count() { grep -c '"id"' "$W/$1.out"; }      # replies only: the server may also send list_changed
clean() { echo "$rc $(grep -c Traceback "$W/$1.err")"; }
req() { printf '{"jsonrpc":"2.0","id":%s,"method":"%s"%s}\n' "$1" "$2" "${3:+,\"params\":$3}"; }

# tools/call first: it has its own thread, so a server without the check leaves it unanswered and still reads on
{
  req 1 tools/call '[1]'
  req 2 ping '"x"'
  req 3 tools/list '[]'
  req 4 ping 0
  req 5 ping false
  req 6 ping '""'
  req 7 initialize '[1]'
  printf '%s\n' '{"jsonrpc":"2.0","method":"notifications/cancelled","params":[1]}'
  req 8 ping
  req 9 ping null
  req 10 tools/list '{}'
} >"$W/main.in"
serve main
for id in 1 2 3 4 5 6 7; do t "bad params id $id" 0 -32602 '' ans main "$id"; done
for id in 8 9 10; do t "good request id $id" 0 ok '' ans main "$id"; done
t 'one reply per request' 0 10 '' count main
t 'exit 0, no traceback' 0 '0 0' '' clean main

# the notification by itself, so no earlier bad request can hide what it does
{
  printf '%s\n' '{"jsonrpc":"2.0","method":"notifications/cancelled","params":[1]}'
  printf '%s\n' '{"jsonrpc":"2.0","method":"notifications/cancelled","params":"x"}'
  req 1 ping
} >"$W/note.in"
serve note
t 'bad cancelled: the next ping is answered' 0 ok '' ans note 1
t 'bad cancelled: no reply to it' 0 1 '' count note
t 'bad cancelled: exit 0, no traceback' 0 '0 0' '' clean note

# odd bytes, a run for each, so one that ends the server hides no other
ping_after() {      # NAME: the lines of $W/NAME.in, then a ping
  req 1 ping >>"$W/$1.in"; serve "$1"
  t "$1: refused with id null" 0 -32700 '' ans "$1" null
  t "$1: the next ping is answered" 0 ok '' ans "$1" 1
  t "$1: exit 0, no traceback" 0 '0 0' '' clean "$1"
}
printf '\xff{}\n' >"$W/bad-utf8.in"; ping_after bad-utf8
{ head -c 100000 /dev/zero | tr '\0' '['; echo; } >"$W/deep.in"
ulimit -S -s 4096      # how deep Python reads depends on the stack: with this one 100000 is too deep for sure
ping_after deep
# parsed, but near the limit when written back: an id or a version is never echoed as a list
nest() { head -c "$1" /dev/zero | tr '\0' '['; head -c "$1" /dev/zero | tr '\0' ']'; }
for n in 5 900 20000; do
  d=$(nest "$n")
  { req "$d" ping; req 2 initialize "{\"protocolVersion\":$d}"
    printf '{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":%s}}\n' "$d"
    req 3 tools/call "{\"name\":\"nosuch\",\"arguments\":{\"a\":$d}}"; req 4 "$n"; } >"$W/nest$n.in"
  serve "nest$n"
  t "nest$n: id is a list" 0 -32600 '' ans "nest$n" null
  t "nest$n: version is a list" 0 ok '' ans "nest$n" 2
  t "nest$n: arguments answered" 0 1 '' eval 'ans "nest$n" 3 | wc -w'
  t "nest$n: exit 0, no traceback" 0 '0 0' '' clean "nest$n"
done
ulimit -S -s "$(ulimit -H -s)"

# a tool that gives back what it got on stdin
cat >"$W/echoargs" <<'SH'; chmod +x "$W/echoargs"
#!/bin/sh
[ "$1" = tooldef ] && { echo '{"name":"echoargs","description":"echo","inputSchema":{"type":"object"}}'; exit 0; }
cat
SH
q "$X" agent tools add "$W/echoargs" >/dev/null
call() { req "$1" tools/call "{\"name\":\"$2\",\"arguments\":{\"a\":\"$3\"}}"; }
# txt NAME ID: the text of that reply (a result's first content, or an error's message)
txt() {
  python3 -I -c '
import json, sys
for line in open(sys.argv[1], "rb"):
    r = json.loads(line)
    if r.get("id") == json.loads(sys.argv[2]):
        s = r["error"]["message"] if "error" in r else r["result"]["content"][0]["text"]
        sys.stdout.buffer.write(s.encode("utf-8", "backslashreplace"))' "$W/$1.out" "$2"
}
{
  call 1 echoargs '\ud800'
  call 2 '\ud800' x
  req 3 '\ud800'
  req '"\ud800"' ping
  call 4 echoargs '\ud83d\ude00'
  req 5 ping
} >"$W/surrogate.in"
serve surrogate
t 'surrogate in arguments' 0 -32602 '' ans surrogate 1
t 'surrogate in name' 0 -32602 '' ans surrogate 2
t 'surrogate as method' 0 -32601 '' ans surrogate 3
t 'surrogate as id' 0 ok '' ans surrogate '"\ud800"'
t 'a surrogate pair goes through' 0 '{"a": "😀"}' '' txt surrogate 4
t 'surrogate: the next ping is answered' 0 ok '' ans surrogate 5
t 'surrogate: exit 0, no traceback' 0 '0 0' '' clean surrogate

{ call 1 echoargs '中文'; req 2 '中文'; } >"$W/chinese.in"
LC_ALL=C serve chinese
t 'Chinese argument comes back' 0 '{"a": "中文"}' '' txt chinese 1
t 'Chinese method comes back' 0 'method not supported: 中文' '' txt chinese 2
t 'Chinese written as UTF-8, not escaped' 0 2 '' grep -c '中文' "$W/chinese.out"
t 'Chinese, LC_ALL=C: exit 0, no traceback' 0 '0 0' '' clean chinese
finish
