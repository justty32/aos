#!/bin/bash
# test.sh: checks the minimal tool pack (proto9/tool: base/ ten tools + lib/aostool) -- each tool folder against tooldef (its own reading, then proto9/py/iface-check with the interface proto9/iface/tooldef, also on a few bad fake tools), each tool run by hand, then on running agents of the agent-1207 prototype (source tools/ and tools add, tools ls -j, tools call each, the fake model calling them, mail between two agents), the three file tools (test-files.sh, section 4f), all from a copy of the pack outside the repo; section 7 runs lualib/test.sh and adds its count. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL".
# usage: proto9/tool/test.sh PROTO [PACK [SCRATCH]] > out.txt 2>&1
#   PROTO   a folder holding the agent-1207 prototype (kernel, agent-src, fake-llm), e.g. a `git archive` copy of it
#   PACK    the pack (holds base/ and lib/); default: the folder this script is in. PACK/../py/iface-check and
#           PACK/../iface/tooldef are used for section 2 (as in the repo: proto9/tool, proto9/py, proto9/iface)
#   SCRATCH where to make test-<time>-XXXX/ (left in place); default: ~/.aos/scratch/tool
# Needs no network and no real model; starts one kernel and kills only what it started.
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }     # called through a link: the file it leads to (the only outside command before the guard)
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path tool/test.sh || exit 2     # no real claude, codex or pi on PATH; first, before any outside command (no dirname, no timeout)
[ -n "${TOOL_TEST_CAPPED:-}" ] || TOOL_TEST_CAPPED=1 exec timeout -k 10 300 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done      # also AOS_HOME
umask 022
if [ $# -lt 1 ] || [ $# -gt 3 ]; then echo "usage: test.sh PROTO [PACK [SCRATCH]]"; exit 2; fi
PROTO=$(cd "$1" 2>/dev/null && pwd) || { echo "error: test.sh: no folder $1"; exit 2; }
PACK=$(cd "${2:-$(dirname "$(realpath "$0")")}" 2>/dev/null && pwd) || { echo "error: test.sh: no folder $2"; exit 2; }
SCR=${3:-$HOME/.aos/scratch/tool}
for x in kernel agent-src fake-llm; do
  [ -x "$PROTO/$x" ] || { echo "error: test.sh: $PROTO/$x is missing (PROTO must be the agent-1207 prototype)"; exit 2; }
done
[ -d "$PACK/base" ] && [ -f "$PACK/lib/aostool/__init__.py" ] || { echo "error: test.sh: $PACK has no base/ and lib/aostool/"; exit 2; }
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%Y%m%d-%H%M%S)-XXXX") && W=$(cd "$W" && pwd) || exit 2     # absolute: iface-check takes absolute paths only
nocli_scratch tool/test.sh "$W" || { rmdir "$W"; exit 2; }
echo "scratch: $W"
TOOLS="now json_get json_ls index_view mail_send mail_ls mail_show read_file list_dir write_file"
AOSD=$(cd "$PACK/../aos" 2>/dev/null && pwd) || { echo "error: test.sh: no $PACK/../aos (the aos command)"; exit 2; }
export PATH=$AOSD:$PATH
mkdir -p "$W/bin"
printf '#!/bin/sh\nexec "%s" req "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/rq"; chmod +x "$W/bin/rq"; C=$W/bin/rq
PASS=0; FAIL=0; KPID=
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
c() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else no "$n"; fi; }
# waitfor COND TENTHS: poll a condition every 0.1 s, up to TENTHS tries (no fixed sleep)
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
# r NAME JSON: run a tool of the copy by hand in $D; sets OUT and RC
r() { OUT=$(cd "$D" && printf '%s' "$2" | "$TP/base/$1/.exec" 2>&1); RC=$?; }
# tc ROOT NAME JSON: `ROOT agent tools call NAME` with JSON on stdin; sets OUT and RC
tc() { OUT=$(printf '%s' "$3" | "$C" "$1" agent tools call "$2" 2>&1); RC=$?; }
# want ITEM RC REGEX: PASS when the last call returned RC and its output matches the extended REGEX
want() { if [ "$RC" = "$2" ] && printf '%s\n' "$OUT" | grep -Eq -- "$3"; then ok "$1"; else no "$1" "rc=$RC: $(printf '%s' "$OUT" | head -3)"; fi; }
cleanup() { [ -n "$KPID" ] && kill "$KPID" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
snap() { find "$TP" -printf '%P %y %m %s %T@ %l\n' | LC_ALL=C sort; }
TIME='^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$'

echo "# 1. a copy of the pack outside the repo"
TP=$W/pack
mkdir -p "$TP" && cp -R "$PACK/base" "$PACK/lib" "$TP/" && ok "1.1 copied base/ and lib/ to the scratch folder" || no "1.1 copy the pack"
c "1.2 no __pycache__ in the copy" bash -c '[ -z "$(find "$0" -name __pycache__)" ]' "$TP"
c "1.3 no link in the copy (nothing points back)" bash -c '[ -z "$(find "$0" -type l)" ]' "$TP"
for p in "$PACK" "$(dirname "$(dirname "$PACK")")"; do
  c "1.4 nothing in the copy names $p" bash -c '! grep -rIlF -- "$1" "$0"' "$TP" "$p"
done
BEFORE=$(snap)

echo; echo "# 2. the tool folders (tooldef rule 1)"
c "2.1 base/ holds the ten tools and nothing else" bash -c '[ "$(ls -A "$0" | LC_ALL=C sort | tr "\n" " ")" = "index_view json_get json_ls list_dir mail_ls mail_send mail_show now read_file write_file " ]' "$TP/base"
for t in $TOOLS; do
  c "2.2 $t/.exec is an executable file (a folder is called through .exec, base・操作 rules 6, 10)" test -f "$TP/base/$t/.exec" -a -x "$TP/base/$t/.exec"
  OUT=$(python3 -I - "$TP/base/$t/tooldef.json" "$t" <<'EOF' 2>&1
import json, sys
td = json.load(open(sys.argv[1], encoding="utf-8"))
assert isinstance(td, dict), "not an object"
assert td.get("name") == sys.argv[2], "name is not the folder's"
d = td.get("description")
assert isinstance(d, str) and d and "\n" not in d, "description is not one line"
assert len(d) <= 120, "description is %d chars (keep it short)" % len(d)
s = td.get("inputSchema")
assert isinstance(s, dict) and s.get("type") == "object", "inputSchema is not a JSON Schema with type object"
assert isinstance(s.get("properties", {}), dict), "properties is not an object"
assert all(k in s.get("properties", {}) for k in s.get("required", [])), "a required key is not in properties"
EOF
  ) && ok "2.3 $t/tooldef.json: name, a short one-line description, inputSchema type object" || no "2.3 $t/tooldef.json" "$OUT"
done
# the interface check: proto9/py/iface-check (iface-check iface check IFACE TARGET) with the tooldef interface proto9/iface/tooldef, both next to the pack
IC=$(dirname "$PACK")/py/iface-check; IF=$(dirname "$PACK")/iface/tooldef
if [ -x "$IC" ] && [ -x "$IF" ]; then
  for t in $TOOLS; do
    OUT=$("$IC" iface check "$IF" "$TP/base/$t" 2>&1); RC=$?
    want "2.4 $t fits the tooldef interface (iface-check iface/tooldef)" 0 '^ok$'
  done
  BAD=$W/bad
  for b in no-tooldef no-name schema-str; do mkdir -p "$BAD/$b"; printf '#!/bin/sh\ncat\n' > "$BAD/$b/.exec"; chmod +x "$BAD/$b/.exec"; done
  printf '{"description": "d", "inputSchema": {"type": "object"}}\n' > "$BAD/no-name/tooldef.json"
  printf '{"name": "x", "description": "d", "inputSchema": "object"}\n' > "$BAD/schema-str/tooldef.json"
  mkdir -p "$BAD/no-entry" && cp "$TP/base/now/tooldef.json" "$BAD/no-entry/"
  OUT=$("$IC" iface check "$IF" "$BAD/no-tooldef" 2>&1); RC=$?; want "2.5 a fake tool without tooldef.json does not fit" 1 'no-tooldef/tooldef.json: missing$'
  OUT=$("$IC" iface check "$IF" "$BAD/no-name" 2>&1); RC=$?; want "2.6 a fake tool without \"name\" does not fit" 1 'no-name/tooldef.json: "name" is missing'
  OUT=$("$IC" iface check "$IF" "$BAD/schema-str" 2>&1); RC=$?; want "2.7 a fake tool whose inputSchema is a string does not fit" 1 'schema-str/tooldef.json: "inputSchema" is "object", want a JSON object'
  OUT=$("$IC" iface check "$IF" "$BAD/no-entry" 2>&1); RC=$?; want "2.8 a tooldef.json in a folder with no .exec does not fit (not callable)" 1 'no-entry: not callable'
  # tooldef rule 1 (round 15): name only letters, digits, _ and -, 1-64; description may be ""; a plain text file
  # without the x bit is no tool; `X tooldef` is read from stdout only (stderr apart)
  for b in name-space name-65 name-han desc-empty; do mkdir -p "$BAD/$b"; printf '#!/bin/sh\ncat\n' > "$BAD/$b/.exec"; chmod +x "$BAD/$b/.exec"; done
  printf '{"name": "two words", "description": "d", "inputSchema": {"type": "object"}}\n' > "$BAD/name-space/tooldef.json"
  printf '{"name": "%s", "description": "d", "inputSchema": {"type": "object"}}\n' "$(printf 'a%.0s' $(seq 1 65))" > "$BAD/name-65/tooldef.json"
  printf '{"name": "工具", "description": "d", "inputSchema": {"type": "object"}}\n' > "$BAD/name-han/tooldef.json"
  printf '{"name": "Ok_name-64", "description": "", "inputSchema": {"type": "object"}}\n' > "$BAD/desc-empty/tooldef.json"
  OUT=$("$IC" iface check "$IF" "$BAD/name-space" 2>&1); RC=$?; want "2.9 tooldef 0.3.0: a name with a blank does not fit" 1 'name-space/tooldef.json: "name" is "two words", want 1-64 of'
  OUT=$("$IC" iface check "$IF" "$BAD/name-65" 2>&1); RC=$?; want "2.10 ... a name of 65 letters does not fit" 1 'name-65/tooldef.json: "name" '
  OUT=$("$IC" iface check "$IF" "$BAD/name-han" 2>&1); RC=$?; want "2.11 ... a name in Chinese does not fit" 1 'name-han/tooldef.json: "name" '
  OUT=$("$IC" iface check "$IF" "$BAD/desc-empty" 2>&1); RC=$?; want "2.12 ... an empty description fits (name Ok_name-64)" 0 '^ok$'
  printf 'just some notes\n' > "$BAD/notes.txt"
  OUT=$("$IC" iface check "$IF" "$BAD/notes.txt" 2>&1); RC=$?; want "2.13 ... a plain text file without the x bit is no tool" 1 'notes.txt: a plain file without the x bit'
  printf '#!/bin/sh\n[ "$1" = tooldef ] || exit 1\necho "noise on stderr" >&2\necho '"'"'{"name": "loud", "description": "d", "inputSchema": {"type": "object"}}'"'"'\n' > "$BAD/loud"; chmod +x "$BAD/loud"
  OUT=$("$IC" iface check "$IF" "$BAD/loud" 2>&1); RC=$?; want "2.14 ... a file tool that says things on stderr: X tooldef is read from stdout only, so it fits" 0 '^ok$'
else
  no "2.4 the tooldef interface" "$IC or $IF is not there (they are looked for next to the pack: PACK/../py, PACK/../iface)"
fi

echo; echo "# 3. run by hand (no agent; relative paths from the cwd)"
D=$W/data; mkdir -p "$D/sub"
printf '{"a": {"b": [1, 2, {"c": "x"}]}, "s": "hello"}\n' > "$D/d.json"
printf '# Top\nintro\n## One\n- k: v\n## Two\n```json\n{"z": 1}\n```\n' > "$D/d.md"
printf '{"x": {"description": "the x thing"}, "y": "plain y", "z": {"description": "zed", "index": "z/_index.json"}}\n' > "$D/sub/_index.json"
r now '{}'; want "3.1 now {} -> UTC time" 0 "$TIME"
r now '{"local": true}'; want "3.2 now {local: true} -> local time with offset and weekday" 0 '^[0-9-]{10}T[0-9:]{8}[+-][0-9]{2}:[0-9]{2} [A-Z][a-z]+day$'
r now ''; want "3.3 now with empty stdin = {}" 0 "$TIME"
r json_get '{"path": "d.json#/a/b/2"}'; want "3.4 json_get d.json#/a/b/2 -> {\"c\":\"x\"}" 0 '^\{"c":"x"\}$'
r json_get "{\"path\": \"$D/d.json#/s\"}"; want "3.5 json_get with an absolute path" 0 '^"hello"$'
r json_get '{"path": "d.json", "max_bytes": 5}'; want "3.6 json_get past max_bytes -> [too big] ..., exit 0" 0 '^\[too big\] object, 2 keys'
r json_get '{"path": "d.md#/One/k"}'; want "3.7 json_get on .md: a list item by its key" 0 '^"v"$'
r json_get '{"path": "nope.json"}'; want "3.8 json_get on a missing file -> exit 1, error: FileMissing" 1 '^json_get: error: FileMissing '
r json_get '{"path": "d.json#/a/zz"}'; want "3.9 json_get on a missing key -> exit 1, error: PointerMissing" 1 '^json_get: error: PointerMissing .*has: b'
r json_get '{"path": "d.json#a"}'; want "3.10 json_get d.json#a -> exit 1, error: PointerBad" 1 '^json_get: error: PointerBad '
r json_get '{"path": "d.json", "what": 1}'; want "3.11 an unknown key -> exit 1, error: ArgumentsBad" 1 '^json_get: error: ArgumentsBad unknown key what'
r json_get '[1]'; want "3.12 arguments not an object -> exit 1, error: ArgumentsBad" 1 '^json_get: error: ArgumentsBad '
r json_ls '{"path": "d.json"}'; want "3.13 json_ls d.json -> object, 2 keys / a / s" 0 '^object, 2 keys$'
[ "$(printf '%s\n' "$OUT" | tail -2 | tr '\n' ' ')" = "a s " ] && ok "3.14 json_ls lists a and s" || no "3.14 json_ls lists a and s" "$OUT"
r json_ls '{"path": "d.json", "long": true, "depth": 3, "limit": 2}'; want "3.15 json_ls long, depth 3, limit 2 -> a/b with type and size, then [more]" 0 '^\[more\] 0 to 1 of 6 shown; next: "offset": 2$'
printf '%s\n' "$OUT" | grep -q '^a/b	array	3 items	15 bytes$' && ok "3.16 json_ls long: a/b TAB array TAB 3 items TAB 15 bytes" || no "3.16 json_ls long" "$OUT"
r json_ls '{"path": "d.md#/Top"}'; want "3.17 json_ls on .md: the headings under Top" 0 '^object, 3 keys$'
r index_view '{"path": "sub"}'; want "3.18 index_view sub -> [index] sub/_index.json, 3 entries" 0 '^\[index\] sub/_index.json, 3 entries$'
printf '%s\n' "$OUT" | grep -q '^z	zed	index: sub/z/_index.json$' && ok "3.19 index_view: KEY TAB description TAB index: path" || no "3.19 index_view lines" "$OUT"
r index_view '{"path": "sub", "key": "y"}'; want "3.20 index_view key y -> one entry" 0 '^y	plain y$'
r index_view '{"path": "d.json"}'; want "3.21 index_view on a file without _index -> [no index] ..., exit 0" 0 '^\[no index\] '
r index_view '{}'; want "3.22 index_view {} -> exit 1, error: ArgumentsBad" 1 '^index_view: error: ArgumentsBad '
for t in mail_send mail_ls mail_show; do
  case $t in mail_send) a='{"to": "/x", "status": "DONE", "title": "t"}';; mail_show) a='{"n": 1}';; *) a='{}';; esac
  r $t "$a"; want "3.23 $t without AOS_AGENT_SELF -> exit 1, error: SelfMissing" 1 "^$t: error: SelfMissing "
  OUT=$(cd "$D" && printf '%s' "$a" | AOS_AGENT_SELF=$W/nobody "$TP/base/$t/.exec" 2>&1); RC=$?
  want "3.24 $t when that agent is not running -> exit 1, error: AgentDown" 1 "^$t: error: AgentDown "
