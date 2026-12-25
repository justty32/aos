#!/usr/bin/env bash
# p-mcp-changed.sh: aos-mcp sends list_changed for a tool added or removed without a call through it, and not for other changes (no model).
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init mcp-changed "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r
S=      # the server started below, and only it
trap '[ -n "$S" ] && grep -qaF -- "$X" "/proc/$S/cmdline" 2>/dev/null && kill "$S"; timeout 10 aos-shutdown "$R" </dev/null >/dev/null 2>&1; true' EXIT
timeout 30 aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R"); X=$R/kernel/procs/g
q() { timeout 10 aos req "$@" </dev/null; }
q "$R" kernel exec --name g --cwd "$W/work" "$H/src/fsm-text" >/dev/null 2>&1
end=$((SECONDS+10)); until q "$X" agent status >/dev/null 2>&1 || [ "$SECONDS" -ge "$end" ]; do sleep 0.1; done
q "$X" agent ext add tools-call >/dev/null 2>&1
q "$X" agent ext add aos-mcp >/dev/null 2>&1
t 'agent carries aos-mcp' 0 $'aos-mcp\ntools-call' '' eval 'q "$X" agent ext ls | grep -xE "aos-mcp|tools-call" | sort'
for n in early added; do
  cat >"$W/$n" <<SH2; chmod +x "$W/$n"
#!/bin/sh
[ "\$1" = tooldef ] && { echo '{"name":"$n","description":"$n","inputSchema":{"type":"object"}}'; exit 0; }
cat
SH2
done

mkfifo "$W/in"
timeout 90 "$H/lib/agent/aos-mcp/aos-mcp" "$X" <"$W/in" >"$W/out" 2>"$W/err" &
S=$!
exec 7>"$W/in"
req() { printf '{"jsonrpc":"2.0","id":%s,"method":"%s"}\n' "$1" "$2" >&7; }
told() { grep -c 'notifications/tools/list_changed' "$W/out"; }
# upto SECONDS CMD...: until CMD is true, at most that long
upto() { local end=$((SECONDS+$1)); shift; until "$@"; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.2; done; }
replied() { grep -q "\"id\": $1," "$W/out"; }
told_at_least() { [ "$(told)" -ge "$1" ]; }
# names ID: the tool names in that tools/list reply that are ours
names() {
  upto 10 replied "$1" || { echo 'no reply'; return; }
  python3 -I -c '
import json, sys
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r.get("id") == int(sys.argv[2]):
        print(*sorted(x["name"] for x in r["result"]["tools"] if x["name"] in ("early", "added")))' "$W/out" "$1"
}

req 1 initialize
t 'initialize answered' 0 '' '' upto 10 replied 1
q "$X" agent tools add "$W/early" >/dev/null
sleep 5
t 'added before any tools/list: no notice' 0 0 '' eval 'told; true'
req 2 tools/list
t 'the first list has it' 0 early '' names 2
sleep 5
t 'and still no notice for it' 0 0 '' eval 'told; true'

q "$X" agent tools add "$W/added" >/dev/null
t 'tools add from outside: told with no call' 0 '' '' upto 10 told_at_least 1
req 3 tools/list
t 'a new list shows it' 0 'added early' '' names 3
q "$X" agent tools rm added >/dev/null
t 'tools rm from outside: told' 0 '' '' upto 10 told_at_least 2
req 4 tools/list
t 'a new list has it no more' 0 early '' names 4

n=$(told)
echo 'just a note' | timeout 10 aos req "$X" agent history append >/dev/null 2>&1
t 'the conversation changed' 0 1 '' eval 'q "$X" agent history ls | grep -c "just a note"'
sleep 5
t 'history changes: no notice' 0 "$n" '' eval 'told; true'
t 'one notice for each of the two changes' 0 2 '' eval 'told; true'

exec 7>&-
gone() { ! kill -0 "$S" 2>/dev/null; }
t 'ends soon after stdin closes' 0 '' '' upto 5 gone
if gone; then wait "$S"; rc=$?; S=; else rc=running; fi
t 'exit 0, no traceback' 0 '0 0' '' eval 'echo "$rc $(grep -c Traceback "$W/err")"'
finish
