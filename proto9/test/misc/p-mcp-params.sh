#!/usr/bin/env bash
# p-mcp-params.sh: aos-mcp answers a request whose params is not an object with error -32602 and goes on serving (no model).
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
print(*[r["error"]["code"] if "error" in r else "ok" for r in got if r.get("id") == json.loads(sys.argv[2])])' "$W/$1.out" "$2"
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
finish