done
r mail_send '{"status": "DONE", "title": "t"}'; want "3.25 mail_send without to or re -> exit 1, error: ArgumentsBad" 1 '^mail_send: error: ArgumentsBad give to'
r mail_send '{"to": "/x", "status": "MAYBE", "title": "t"}'; want "3.26 mail_send with a status not in the six -> exit 1" 1 '^mail_send: error: ArgumentsBad status must be one of'
r mail_send '{"re": 1, "re_id": 2, "status": "DONE", "title": "t"}'; want "3.26b mail_send with re and re_id -> exit 1, error: ArgumentsBad not both" 1 '^mail_send: error: ArgumentsBad give re .* or re_id .*not both$'
r mail_send '{"re_id": 2, "status": "DONE", "title": "t"}'; want "3.26c mail_send re_id without to -> exit 1, says to give to (the from: line)" 1 '^mail_send: error: ArgumentsBad re_id needs to as well'
H=$W/home; mkdir -p "$H/tool" "$H/lib" && cp -R "$TP/base" "$H/tool/" && cp -R "$TP/lib/aostool" "$H/lib/"
OUT=$(printf '{}' | "$H/tool/base/now/.exec" 2>&1); RC=$?
want "3.27 in the installed layout (\$AOS_HOME/tool/base/<tool>, \$AOS_HOME/lib/aostool; home.md rules 3, 5) the tools find lib/" 0 "$TIME"
mkdir -p "$W/nolib/base" && cp -R "$TP/base/now" "$W/nolib/base/"
OUT=$(printf '{}' | "$W/nolib/base/now/.exec" 2>&1); RC=$?
want "3.28 without lib/aostool in a folder above -> exit 1, error: ModuleMissing" 1 '^now: error: ModuleMissing '

