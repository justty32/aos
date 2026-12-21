#!/usr/bin/env bash
# p-toolnl.sh: Check that read_file preserves final newlines in stdout and agent tool results.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init toolnl "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
R=$W/r
trap 'if [ -d "$R" ]; then aos-shutdown "$R" >/dev/null 2>&1; fi; rm -rf "$W"' EXIT

printf 'abc' > "$W/nonl.txt"
printf 'abc\n' > "$W/nl.txt"
printf 'a\nb\n' > "$W/two.txt"
: > "$W/empty.txt"
printf 'a\n[more] lines 1 to 1 shown (2 of 4 bytes); next: "start": 2\n' > "$W/more.want"
printf '[empty] empty.txt has 0 bytes\n' > "$W/empty.want"

chk() {   # chk NAME ARGS EXPECTED-FILE
  if printf '%s' "$2" | (cd "$W" && timeout 5 "$H/tool/base/read_file/.exec") > "$W/got" && cmp -s "$3" "$W/got"; then
    pass=$((pass+1)); echo "PASS $1"
  else
    fail=$((fail+1)); echo "FAIL $1"
    echo '  | expected bytes:'; od -c "$3" | sed 's/^/  | /'
    echo '  | actual bytes:'; od -c "$W/got" | sed 's/^/  | /'
  fi
}
chk no-newline '{"path":"nonl.txt"}' "$W/nonl.txt"
chk newline '{"path":"nl.txt"}' "$W/nl.txt"
chk more '{"path":"two.txt","lines":1}' "$W/more.want"
chk empty '{"path":"empty.txt"}' "$W/empty.want"

bad() {
  fail=$((fail+1)); echo "FAIL $1"
  finish
  exit 1
}
aos-boot "$R" >/dev/null 2>&1 || bad boot
R=$(realpath "$R") || bad root
k=$(aos req "$R" kernel exec --log log "$H/src/fsm-text") || bad kernel-exec
X=$R/kernel/procs/$k
for ((i=1; i<=100; i++)); do
  aos req "$X" agent status >/dev/null 2>&1 && break
  sleep 0.1
done
[ "$i" -le 100 ] || bad agent-status
aos req "$X" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null || bad llm-set
for name in nonl.txt nl.txt; do
  prompt=$(python3 -I -c 'import json, sys; print("use read_file " + json.dumps({"path": sys.argv[1]}))' "$W/$name") || bad "prompt-$name"
  aos req "$X" agent ask "$prompt" >/dev/null || bad "ask-$name"
done
aos req "$X" agent history ls -a -j > "$W/history.jsonl" || bad history
if python3 -I - "$W" <<'PY'
import json
import sys

root = sys.argv[1]
with open(root + "/history.jsonl", encoding="utf-8") as f:
    entries = [json.loads(line) for line in f]
calls = {c["id"]: c["args"]["path"] for e in entries if e["role"] == "assistant"
         for c in e.get("calls", []) if c["name"] == "read_file"}
got = {calls[e["id"]]: e["text"] for e in entries
       if e["role"] == "tool" and e["name"] == "read_file" and e["ok"]}
want = {root + "/nonl.txt": "abc", root + "/nl.txt": "abc\n"}
if got != want:
    sys.exit(f"  | expected {want!r}; got {got!r}")
PY
then
  pass=$((pass+1)); echo 'PASS agent-tool-result'
else
  bad agent-tool-result
fi
finish
