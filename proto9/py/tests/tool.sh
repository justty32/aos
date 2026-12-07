#!/bin/bash
# tool.sh: test the tool interface (proto9/iface/tool, iface/tools), tool-ls and tool-call -- each part twice, with the jsonschema package and with the builtin checker (PYTHONNOUSERSITE=1). usage: tests/tool.sh > tests/tool.out.txt 2>&1
cd "$(dirname "$0")/.." || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
umask 022
PY=$PWD; I=$(cd ../iface && pwd)
mkdir -p "$HOME/.aos/scratch/tool-iface-1206"
W=$(mktemp -d "$HOME/.aos/scratch/tool-iface-1206/t-XXXXXX") || exit 2
trap 'rm -rf "$W"' EXIT
ok=0; no=0
show() { sed "s|$W/||g; s|$PY/||g; s|$I/|iface/|g"; }
t() {  # t <wanted exit> <command...>
  local want=$1 out e; shift; out=$("$@" 2>&1); e=$?
  echo "\$ $*" | show; [ -n "$out" ] && printf '%s\n' "$out" | show | sed 's/^/  /'
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}
yes_() { if eval "$2"; then ok=$((ok+1)); echo "  ok: $1"; else no=$((no+1)); echo "  NOT AS WANTED: $1"; fi; }

# a tools folder: alice's three, a marker tool (leaves a file when run), a folder tool, one without its NAME.json
T=$W/tools; mkdir -p "$T/fold"; cp -a alice/tools/. "$T/"
printf '#!/bin/sh\necho "mark $1"\n: > "%s/mark-ran"\nexit 3\n' "$W" > "$T/mark"; chmod +x "$T/mark"
echo '{"name": "mark", "description": "Leaves a mark and exits 3.", "inputSchema": {"type": "object", "properties": {"n": {"type": "integer", "minimum": 1}}, "required": ["n"]}}' > "$T/mark.json"
printf '#!/bin/sh\necho "fold got $1"\n' > "$T/fold/.exec"; chmod +x "$T/fold/.exec"
echo '{"name": "fold", "description": "A folder tool.", "inputSchema": {"type": "object"}}' > "$T/fold.json"
printf '#!/bin/sh\n: > "%s/nodesc-ran"\n' "$W" > "$T/nodesc"; chmod +x "$T/nodesc"
G=$W/good; mkdir -p "$G"; cp -a alice/tools/. "$G/"
mkdir -p "$W/nojs"; echo 'raise ImportError("hidden: the builtin run")' > "$W/nojs/jsonschema.py"

for mode in jsonschema builtin; do
  if [ $mode = builtin ]; then export PYTHONNOUSERSITE=1 PYTHONPATH=$W/nojs; else unset PYTHONNOUSERSITE PYTHONPATH; fi   # nojs: hides a system-wide jsonschema too
  echo; echo "######## $mode: $(python3 -c 'import tool_lib; print("jsonschema" if tool_lib.jsonschema else "builtin")' 2>&1)"

  echo; echo "# 1. the tool interface: iface/tool T"
  t 0 "$I/tool" "$T/upper"
  t 0 "$I/tool" "$T/fold"
  t 1 "$I/tool" "$T/nodesc"
  t 1 "$I/tool" "$T/upper.json"
  t 1 "$I/tool" "$W/nowhere"
  t 2 "$I/tool"
  t 0 ./iface-check "$I/tool" "$T/upper"
  echo '{"name": "dep", "description": "x", "inputSchema": {"type": "object", "dependentRequired": {"a": ["b"]}}}' > "$W/dep.json"; cp alice/tools/echo "$W/dep"
  if [ $mode = builtin ]; then t 2 "$I/tool" "$W/dep"; else t 0 "$I/tool" "$W/dep"; fi   # a keyword the builtin checker does not know: cannot tell

  echo; echo "# 2. the tools interface and its fixture: iface/tools T; iface-test iface/tools iface/tools-cases"
  t 0 "$I/tools" "$G"
  t 1 "$I/tools" "$T"
  t 0 ./iface-test "$I/tools" "$I/tools-cases"

  echo; echo "# 3. tool-ls: what the model is shown"
  t 0 sh -c "./tool-ls '$G' | python3 -c 'import json,sys; print([d[\"name\"] for d in json.load(sys.stdin)])'"
  t 1 sh -c "./tool-ls '$T' 2>'$W/ls.err' | python3 -c 'import json,sys; print([d[\"name\"] for d in json.load(sys.stdin)])'; e=\$?; cat '$W/ls.err'; exit 1"
  yes_ "tool-ls tools exits 1 (some left out) and still prints the rest" "./tool-ls '$T' >/dev/null 2>&1; [ \$? = 1 ]"
  t 0 ./tool-ls "$W/good/../good/"
  mkdir -p "$W/empty"; t 0 ./tool-ls "$W/empty"
  t 2 ./tool-ls "$W/nowhere"
  t 2 ./tool-ls "$T/upper"
  t 2 ./tool-ls
  echo '{}' > "$W/empty/lost.json"; t 1 ./tool-ls "$W/empty"; rm "$W/empty/lost.json"
  printf '#!/bin/sh\necho "%s: always no"\nexit 1\n' '$1' > "$W/never"; chmod +x "$W/never"
  t 1 ./tool-ls --iface="$W/never" "$G"           # any interface iface-check takes

  echo; echo "# 4. tool-call: measured, args checked, then run"
  rm -f "$W/mark-ran" "$W/nodesc-ran"
  t 0 ./tool-call "$T" upper '{"text": "hello"}'
  t 0 ./tool-call "$T/" echo '{"text": "a b  c"}'
  t 0 ./tool-call "$T" slow '{"seconds": 0}'
  t 0 ./tool-call "$T" slow '{}'
  t 0 ./tool-call "$T" fold '{"x": [1, 2]}'
  t 3 ./tool-call "$T" mark '{"n": 2}'            # the tool's own exit code
  yes_ "mark ran" "[ -e '$W/mark-ran' ]"; rm -f "$W/mark-ran"
  t 2 ./tool-call "$T" mark '{"n": 0}'
  t 2 ./tool-call "$T" mark '{"n": "2"}'
  t 2 ./tool-call "$T" mark '{}'
  t 2 ./tool-call "$T" upper '{"text": "a", "more": 1}'
  t 2 ./tool-call "$T" upper 'hello'
  t 2 ./tool-call "$T" upper '["hello"]'
  t 2 ./tool-call "$T" upper ''
  yes_ "mark did not run on bad args" "[ ! -e '$W/mark-ran' ]"
  t 127 ./tool-call "$T" nodesc '{}'
  yes_ "nodesc (does not fit) did not run" "[ ! -e '$W/nodesc-ran' ]"
  t 127 ./tool-call "$T" nope '{}'
  t 127 ./tool-call "$T" ../tools/upper '{"text": "x"}'
  t 127 ./tool-call "$T" .hidden '{}'
  t 127 ./tool-call "$T" '' '{}'
  t 127 ./tool-call "$T" upper.json '{}'
  t 2 ./tool-call "$T" upper
done

echo; echo "== $ok as wanted, $no not"
[ "$no" = 0 ]