echo; echo "# 4. on running agents (the prototype; fake model)"
# a long kernel root, so the agents' .sock paths pass the 108-byte limit of unix sockets (aos req goes through /proc/self/fd)
K=$W/$(printf 'k%.0s' $(seq 1 60))/K; mkdir -p "$(dirname "$K")"
"$PROTO/kernel" "$K" > "$W/kernel.out" 2>&1 & KPID=$!
waitfor '[ -S "$K/.sock" ]' 300 && ok "4.1 kernel K is up" || no "4.1 kernel K is up" "$(head -3 "$W/kernel.out")"
for a in alice bob; do
  mkdir -p "$W/defs/$a/agent/tools"
  ln -s "$PROTO/agent-src" "$W/defs/$a/.exec"
  echo "$PROTO/fake-llm --model t" > "$W/defs/$a/agent/llm"
  # they carry tools-call (the tests below call tools from outside): a meta a level, each found by its own .aosm "meta"
  # (ext-common rule 5; user 12-09 paragraphs 299, 338, 339): the top lists agent, agent/ lists tools-call
  for l in "" /agent; do echo '{"meta": "meta.json"}' > "$W/defs/$a$l/.aosm"; done
  echo '{"ext": ["agent"]}' > "$W/defs/$a/meta.json"; echo '{"ext": ["tools-call"]}' > "$W/defs/$a/agent/meta.json"
done
for t in $TOOLS; do ln -s "$TP/base/$t" "$W/defs/alice/agent/tools/$t"; done      # alice: the tools in its source folder
OUT=$("$C" "$K" kernel exec --cwd "$D" "$W/defs/alice" 2>&1); A=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
OUT2=$("$C" "$K" kernel exec "$W/defs/bob" 2>&1); B=$K/kernel/procs/$(printf '%s\n' "$OUT2" | tail -1)
waitfor '[ -S "$A/.sock" ] && [ -S "$B/.sock" ]' 300 && ok "4.2 alice (cwd = the data folder) and bob are up" || no "4.2 alice and bob are up" "$OUT / $OUT2"
[ ${#A} -gt 108 ] && ok "4.3 the agents' roots are longer than 108 bytes (${#A})" || no "4.3 long roots" "${#A}"
RC=0; for t in $TOOLS; do o=$("$C" "$B" agent tools add "$TP/base/$t" 2>&1) || { RC=$?; OUT=$o; }; done
want "4.4 bob: agent tools add <abs path> for each of the ten -> 0" 0 ''
for P in "$A" "$B"; do
  n=$(basename "$P")
  OUT=$("$C" "$P" agent tools ls -j 2>&1); RC=$?
  GOT=$(printf '%s\n' "$OUT" | python3 -I -c 'import json, sys; print(" ".join(sorted(json.loads(l)["name"] for l in sys.stdin if l.strip())))' 2>&1)
  [ $RC = 0 ] && [ "$GOT" = "index_view json_get json_ls list_dir mail_ls mail_send mail_show now read_file write_file" ] && ok "4.5 $n: agent tools ls -j -> the ten" || no "4.5 $n: tools ls -j" "rc=$RC: $GOT"
  DESC=$(printf '%s\n' "$OUT" | grep '"name": "now"' | python3 -I -c 'import json, sys; print(json.loads(sys.stdin.read())["description"])' 2>&1)
  [ "$DESC" = "$(python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["description"])' "$TP/base/now/tooldef.json")" ] \
    && ok "4.6 $n: the description sent to the model is the tooldef's" || no "4.6 $n: description" "$DESC"
done
tc "$A" now '{}'; want "4.7 tools call now -> UTC time" 0 "$TIME"
tc "$A" json_get '{"path": "d.json#/a/b/2"}'; want "4.8 tools call json_get with a relative path (from alice's cwd)" 0 '^\{"c":"x"\}$'
tc "$B" json_get "{\"path\": \"$D/d.json#/s\"}"; want "4.9 tools call json_get with an absolute path (bob)" 0 '^"hello"$'
tc "$A" json_ls '{"path": "d.json"}'; want "4.10 tools call json_ls" 0 '^object, 2 keys$'
tc "$A" index_view '{"path": "sub"}'; want "4.11 tools call index_view" 0 '^\[index\] sub/_index.json, 3 entries$'
tc "$A" json_get '{"path": "nope.json"}'; want "4.12 tools call json_get on a missing file -> 4 (it ran and failed)" 4 'error: FileMissing'
tc "$A" json_get '{"path": 3}'; [ "$RC" != 0 ] && [ "$RC" != 4 ] && ok "4.13 tools call json_get with path 3 -> not run (the agent checks inputSchema), rc $RC" || no "4.13 bad args not run" "rc=$RC: $OUT"
tc "$B" mail_ls '{}'; want "4.14a bob: mail_ls on an empty mailbox -> [no letters]" 0 '^\[no letters\]$'
tc "$A" mail_send "{\"to\": \"$B\", \"status\": \"REQUEST\", \"title\": \"hello there\", \"text\": \"line one\\nline two\", \"keep\": true}"
want "4.14 alice: mail_send to bob, REQUEST -> 0, last line the number" 0 '^[0-9]+$'
AN=$(printf '%s\n' "$OUT" | tail -1)
tc "$B" mail_ls '{}'; want "4.15 bob: mail_ls -> the letter: in, new, REQUEST, from alice, the title" 0 "^[0-9]+	in	new	REQUEST	$A	[^	]+	hello there$"
BN=$(printf '%s\n' "$OUT" | grep 'hello there' | cut -f1)
tc "$B" mail_ls '{"new": true}'; want "4.16 bob: mail_ls new -> it" 0 'hello there$'
tc "$B" mail_show "{\"n\": $BN, \"keep\": true}"; want "4.17 bob: mail_show n keep -> the title and the text" 0 'hello there'
printf '%s\n' "$OUT" | grep -q 'line two' && ok "4.18 mail_show prints the text" || no "4.18 mail_show text" "$OUT"
tc "$B" mail_ls '{"new": true}'; [ $RC = 0 ] && ! printf '%s\n' "$OUT" | grep -q 'hello there' && ok "4.19 after show keep it is seen, not new" || no "4.19 seen" "rc=$RC: $OUT"
tc "$B" mail_send "{\"re\": $BN, \"status\": \"DONE\", \"title\": \"done it\"}"; want "4.20 bob: mail_send re -> 0 (back to alice)" 0 '^[0-9]+$'
tc "$A" mail_ls '{"all": true}'; want "4.21 alice: mail_ls all -> bob's DONE" 0 "^[0-9]+	in	new	DONE	$B	[^	]+	done it$"
printf '%s\n' "$OUT" | grep -q "^$AN	out	" && ok "4.22 alice kept its own copy (keep: true)" || no "4.22 keep" "$OUT"
RN=$(printf '%s\n' "$OUT" | grep 'done it$' | cut -f1)
tc "$A" mail_show "{\"n\": $RN}"; want "4.23 alice: mail_show the reply -> re is its own letter" 0 "re: $AN"
tc "$A" mail_ls '{"all": true}'; [ $RC = 0 ] && ! printf '%s\n' "$OUT" | grep -q 'done it$' && ok "4.24 read without keep -> gone" || no "4.24 gone after reading" "rc=$RC: $OUT"
tc "$A" mail_show '{"n": 999}'; want "4.25 mail_show a number that is not there -> 4, the agent's English reason" 4 '.'
tc "$A" mail_send "{\"to\": \"$W/nobody\", \"status\": \"DONE\", \"title\": \"t\"}"; want "4.26 mail_send to a root that is no agent -> 4" 4 '.'
tc "$A" mail_ls '{"n": 1}'; want "4.27 mail_ls n 1 -> at most one line" 0 '.'
[ "$(printf '%s\n' "$OUT" | grep -c .)" -le 1 ] && ok "4.28 mail_ls n 1 printed one line" || no "4.28 mail_ls n 1" "$OUT"
OUT=$("$C" "$A" agent ask 'use now {}' 2>&1); RC=$?
want "4.29 the model calls now (fake model: use now {})" 0 'tool results: [0-9]{4}-[0-9]{2}-[0-9]{2}T'
OUT=$("$C" "$A" agent ask 'use json_get {"path": "d.json#/s"}' 2>&1); RC=$?
want "4.30 the model calls json_get (relative path from alice's cwd)" 0 'tool results: "hello"'
OUT=$("$C" "$A" agent ask "use mail_send {\"to\": \"$B\", \"status\": \"PROGRESS\", \"title\": \"from the model\"}" 2>&1); RC=$?
want "4.31 the model calls mail_send" 0 'tool results: [0-9]+'
tc "$B" mail_ls '{"new": true}'; want "4.32 bob got the model's letter, from alice" 0 "	PROGRESS	$A	[^	]+	from the model$"

# no aos to call: neither $AOS_HOME/bin/aos nor aos on PATH -> the mail tools say AosMissing
NOAOS=$W/noaos; mkdir -p "$NOAOS"; ln -s "$(command -v python3)" "$NOAOS/python3"
OUT=$(cd "$D" && printf '{}' | env -i PATH="$NOAOS" AOS_AGENT_SELF="$A" "$TP/base/mail_ls/.exec" 2>&1); RC=$?
want "4.33 no AOS_HOME and no aos on PATH: mail_ls -> AosMissing" 1 '^mail_ls: error: AosMissing '

# replying to a letter already read and gone (user 12-10 paragraph 360; mail rule 7's way: --to, and "re" in the -j JSON)
tc "$A" mail_send "{\"to\": \"$B\", \"status\": \"REQUEST\", \"title\": \"read and gone\", \"keep\": true}"; GN=$(printf '%s\n' "$OUT" | tail -1)
want "4.38 alice: mail_send REQUEST to bob, kept (its number there is the letter's id)" 0 '^[0-9]+$'
BG=$("$C" "$B" agent mail ls 2>&1 | grep 'read and gone$' | cut -f1)
tc "$B" mail_show "{\"n\": $BG}"; want "4.39 bob: mail_show it without keep -> shows its id: and from: lines (then it is gone)" 0 "^id: $GN$"
printf '%s\n' "$OUT" | grep -q "^from: $A$" && ok "4.40 ... and from: alice" || no "4.40 from line" "$OUT"
tc "$B" mail_send "{\"re\": $BG, \"status\": \"DONE\", \"title\": \"late\"}"
want "4.41 bob: mail_send re to the gone letter -> 4, and a line telling the model to give to and re_id" 4 '^mail_send: a letter read without keep is gone: to answer it, give "to" \(its "from:" line\) and "re_id"' 
tc "$B" mail_send "{\"to\": \"$A\", \"re_id\": $GN, \"status\": \"DONE\", \"title\": \"answered gone\"}"; want "4.42 bob: mail_send to + re_id -> 0" 0 '^[0-9]+$'
RG=$("$C" "$A" agent mail ls 2>&1 | grep 'answered gone$' | cut -f1)
tc "$A" mail_show "{\"n\": $RG}"; want "4.43 alice gets it with re = her letter, and sees which one it answers" 0 "^re letter: #$GN read and gone$"
printf '%s\n' "$OUT" | grep -q "^re: $GN$" && ok "4.44 ... re: $GN" || no "4.44 re line" "$OUT"
tc "$B" mail_send "{\"to\": \"$A\", \"re\": 999, \"status\": \"DONE\", \"title\": \"t\"}"; want "4.45 mail_send to + re with a number not there -> 4, the same hint" 4 '^mail_send: a letter read without keep is gone'
OUT=$("$C" "$B" agent ask "use mail_send {\"to\": \"$A\", \"re_id\": $GN, \"status\": \"FAILED\", \"title\": \"model re_id\"}" 2>&1); RC=$?
want "4.46 the model calls mail_send with to + re_id" 0 'tool results: [0-9]+'
tc "$A" mail_ls '{"new": true}'; want "4.47 alice got the model's reply" 0 "	FAILED	$B	[^	]+	model re_id$"
# mail 0.5.0 (user 12-12 paragraph 451): topic, which matter a letter is about
tc "$A" mail_send "{\"to\": \"$B\", \"status\": \"REQUEST\", \"title\": \"on topic\", \"topic\": \"line-x\"}"; want "4.48 alice: mail_send with a topic -> 0" 0 '^[0-9]+$'
tc "$B" mail_ls '{"topic": "line-x"}'; want "4.49 bob: mail_ls topic -> only that one, the topic a column after the title" 0 "^[0-9]+	in	new	REQUEST	$A	[^	]+	on topic	line-x$"
[ "$(printf '%s\n' "$OUT" | grep -c .)" = 1 ] && ok "4.50 ... (one line)" || no "4.50 mail_ls topic one line" "$OUT"
TN=$(printf '%s\n' "$OUT" | cut -f1)
tc "$B" mail_send "{\"re\": $TN, \"status\": \"DONE\", \"title\": \"topic kept\"}"; want "4.51 bob: mail_send re to it, no topic -> 0" 0 '^[0-9]+$'
tc "$A" mail_ls '{"topic": "line-x"}'; want "4.52 alice: the reply kept the topic" 0 "	DONE	$B	[^	]+	topic kept	line-x$"
tc "$A" mail_ls '{"topic": "no-such"}'; want "4.53 mail_ls with a topic nobody uses -> [no letters]" 0 '^\[no letters\]$'
tc "$A" mail_send "{\"to\": \"$B\", \"status\": \"DONE\", \"title\": \"t\", \"topic\": \"$(printf 'x%.0s' $(seq 81))\"}"; [ "$RC" != 0 ] && ok "4.54 mail_send with a topic longer than 80 -> not sent, rc $RC" || no "4.54 long topic" "rc=$RC: $OUT"
# mail 0.6.0 (user 12-12 paragraph 453): no TAB or other control character in a topic; the mailbox's English comes back as it is
tc "$B" mail_ls '{"all": true}'; NB=$(printf '%s\n' "$OUT" | grep -c .)
tc "$A" mail_send "{\"to\": \"$B\", \"status\": \"DONE\", \"title\": \"t\", \"topic\": \"a\\tb\"}"; [ "$RC" != 0 ] && printf '%s\n' "$OUT" | grep -q 'topic has a TAB or another control character.*nothing sent' && ok "4.55 mail_send with a TAB in the topic -> not sent, rc $RC, the mailbox's why" || no "4.55 TAB topic" "rc=$RC: $OUT"
tc "$B" mail_ls '{"all": true}'; [ "$(printf '%s\n' "$OUT" | grep -c .)" = "$NB" ] && ok "4.56 ... bob got nothing more ($NB letters)" || no "4.56 TAB topic got" "want $NB: $OUT"
tc "$A" mail_send "{\"to\": \"$B\", \"status\": \"DONE\", \"title\": \"a\\tb\"}"; [ "$RC" != 0 ] && printf '%s\n' "$OUT" | grep -q 'title has a TAB or another control character.*nothing sent' && ok "4.57 mail_send with a TAB in the title -> not sent, rc $RC, the mailbox's why (mail 0.7.0)" || no "4.57 TAB title" "rc=$RC: $OUT"
tc "$B" mail_ls '{"all": true}'; [ "$(printf '%s\n' "$OUT" | grep -c .)" = "$NB" ] && ok "4.58 ... bob got nothing more ($NB letters)" || no "4.58 TAB title got" "want $NB: $OUT"

. "$PACK/test-files.sh"      # 4f: read_file, list_dir, write_file (by hand, then through alice, bob and the fake model)

echo; echo "# 5. stop"
for p in "$A" "$B"; do "$C" "$K" kernel kill "$(basename "$p")" >/dev/null 2>&1; done
kill "$KPID" 2>/dev/null
waitfor '! kill -0 "$KPID" 2>/dev/null' 300 && ok "5.1 the kernel ended" || no "5.1 the kernel ended"
KPID=
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 300 && ok "5.2 no process left with the scratch folder in its command line" || no "5.2 no process left" "$(pgrep -af -- "$W")"
AFTER=$(snap)
[ "$BEFORE" = "$AFTER" ] && ok "5.3 the pack's copy is the same after the run: no __pycache__, nothing written" \
  || no "5.3 the pack's copy unchanged" "$(diff <(printf '%s\n' "$BEFORE") <(printf '%s\n' "$AFTER") | head -5)"
BUGS=$(grep -rh '^Traceback' "$W" --include='*log' --include='*.out' 2>/dev/null | head -3)
[ -z "$BUGS" ] && ok "5.4 no Traceback in the logs" || no "5.4 no Traceback in the logs" "$BUGS"

# 7. lualib (lualib/test.sh: Lua tables -> aos folders): run on its own, indented, its PASS/FAIL added to the TOTAL below.
# The Luas are found on PATH as left by nocli_path above: a Lua sharing a folder with a model CLI is gone, and lualib's
# item 0.2 fails if no Lua is left (as python3 is kept on PATH by nocli.sh's NEEDED list, a Lua must be too)
echo; echo "# 7. lualib (lualib/test.sh; added to the TOTAL)"
if [ -x "$PACK/lualib/test.sh" ]; then
  "$PACK/lualib/test.sh" "$PROTO" "$SCR" > "$W/lualib.out" 2>&1; sed 's/^/  /' "$W/lualib.out"
  LT=$(grep '^TOTAL: ' "$W/lualib.out" | tail -1)
  if [ -n "$LT" ]; then set -- $LT; PASS=$((PASS+$2)); FAIL=$((FAIL+$4)); else no "7.1 lualib/test.sh printed no TOTAL line"; fi
else no "7.1 no $PACK/lualib/test.sh"; fi

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"

# 6. p9ft, the FUSE tree (p9ft/test.sh): its own count, indented, not in the TOTAL above
echo; echo "# 6. p9ft (p9ft/test.sh; counted on its own)"
if [ -x "$PACK/p9ft/test.sh" ]; then
  "$PACK/p9ft/test.sh" "$W/p9ft" "$PROTO" 2>&1 | sed 's/^/  /'; P9RC=${PIPESTATUS[0]}
else echo "  SKIP: no $PACK/p9ft/test.sh"; P9RC=0; fi
[ "$FAIL" = 0 ] && [ "$P9RC" = 0 ]
