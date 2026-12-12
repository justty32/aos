#!/bin/bash
# test.sh: checks proto9/tool/lualib (aos.lua and aos-lua) from a copy in a scratch folder -- on each of lua5.4, lua, luajit, lua5.1 (one not installed is a SKIP; at least one must be there): every kind of content, show against what build wrote, modes, link targets and bytes, odd names, every refusal and its message, force and the marker file, no half-built folder after a failure, the JSON encoder against python3, the three examples; then the agent source folders it makes, read by the agent-1207 prototype (S agent llm/system/tools ls/hook ls, a one-shot ask) and started by its kernel with the fake model. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL".
# usage: proto9/tool/lualib/test.sh [PROTO [SCRATCH]] > out.txt 2>&1
#   PROTO   the agent-1207 prototype (kernel, agent-src, fake-llm; its ../../aos is the aos command); default: the one next to this pack
#   SCRATCH where to make test-<time>-XXXX/ (removed at the end when nothing failed); default: ~/.aos/scratch/lualib
# Needs no network and no real model; starts one kernel and kills only what it started.
case $0 in */*) H0=$0;; *) H0=./$0;; esac
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }
PROTO0=${1:-${H0%/*}/../../experiments/agent-1207}
. "$PROTO0/tests/nocli.sh" && nocli_path lualib/test.sh || exit 2     # no real claude, codex or pi on PATH (first, before any outside command)
[ -n "${LUALIB_TEST_CAPPED:-}" ] || LUALIB_TEST_CAPPED=1 exec timeout -k 10 300 "$H0" "$@"
for v in $(env | grep -o '^AOS[0-9]*_[A-Za-z0-9_]*'); do unset "$v"; done      # AOS_* and AOS9_*, also AOS_HOME
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
umask 022
if [ $# -gt 2 ]; then echo "usage: test.sh [PROTO [SCRATCH]]"; exit 2; fi
PACK=$(cd "$(dirname "$(realpath "$0")")" && pwd)
PROTO=$(cd "$PROTO0" 2>/dev/null && pwd) || { echo "error: test.sh: no folder $PROTO0"; exit 2; }
for x in kernel agent-src fake-llm; do [ -x "$PROTO/$x" ] || { echo "error: test.sh: $PROTO/$x is missing (PROTO must be the agent-1207 prototype)"; exit 2; }; done
AOSD=$(cd "$PROTO/../../aos" 2>/dev/null && pwd) || { echo "error: test.sh: no $PROTO/../../aos (the aos command)"; exit 2; }
SCR=${2:-$HOME/.aos/scratch/lualib}
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%Y%m%d-%H%M%S)-XXXX") && W=$(cd "$W" && pwd) || exit 2
nocli_scratch lualib/test.sh "$W" || { rmdir "$W"; exit 2; }
echo "scratch: $W"
PASS=0; FAIL=0; KPID=
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
c() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else no "$n"; fi; }
want() { if [ "$RC" = "$2" ] && printf '%s\n' "$OUT" | grep -Eq -- "$3"; then ok "$1"; else no "$1" "rc=$RC: $(printf '%s' "$OUT" | head -3 | tr '\n' '|')"; fi; }
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
cleanup() { [ -n "$KPID" ] && kill "$KPID" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
snap() { find "$1" -printf '%P %y %m %s %l\n' | LC_ALL=C sort; }

echo "# 0. a copy of the pack outside the repo"
TP=$W/pack
mkdir -p "$TP" && cp -R "$PACK/." "$TP/" && ok "0.1 copied lualib to the scratch folder" || no "0.1 copy the pack"
A=$TP/aos-lua
BEFORE=$(snap "$TP")
mkdir -p "$W/bin"; printf '#!/bin/sh\nexec "%s" req "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/rq"; chmod +x "$W/bin/rq"; RQ=$W/bin/rq
# a fake AOS_HOME whose lib/agent-1207 is the prototype (what aos.agent links .exec to)
H=$W/home; mkdir -p "$H/lib" && ln -s "$PROTO" "$H/lib/agent-1207"

# tree DIR: what is in DIR in aos.show's format (depth first, names sorted by bytes; path TAB kind TAB size|target [TAB mode])
cat > "$W/tree.py" <<'EOF'
import os, stat, sys
def walk(root, rel):
    for name in sorted(os.listdir(os.path.join(root, rel) if rel else root), key=os.fsencode):
        p = os.path.join(rel, name) if rel else name
        full = os.path.join(root, p)
        st = os.lstat(full)
        if stat.S_ISLNK(st.st_mode):
            print(p + "\tlink\t" + os.readlink(full))
        elif stat.S_ISDIR(st.st_mode):
            print(p + "\tdir"); walk(root, p)
        else:
            m = stat.S_IMODE(st.st_mode)
            line = p + "\t" + ("exec" if m & 0o111 else "file") + "\t" + str(st.st_size)
            if m not in (0o644, 0o755): line += "\t%04o" % m
            print(line)
walk(sys.argv[1], "")
EOF
tree() { python3 -I "$W/tree.py" "$1"; }
# jcheck FILE PYEXPR: python3 loads FILE as JSON into v and checks the expression
jcheck() { python3 -I -c 'import json, sys; v = json.load(open(sys.argv[1], encoding="utf-8")); sys.exit(0 if eval(sys.argv[2]) else 1)' "$1" "$2"; }

LUAS=
for L in lua5.4 lua luajit lua5.1; do
  if command -v "$L" > /dev/null 2>&1; then LUAS="$LUAS $L"; else echo "SKIP $L: not on PATH"; fi
done
[ -n "$LUAS" ] && ok "0.2 at least one Lua on PATH:$LUAS" || no "0.2 no Lua on PATH (lua5.4, lua, luajit, lua5.1; a Lua that shares a PATH folder with a model CLI was dropped by nocli.sh)"

# lx NAME: run $D/NAME.lua (written before) with aos-lua --lua $L in $D; sets OUT (stdout+stderr) and RC
lx() { OUT=$(cd "$D" && "$A" --lua "$L" "$@" 2>&1); RC=$?; }
# lc CODE...: write CODE to $D/case.lua and run it
lc() { printf '%s\n' "$1" > "$D/case.lua"; shift; lx case.lua "$@"; }
# rej NAME CODE REGEX: CODE must fail (rc 1) with an aos-lua error line matching REGEX
rej() { lc "local aos = require 'aos'; $2"; want "$L: $1" 1 "^aos-lua: aos: .*$3"; }

for L in $LUAS; do
D=$W/$L; mkdir -p "$D"; cd "$D" || exit 2
echo; echo "# 1. [$L] every kind of content"
mkdir -p src/sub && printf '#!/bin/sh\necho copied\n' > src/run.sh && chmod 755 src/run.sh && printf 'data' > src/sub/d.txt && chmod 600 src/sub/d.txt \
  && ln -s run.sh src/inner-link && ln -s src/run.sh src-link
cat > kinds.lua <<'EOF'
local aos = require "aos"
local t = aos.dir {
  plain = "line one\nline two",
  ["with-nl"] = "ends\n",
  empty = "",
  bin = "\0\1\2\255",
  secret = aos.file { text = "s", mode = "600" },
  ro = aos.file { text = "r", mode = "0444" },
  run = aos.exec "#!/bin/sh\necho run\n",
  run700 = aos.exec { text = "#!/bin/sh\necho 7\n", mode = "0700" },
  one = aos.cmd "echo one",
  argv = aos.cmd { "printf", "%s|", "a b", "it's", "$HOME" },
  ln = aos.link "../somewhere else",
  sub = { deeper = { leaf = "leaf\n" }, aos.meta { ext = { "x" } } },
  nested = aos.dir { a = "a" },
  aos.tool { name = "t-1", description = "A tool.", exec = aos.cmd "cat" },
}
io.write(aos.show(t))
aos.build(t, arg[1])
EOF
lx kinds.lua out-kinds; want "1.1 kinds.lua builds (rc 0)" 0 ''
printf '%s\n' "$OUT" > show-kinds.txt
tree out-kinds > tree-kinds.txt
cmp -s show-kinds.txt tree-kinds.txt && ok "$L: 1.2 aos.show prints exactly what build wrote (paths, kinds, sizes, link targets, modes)" || no "$L: 1.2 show = build" "$(diff show-kinds.txt tree-kinds.txt | head -5 | tr '\n' '|')"
c "$L: 1.3 a string is the file's bytes as given (no newline added)" bash -c '[ "$(od -An -c out-kinds/plain | tr -s " ")" = "$(printf "line one\nline two" | od -An -c | tr -s " ")" ]'
c "$L: 1.4 ... a trailing newline kept as given, an empty string an empty file" bash -c 'printf "ends\n" | cmp -s - out-kinds/with-nl && [ -f out-kinds/empty ] && [ ! -s out-kinds/empty ]'
c "$L: 1.5 ... binary bytes (NUL, 0xff) kept" bash -c 'printf "\0\1\2\377" | cmp -s - out-kinds/bin'
c "$L: 1.6 modes: plain 644, aos.file mode 600 and 0444, aos.exec 755, mode 0700, cmd 755, folders 755" bash -c '[ "$(stat -c %a out-kinds/plain out-kinds/secret out-kinds/ro out-kinds/run out-kinds/run700 out-kinds/one out-kinds out-kinds/sub/deeper | tr "\n" " ")" = "644 600 444 755 700 755 755 755 " ]'
c "$L: 1.7 aos.link: a symbolic link with the target as written" bash -c '[ -L out-kinds/ln ] && [ "$(readlink out-kinds/ln)" = "../somewhere else" ]'
c "$L: 1.8 aos.cmd string: #!/bin/sh + exec <cmd> \"\$@\"" bash -c '[ "$(cat out-kinds/one)" = "$(printf "#!/bin/sh\nexec echo one \"\$@\"")" ] && [ "$(out-kinds/one x)" = "one x" ]'
c "$L: 1.9 aos.cmd list: each word quoted (space, quote, \$ untouched)" bash -c '[ "$(out-kinds/argv)" = "a b|it'"'"'s|\$HOME|" ]'
c "$L: 1.10 aos.meta: .aosm is {\"meta\": \"meta.json\"}, meta.json the object (ext-common rule 5)" bash -c 'printf "{\"meta\": \"meta.json\"}\n" | cmp -s - out-kinds/sub/.aosm && printf "{\"ext\": [\"x\"]}\n" | cmp -s - out-kinds/sub/meta.json'
c "$L: 1.11 an aos.tool without a key is named by its tool name: .exec (755) + tooldef.json" bash -c '[ -x out-kinds/t-1/.exec ] && [ -f out-kinds/t-1/tooldef.json ]'
jcheck out-kinds/t-1/tooldef.json 'v == {"name": "t-1", "description": "A tool.", "inputSchema": {"type": "object", "properties": {}}}' \
  && ok "$L: 1.12 tooldef.json parses (python3) and is right; no input -> an object schema with no properties" || no "$L: 1.12 tooldef.json" "$(cat out-kinds/t-1/tooldef.json)"
OUT=$(printf '{"a":1}' | out-kinds/t-1/.exec 2>&1); RC=$?; want "$L: 1.13 the tool runs (stdin in, stdout out)" 0 '^\{"a":1\}$'
c "$L: 1.14 the marker .aos-lua-built is at the top (and in the show)" bash -c '[ -f out-kinds/.aos-lua-built ] && grep -q "^\.aos-lua-built	file	" show-kinds.txt'
c "$L: 1.15 nothing else left next to it (no temp folder)" bash -c '[ "$(ls -A | grep -c aos-lua-tmp)" = 0 ]'
cat > copy.lua <<'EOF'
local aos = require "aos"
aos.build(aos.dir { f = aos.copy "src/run.sh", d = aos.copy "src", l = aos.copy "src-link", r = aos.copy(arg[2] .. "/src/sub/d.txt") }, arg[1])
EOF
lx copy.lua out-copy "$D"; want "$L: 1.16 aos.copy of a file, a folder, a link, an absolute path -> rc 0" 0 ''
c "$L: 1.17 copied file: same bytes, executable kept" bash -c 'cmp -s src/run.sh out-copy/f && [ "$(stat -c %a out-copy/f)" = 755 ]'
c "$L: 1.18 copied folder: modes kept (600), a link inside stays a link with the same target" bash -c '[ "$(stat -c %a out-copy/d/sub/d.txt)" = 600 ] && [ -L out-copy/d/inner-link ] && [ "$(readlink out-copy/d/inner-link)" = run.sh ]'
c "$L: 1.19 a link given as the source is followed (a plain file comes out)" bash -c '[ ! -L out-copy/l ] && cmp -s src/run.sh out-copy/l'
c "$L: 1.20 relative copy sources are from the .lua file's folder (aos.here), not the cwd" bash -c 'mkdir -p ../elsewhere-'"$L"' && cd ../elsewhere-'"$L"' && "$0" --lua "$1" "$2/copy.lua" out-copy2 "$2" > /dev/null 2>&1; cmp -s "$2/src/run.sh" out-copy2/f' "$A" "$L" "$D"
cat > add.lua <<'EOF'
local aos = require "aos"
local d = aos.dir { a = { b = "x" } }
d:add("a/c/d.txt", "deep"):add("e", aos.link "a")
d:add("m", aos.meta { k = 1 })
io.write(aos.show(d))
EOF
lx add.lua; want "$L: 1.21 d:add makes the folders on the way, chains, puts a meta in a folder" 0 '^a/c/d\.txt	file	4$'
printf '%s\n' "$OUT" | grep -q '^m/\.aosm	file	22$' && printf '%s\n' "$OUT" | grep -q '^e	link	a$' && ok "$L: 1.22 ... (m/.aosm, e -> a)" || no "$L: 1.22 add" "$OUT"

echo; echo "# 2. [$L] odd names"
cat > odd.lua <<'EOF'
local aos = require "aos"
local long = string.rep("n", 255)
local t = aos.dir {
  ["has space"] = "1", ["it's"] = "2", ["$HOME"] = "3", ["中文名"] = "4", ["-dash"] = "5", [long] = "6",
  ["back\\slash"] = "7", ["star*?[x]"] = "8", ['dq"'] = "9", ["`tick`"] = "10", ["semi;rm -rf x"] = "11",
  lnk = aos.link "it's $HOME -x",
  cp = aos.copy "o d'd $x",
}
aos.build(t, arg[1])
io.write(aos.show(t))
EOF
mkdir -p "o d'd \$x"; printf 'odd' > "o d'd \$x/f"
for out in "-out dash" "o'ut \$HOME" "$(printf 'nl\nout')" "中文 夾"; do
  lx odd.lua "$out"; [ "$RC" = 0 ] && [ -d "$out" ] || no "$L: 2.1 build into [$out]" "$OUT"
done
lx odd.lua "-out dash"; RC0=$RC
c "$L: 2.1 build into paths with a leading -, a quote and \$, a newline, CJK: all made" bash -c '[ -d "./-out dash" ] && [ -d "o'"'"'ut \$HOME" ] && [ -d "$(printf "nl\nout")" ] && [ -d "中文 夾" ]'
tree "中文 夾" > tree-odd.txt; printf '%s\n' "$OUT" > /dev/null
lx odd.lua "odd-show"; printf '%s\n' "$OUT" > show-odd.txt
cmp -s <(grep -v '	copy	' show-odd.txt) <(grep -v '^cp/\|^cp	' tree-odd.txt) && ok "$L: 2.2 show = build with every odd name (space, ', \$, CJK, leading -, 255 bytes, \\, glob, \", \`, ;)" || no "$L: 2.2 odd show" "$(diff <(grep -v '	copy	' show-odd.txt) <(grep -v '^cp/\|^cp	' tree-odd.txt) | head -4 | tr '\n' '|')"
c "$L: 2.3 the odd files hold the right bytes" bash -c 'd="中文 夾"; [ "$(cat "$d/has space")$(cat "$d/it'"'"'s")$(cat "$d/\$HOME")$(cat "$d/中文名")$(cat "$d/-dash")$(cat "$d/$(printf "n%.0s" $(seq 255))")" = 123456 ] && [ "$(cat "$d/back\\slash")$(cat "$d/star*?[x]")$(cat "$d/dq\"")$(cat "$d/\`tick\`")$(cat "$d/semi;rm -rf x")" = 7891011 ]'
c "$L: 2.4 a link target with a quote, \$ and a leading-dash word kept as written" bash -c '[ "$(readlink "中文 夾/lnk")" = "it'"'"'s \$HOME -x" ]'
c "$L: 2.5 a copy source with a space, quote and \$" bash -c '[ "$(cat "中文 夾/cp/f")" = odd ]'
c "$L: 2.6 nothing ran from a name (no file x was removed or made by the ; name)" bash -c '[ ! -e x ] && [ ! -e "$HOME/x-aos-lua" ]'

echo; echo "# 3. [$L] refusals (each says what and why)"
rej "3.1 empty name" 'aos.dir { [""] = "x" }' 'empty name'
rej "3.2 name ." 'aos.dir { ["."] = "x" }' 'the name \. is not allowed'
rej "3.3 name .." 'aos.dir { [".."] = "x" }' 'the name \.\. is not allowed'
rej "3.4 name with /" 'aos.dir { ["a/b"] = "x" }' 'the name a/b has a /'
rej "3.5 name with NUL" 'aos.dir { ["a\0b"] = "x" }' 'has a NUL byte'
rej "3.6 name with a newline" 'aos.dir { ["a\nb"] = "x" }' 'has a control character'
rej "3.7 name of 256 bytes" 'aos.dir { [string.rep("n", 256)] = "x" }' 'is 256 bytes long, at most 255'
rej "3.8 add: a name already there" 'local d = aos.dir { a = { b = "x" } }; d:add("a/b", "y")' 'add a/b: b is already there'
rej "3.9 add: through a file" 'local d = aos.dir { a = "x" }; d:add("a/b", "y")' 'a is there and is not a folder'
rej "3.10 add: an empty part (a//b)" 'aos.dir {}:add("a//b", "y")' 'empty name'
rej "3.11 a number as content" 'aos.dir { a = 3 }' 'cannot make a file or folder from a number'
rej "3.12 an item without a name" 'aos.dir { "x" }' 'item 1 has no name'
rej "3.13 aos.file mode as a number" 'aos.file { text = "x", mode = 644 }' 'mode must be a string of octal digits'
rej "3.14 aos.file mode 4755 (more than 0777)" 'aos.file { text = "x", mode = "4755" }' 'mode must be'
rej "3.15 aos.file unknown key" 'aos.file { text = "x", modes = "644" }' 'aos.file: unknown key modes'
rej "3.16 aos.link empty" 'aos.link ""' 'aos.link needs a non-empty string'
rej "3.17 aos.link with a newline" 'aos.link "a\nb"' 'has a control character'
rej "3.18 aos.cmd two lines" 'aos.cmd "a\nb"' 'must be one line'
rej "3.19 aos.cmd empty" 'aos.cmd "  "' 'empty command'
rej "3.20 aos.copy NUL" 'aos.copy "a\0b"' 'NUL byte'
rej "3.21 a program string without #!" 'aos.tool { name = "t", exec = "tools/x.sh" }' 'must start with #!'
rej "3.22 tool name with a space" 'aos.tool { name = "a b", exec = aos.cmd "true" }' 'name must be 1-64 English letters'
rej "3.23 tool name of 65" 'aos.tool { name = string.rep("a", 65), exec = aos.cmd "true" }' 'name must be 1-64'
rej "3.24 tool without exec" 'aos.tool { name = "t" }' 'exec is missing'
rej "3.25 two tools of the same name in a folder" 'aos.dir { aos.tool { name = "t", exec = aos.cmd "true" }, t = "x" }' 't is there twice'
rej "3.26 .aosm twice (two metas)" 'aos.dir { aos.meta {}, aos.meta {} }' '\.aosm is there twice'
rej "3.27 the marker name at the top" 'aos.build({ [".aos-lua-built"] = "x" }, "o")' 'aos.build o: \.aos-lua-built at the top is aos.build.s own marker'
rej "3.28 build: unknown option" 'aos.build({}, "o", { forse = true })' 'aos.build: unknown key forse'
rej "3.29 build: no path" 'aos.build({})' 'the path must be a non-empty string'
rej "3.30 JSON NaN" 'aos.json { 0/0 }' 'JSON has no NaN or infinity'
rej "3.31 JSON infinity" 'aos.json { a = math.huge }' 'JSON has no NaN or infinity'
rej "3.32 JSON list and keys mixed" 'aos.json { 1, a = 2 }' 'both list items and string keys'
rej "3.33 JSON list with a hole" 'aos.json { [1] = 1, [3] = 3 }' 'a JSON key must be a string'
rej "3.34 JSON a table in itself" 'local t = {}; t.t = t; aos.json(t)' 'the table contains itself'
rej "3.35 JSON a function" 'aos.json { f = print }' 'JSON cannot hold a function'
rej "3.36 JSON a folder node inside" 'aos.json { aos.dir {} }' 'a folder or file node cannot go inside JSON'
rej "3.37 agent: no runtime and no AOS_HOME" 'aos.agent { llm = "x" }' 'no runtime: give runtime = .* or set AOS_HOME'
rej "3.38 agent: a relative runtime" 'aos.agent { runtime = "lib/agent-1207", llm = "x" }' 'runtime must be an absolute path'
rej "3.39 agent: no llm and no track" 'aos.show(aos.agent { runtime = "/r" })' 'llm is missing'
rej "3.40 agent: llm and tracks together" 'local a = aos.agent { runtime = "/r", llm = "m" }; a:track { name = "t", weight = 1, run = aos.cmd "true" }; aos.show(a)' 'llm = \.\.\. and tracks together: .* a:track\{ name = "llm"'
rej "3.41 agent: llm of two lines" 'aos.agent { runtime = "/r", llm = "a\nb" }' 'llm must be one line'
rej "3.42 agent: pick other than priority or random" 'aos.agent { runtime = "/r", llm = "m", pick = "best" }' 'pick must be "priority" or "random"'
rej "3.43 agent: unknown key" 'aos.agent { runtime = "/r", llm = "m", toolz = {} }' 'aos.agent: unknown key toolz'
rej "3.44 agent: llm_timeout 0" 'aos.agent { runtime = "/r", llm = "m", llm_timeout = 0 }' 'llm_timeout must be a finite positive number'
rej "3.45 agent: hook kind other than notify/blockable" 'aos.agent { runtime = "/r", llm = "m", hooks = { done = { sometimes = {} } } }' 'sometimes is not notify or blockable'
rej "3.46 agent: a tool without a name in the list" 'aos.agent { runtime = "/r", llm = "m", tools = { aos.cmd "true" } }' 'tools item 1 needs a name'
rej "3.47 agent: two tools of the same name" 'aos.agent { runtime = "/r", llm = "m", tools = { "/a/x", "/b/x" } }' 'x is there twice'
rej "3.48 agent: a:add over the made agent/llm" 'local a = aos.agent { runtime = "/r", llm = "m" }; a:add("agent/llm", "z\n"); aos.show(a)' 'llm is there twice'
TR='local a = aos.agent { runtime = "/r" };'
rej "3.49 track: weight negative" "$TR"' a:track { name = "t", weight = -1, run = aos.cmd "true" }' 'weight must be a finite non-negative number'
rej "3.50 track: weight NaN" "$TR"' a:track { name = "t", weight = 0/0, run = aos.cmd "true" }' 'weight must be a finite non-negative'
rej "3.51 track: weight infinite" "$TR"' a:track { name = "t", weight = math.huge, run = aos.cmd "true" }' 'weight must be a finite'
rej "3.52 track: weight a string" "$TR"' a:track { name = "t", weight = "9", run = aos.cmd "true" }' 'weight must be a finite non-negative number, not 9'
rej "3.53 track: weight missing" "$TR"' a:track { name = "t", run = aos.cmd "true" }' 'weight must be'
rej "3.54 track: name with /" "$TR"' a:track { name = "a/b", weight = 1, run = aos.cmd "true" }' 'the name a/b has a /'
rej "3.55 track: name missing" "$TR"' a:track { weight = 1, run = aos.cmd "true" }' 'a name must be a string, not a nil'
rej "3.56 track: the same name twice" "$TR"' a:track { name = "t", weight = 1, run = aos.cmd "true" }; a:track { name = "t", weight = 2, llm = "m" }' 'track t: a track of that name is already there'
rej "3.57 track: run and llm both" "$TR"' a:track { name = "t", weight = 1, run = aos.cmd "true", llm = "m" }' 'give exactly one of run .* and llm'
rej "3.58 track: neither run nor llm" "$TR"' a:track { name = "t", weight = 1 }' 'give exactly one of run'
rej "3.59 track: when and when_exec both" "$TR"' a:track { name = "t", weight = 1, when = "x", when_exec = aos.cmd "true", llm = "m" }' 'give when .* or when_exec .*, not both'
rej "3.60 track: when as a program (goes in when_exec)" "$TR"' a:track { name = "t", weight = 1, when = aos.cmd "true", llm = "m" }' 'when is a pattern string; a program goes in when_exec'
rej "3.61 track: when of two lines" "$TR"' a:track { name = "t", weight = 1, when = "a\nb", llm = "m" }' 'when must be one line'
rej "3.62 track: run as a path string" "$TR"' a:track { name = "t", weight = 1, run = "tracks/greet.sh" }' 'run: a program given as a string is the script itself and must start with #!'
rej "3.63 track: extra over weight" "$TR"' a:track { name = "t", weight = 1, llm = "m", extra = { weight = "2" } }' 'extra: weight is already there'
rej "3.64 track: extra of two lines" "$TR"' a:track { name = "t", weight = 1, llm = "m", extra = { ["when-step"] = "a\nb" } }' 'extra when-step must be one line'
rej "3.65 track: unknown key" "$TR"' a:track { name = "t", weight = 1, llm = "m", prio = 1 }' 'track: unknown key prio'
rej "3.66 track on a plain folder" 'aos.dir {}:track { name = "t", weight = 1, llm = "m" }' 'only an aos.agent folder has tracks'
rej "3.67 track: step other than first or any" "$TR"' a:track { name = "t", weight = 1, llm = "m", step = "last" }' 'step must be "first" or "any", not last'
rej "3.68 track: extra over when-step" "$TR"' a:track { name = "t", weight = 1, llm = "m", step = "first", extra = { ["when-step"] = "any" } }' 'extra: when-step is already there'
rej "3.69 agent: tracks listed in ext" 'aos.agent { runtime = "/r", ext = { "goal", "tracks" } }' 'ext: do not list tracks'
rej "3.70 agent: tracks_llm without a track" 'aos.show(aos.agent { runtime = "/r", llm = "m", tracks_llm = { seed = 1 } })' 'tracks_llm given but no track'
rej "3.71 agent: tracks_llm unknown option" 'aos.agent { runtime = "/r", tracks_llm = { sead = 1 } }' 'tracks_llm: unknown key sead'
rej "3.72 agent: tracks_llm seed not whole" 'aos.agent { runtime = "/r", tracks_llm = { seed = 1.5 } }' 'tracks_llm.seed must be a whole number'
rej "3.73 agent: tracks_llm run_timeout 0" 'aos.agent { runtime = "/r", tracks_llm = { run_timeout = 0 } }' 'tracks_llm.run_timeout must be a finite positive number'
rej "3.74 JSON: a number beyond 2^53 (lua 5.1 and luajit cannot hold it exactly)" 'aos.json { 2 ^ 53 + 2 }' 'beyond 2\^53, which lua 5.1 and luajit cannot hold exactly; write it as a string'
rej "3.75 JSON: 1e300 is beyond 2^53 too" 'aos.json { -1e300 }' 'beyond 2\^53'
rej "3.76 track: a weight beyond 2^53" "$TR"' a:track { name = "t", weight = 2 ^ 60, llm = "m" }' 'beyond 2\^53'

echo; echo "# 4. [$L] force and the marker file"
cat > v.lua <<'EOF'
local aos = require "aos"
local t = { v = arg[2] }
if arg[2] == "1" then t.old = "only in v1" end
aos.build(t, arg[1], { force = arg[3] == "force" })
EOF
lx v.lua out-v 1; want "$L: 4.1 first build" 0 ''
lx v.lua out-v 2; want "$L: 4.2 again without force -> refused, already there" 1 'aos\.build: out-v: already there \(force = true replaces only a folder aos\.build made\)'
c "$L: 4.3 ... and the folder is as it was" bash -c '[ "$(cat out-v/v)" = 1 ] && [ -f out-v/old ]'
lx v.lua out-v 2 force; want "$L: 4.4 again with force on a folder aos.build made -> replaced" 0 ''
c "$L: 4.5 ... as a whole: new content, the file only in v1 gone, the marker there, no .old or temp left" bash -c '[ "$(cat out-v/v)" = 2 ] && [ ! -e out-v/old ] && [ -f out-v/.aos-lua-built ] && [ "$(ls -A | grep -c "aos-lua-tmp")" = 0 ]'
mkdir -p mine && printf 'precious' > mine/keep && printf 'v' > mine/v; S0=$(snap mine)
lx v.lua mine 3 force; want "$L: 4.6 force on a folder without the marker -> refused, says so" 1 'mine: already there and has no \.aos-lua-built \(not made by aos\.build\); not replaced'
c "$L: 4.7 ... the folder without the marker is neither replaced nor removed (same files, same bytes)" bash -c '[ "$(cat mine/keep)" = precious ] && [ "$0" = "$(find mine -printf "%P %y %m %s %l\n" | LC_ALL=C sort)" ]' "$S0"
lx v.lua mine 3; want "$L: 4.8 ... and without force too" 1 'mine: already there'
c "$L: 4.9 ... still there" bash -c '[ "$(cat mine/keep)" = precious ]'
rm -f out-v/.aos-lua-built
lx v.lua out-v 4 force; want "$L: 4.10 a built folder whose marker was removed -> refused" 1 'has no \.aos-lua-built'
c "$L: 4.11 ... kept" bash -c '[ "$(cat out-v/v)" = 2 ]'
lx v.lua out-w 1; ln -s out-w wlink
lx v.lua wlink 5 force; want "$L: 4.12 force on a link to a built folder -> refused (a link)" 1 'already there and not a folder \(a link\)'
c "$L: 4.13 ... the link and the folder stay" bash -c '[ -L wlink ] && [ "$(cat out-w/v)" = 1 ]'
printf 'f' > afile; lx v.lua afile 6 force; want "$L: 4.14 force on a plain file -> refused" 1 'not a folder \(a file or other non-folder\)'
c "$L: 4.15 ... the file stays" bash -c '[ "$(cat afile)" = f ]'
mkdir -p fakemark && printf 'x' > fakemark/x && mkdir fakemark/.aos-lua-built
lx v.lua fakemark 7 force; want "$L: 4.16 a folder named .aos-lua-built is no marker -> refused" 1 'has no \.aos-lua-built'
c "$L: 4.17 ... kept" bash -c '[ -f fakemark/x ]'

echo; echo "# 5. [$L] a failure leaves nothing half made"
mkdir -p locked; chmod 555 locked
lx v.lua locked/out 1; want "$L: 5.1 the folder above not writable -> error, says it" 1 'locked/out: cannot make a temp folder in \./locked'
c "$L: 5.2 ... nothing in it" bash -c '[ -z "$(ls -A locked)" ]'
chmod 755 locked
lx v.lua nothere/out 1; want "$L: 5.3 the folder above not there -> error" 1 'nothere/out: the folder above \(\./nothere\) is not there'
c "$L: 5.4 ... not made" bash -c '[ ! -e nothere ]'
mkdir -p clean; cat > half.lua <<'EOF'
local aos = require "aos"
local t = { a = "a", b = { c = "c" }, z = aos.copy "no/such/source" }
aos.build(t, arg[1], { force = true })
EOF
lx half.lua clean/out; want "$L: 5.5 a copy source not there -> error naming it" 1 'clean/out: copy source not there: .*no/such/source \(for z\)'
c "$L: 5.6 ... nothing left in the folder above (no out, no temp)" bash -c '[ -z "$(ls -A clean)" ]'
lx v.lua clean/out 1
lx half.lua clean/out; want "$L: 5.7 the same over a built folder with force -> error" 1 'copy source not there'
c "$L: 5.8 ... the old folder is untouched, no temp or .old left" bash -c '[ "$(cat clean/out/v)" = 1 ] && [ "$(ls -A clean)" = out ]'
mkdir -p unread && printf 'x' > unread/f && chmod 000 unread/f
printf 'local aos = require "aos"; aos.build({ a = "a", u = aos.copy "unread/f" }, arg[1])\n' > half2.lua
lx half2.lua clean/out2
if [ "$(id -u)" = 0 ]; then ok "$L: 5.9 (root reads anything: skipped)"; else want "$L: 5.9 a copy source that cannot be read -> error" 1 'cannot copy .*unread/f to u'; fi
c "$L: 5.10 ... nothing left" bash -c '[ "$(ls -A clean)" = out ]'
chmod 644 unread/f

echo; echo "# 6. [$L] JSON"
cat > json.lua <<'EOF'
local aos = require "aos"
local cases = {
  esc = { s = "q\" b\\ n\n t\t r\r b\b f\f c\1\31 del\127 中 /" },
  nested = { a = { b = { c = { 1, { d = true } } } }, e = false, n = aos.null },
  empties = { obj = {}, arr = aos.array {}, obj2 = aos.object {}, one = aos.array { {} } },
  nums = { i = 3, f = 3.0, neg = -7, half = 0.5, tenth = 0.1, third = 1 / 3, big = 2 ^ 53, bigneg = -2 ^ 53, tiny = 1e-300 },
  order = { b = 1, a = 2, ["B"] = 3, ["a b"] = 4, ["中"] = 5 },
  list = { "x", 2, true, aos.null },
}
for name, v in pairs(cases) do
  local f = assert(io.open(arg[1] .. "/" .. name .. ".json", "wb"))
  f:write(aos.json(v)); f:close()
end
EOF
mkdir -p js; lx json.lua js; want "$L: 6.1 the JSON cases write" 0 ''
for n in esc nested empties nums order list; do
  python3 -I -c 'import json, sys; json.load(open(sys.argv[1], encoding="utf-8"))' "js/$n.json" 2>/dev/null && ok "$L: 6.2 $n.json parses (python3)" || no "$L: 6.2 $n.json parses" "$(head -c 200 "js/$n.json")"
done
jcheck js/esc.json 'v["s"] == "q\" b\\ n\n t\t r\r b\b f\f c\x01\x1f del\x7f 中 /"' && ok "$L: 6.3 escapes: \" \\ \\n \\t \\r \\b \\f, other control characters as \\u00XX; DEL, UTF-8 and / as they are" || no "$L: 6.3 escapes" "$(cat js/esc.json)"
c "$L: 6.4 ... the text: \\u0001 \\u001f, lower-case hex" bash -c 'grep -qF "c\\u0001\\u001f del" js/esc.json'
jcheck js/nested.json 'v == {"a": {"b": {"c": [1, {"d": True}]}}, "e": False, "n": None}' && ok "$L: 6.5 nested objects and lists, true/false, aos.null -> null" || no "$L: 6.5 nested" "$(cat js/nested.json)"
c "$L: 6.6 an empty table is {}, aos.array{} is [], aos.object{} is {} (exact text)" bash -c '[ "$(cat js/empties.json)" = "{\"arr\": [], \"obj\": {}, \"obj2\": {}, \"one\": [{}]}" ]'
c "$L: 6.7 numbers: 3 and 3.0 both 3, 0.5, 0.1, +-2^53 as integers, 1e-300 (exact text)" bash -c '[ "$(cat js/nums.json)" = "{\"big\": 9007199254740992, \"bigneg\": -9007199254740992, \"f\": 3, \"half\": 0.5, \"i\": 3, \"neg\": -7, \"tenth\": 0.1, \"third\": 0.3333333333333333, \"tiny\": 1e-300}" ]'
jcheck js/nums.json 'v["third"] == 1/3' && ok "$L: 6.8 1/3 reads back as the same double" || no "$L: 6.8 1/3"
c "$L: 6.9 keys sorted by bytes (B, a, a b, b, 中); one line, \", \" and \": \"; same as python json.dumps(sort_keys)" bash -c '[ "$(cat js/order.json)" = "$(python3 -I -c "import json,sys; print(json.dumps(json.load(open(sys.argv[1], encoding=\"utf-8\")), sort_keys=True, ensure_ascii=False), end=\"\")" js/order.json)" ] && [ "$(cat js/order.json)" = "{\"B\": 3, \"a\": 2, \"a b\": 4, \"b\": 1, \"中\": 5}" ]'
c "$L: 6.10 a list: [\"x\", 2, true, null]; no newline at the end of aos.json" bash -c '[ "$(od -An -c js/list.json | tr -d " \n" | tail -c 3)" = "l]" ] || [ "$(tail -c 1 js/list.json)" = "]" ]'

echo; echo "# 7. [$L] agent source folders"
cat > agent.lua <<'EOF'
local aos = require "aos"
local rt = aos.runtime()
local a = aos.agent {
  name = "t-agent",
  system = "You are a test agent from aos.lua.\n",
  llm = rt .. "/fake-llm --model lua-1",
  llm_timeout = 30,
  ext = { "tools-call" },
  tools = {
    aos.tool { name = "shout", description = "Say it in capitals.", input = { type = "object", properties = { text = { type = "string" } } },
               exec = aos.cmd { "tr", "a-z", "A-Z" } },
    rt .. "/tools/echo",
  },
  hooks = { before_tool = { blockable = { ["deny-danger"] = aos.exec "#!/bin/sh\nif grep -q danger; then echo 'no danger'; exit 1; fi\nexit 0\n" } } },
}
aos.build(a, arg[1])
EOF
OUT=$(cd "$D" && AOS_HOME=$H "$A" --lua "$L" agent.lua S-plain 2>&1); RC=$?; want "$L: 7.1 an agent with llm, tools, a hook, llm_timeout, ext builds (runtime from AOS_HOME)" 0 ''
S=$D/S-plain
c "$L: 7.2 .exec -> \$AOS_HOME/lib/agent-1207/agent-src; .aosm + meta.json {\"ext\": [\"agent\"]}; agent/.aosm + meta.json the ext" bash -c '[ "$(readlink "$0/.exec")" = "$1/lib/agent-1207/agent-src" ] && [ "$(cat "$0/meta.json")" = "{\"ext\": [\"agent\"]}" ] && [ "$(cat "$0/agent/meta.json")" = "{\"ext\": [\"tools-call\"]}" ] && [ "$(cat "$0/agent/.aosm")" = "{\"meta\": \"meta.json\"}" ]' "$S" "$H"
OUT=$("$S/.exec" agent llm 2>&1); RC=$?; want "$L: 7.3 S agent llm (agent-src rule 3, the prototype reads it)" 0 "^$H/lib/agent-1207/fake-llm --model lua-1\$"
OUT=$("$S/.exec" agent system 2>&1); RC=$?; want "$L: 7.4 S agent system" 0 '^You are a test agent from aos\.lua\.$'
OUT=$("$S/.exec" agent tools ls 2>&1); RC=$?; want "$L: 7.5 S agent tools ls: shout (made here) and echo (a link to the prototype's)" 0 '^shout	Say it in capitals\.$'
printf '%s\n' "$OUT" | grep -q '^echo	' && [ "$(printf '%s\n' "$OUT" | grep -c .)" = 2 ] && ok "$L: 7.6 ... two tools" || no "$L: 7.6 two tools" "$OUT"
OUT=$("$S/.exec" agent hook ls -a 2>&1); RC=$?; want "$L: 7.7 S agent hook ls -a: the blockable before_tool hook" 0 '^before_tool	deny-danger	blockable	'
OUT=$(cd "$W" && timeout 30 "$S/.exec" agent ask 'use shout {"text": "loud and clear"}' 2>&1); RC=$?; want "$L: 7.8 S agent ask: the fake model calls the tool made in Lua" 0 'tool results: .*LOUD AND CLEAR'
OUT=$(cd "$W" && timeout 30 "$S/.exec" agent ask 'use shout {"text": "danger"}' 2>&1); RC=$?; want "$L: 7.9 ... the hook made in Lua blocks a dangerous call" 0 'blocked: no danger'
c "$L: 7.10 agent/llm-timeout is one line 30" bash -c '[ "$(cat "$0/agent/llm-timeout")" = 30 ]' "$S"
cat > tracks.lua <<'EOF'
local aos = require "aos"
local a = aos.agent { runtime = arg[2], system = "s", pick = arg[3] }
a:track { name = "greet", weight = 9, when = "^(hi|hello)", run = aos.exec "#!/bin/sh\necho greet\n" }
a:track { name = "report", weight = 2.5, when_exec = aos.cmd "grep -q report", run = aos.copy "src/run.sh",
          extra = { ["when-step"] = "first", ["when-timeout"] = 5 } }
a:track { name = "off", weight = 0, run = aos.cmd { "echo", "off" } }
a:track { name = "llm", weight = 1, llm = arg[2] .. "/fake-llm --model chaos" }
io.write(aos.show(a))
aos.build(a, arg[1])
EOF
lx tracks.lua S-tracks "$H/lib/agent-1207"; want "$L: 7.11 an agent with four tracks builds" 0 ''
printf '%s\n' "$OUT" > show-tracks.txt
T=$D/S-tracks
c "$L: 7.12 with tracks agent/llm is one line tracks-llm, and agent/tracks-llm -> <runtime>/tracks-llm (absolute)" bash -c '[ "$(cat "$0/agent/llm")" = tracks-llm ] && [ "$(wc -l < "$0/agent/llm")" = 1 ] && [ "$(readlink "$0/agent/tracks-llm")" = "$1/lib/agent-1207/tracks-llm" ]' "$T" "$H"
c "$L: 7.12b ... agent/.aosm + meta.json list llm-self (tracks-llm finds the running agent by AOS_AGENT_SELF); no tracks in it" bash -c '[ "$(cat "$0/agent/meta.json")" = "{\"ext\": [\"llm-self\"]}" ] && [ "$(cat "$0/agent/.aosm")" = "{\"meta\": \"meta.json\"}" ]' "$T"
lc 'local aos = require "aos"; local a = aos.agent { runtime = "/r", ext = { "goal", "llm-self" }, tracks_llm = { seed = 42, when_timeout = 2.5, run_timeout = 30 } }; a:track { name = "t", weight = 1, llm = "m", step = "first" }; aos.build(a, "S-opts")'
want "$L: 7.12c tracks_llm options, ext given, step" 0 ''
c "$L: 7.12d ... agent/llm: tracks-llm --seed 42 --when-timeout 2.5 --run-timeout 30" bash -c '[ "$(cat S-opts/agent/llm)" = "tracks-llm --seed 42 --when-timeout 2.5 --run-timeout 30" ]'
c "$L: 7.12e ... the ext given keeps its order, llm-self not added twice" bash -c '[ "$(cat S-opts/agent/meta.json)" = "{\"ext\": [\"goal\", \"llm-self\"]}" ]'
c "$L: 7.12f ... step first -> when-step, one line" bash -c '[ "$(cat S-opts/agent/tracks/t/when-step)" = first ]'
lc 'local aos = require "aos"; local a = aos.agent { runtime = "/r", ext = { "goal" } }; a:track { name = "t", weight = 1, llm = "m", step = "any" }; aos.build(a, "S-opts2")'
c "$L: 7.12g ext without llm-self -> llm-self added at the end; step any -> when-step any" bash -c '[ "$(cat S-opts2/agent/meta.json)" = "{\"ext\": [\"goal\", \"llm-self\"]}" ] && [ "$(cat S-opts2/agent/tracks/t/when-step)" = any ]'
lc 'local aos = require "aos"; aos.build(aos.agent { runtime = "/r", llm = "m" }, "S-nomta")'
c "$L: 7.12h no tracks and no ext -> no agent/.aosm, no agent/tracks-llm" bash -c '[ ! -e S-nomta/agent/.aosm ] && [ ! -e S-nomta/agent/tracks-llm ] && [ "$(cat S-nomta/agent/llm)" = m ]' 
c "$L: 7.13 agent/tracks/pick: priority by default" bash -c '[ "$(cat "$0/agent/tracks/pick")" = priority ]' "$T"
c "$L: 7.14 weights one line each: 9, 2.5, 0, 1" bash -c 'cd "$0/agent/tracks" && [ "$(cat greet/weight report/weight off/weight llm/weight | tr "\n" " ")" = "9 2.5 0 1 " ]' "$T"
c "$L: 7.15 when as a pattern: a plain file (644), the pattern as line 1" bash -c 'f="$0/agent/tracks/greet/when"; [ "$(cat "$f")" = "^(hi|hello)" ] && [ "$(stat -c %a "$f")" = 644 ]' "$T"
c "$L: 7.16 when_exec: an executable when (0 = fits, 1 = not)" bash -c 'f="$0/agent/tracks/report/when"; [ -x "$f" ] && echo "a report" | "$f" && ! echo "nope" | "$f"' "$T"
c "$L: 7.17 no when -> no file (fits always)" bash -c '[ ! -e "$0/agent/tracks/off/when" ] && [ ! -e "$0/agent/tracks/llm/when" ]' "$T"
c "$L: 7.18 run -> .exec (aos.exec, aos.copy keeps the x bit, aos.cmd); runs" bash -c 'cd "$0/agent/tracks" && [ "$(greet/.exec)" = greet ] && [ "$(report/.exec)" = copied ] && [ "$(off/.exec)" = off ]' "$T"
c "$L: 7.19 the llm track: llm one line, no .exec" bash -c '[ "$(cat "$0/agent/tracks/llm/llm")" = "$1/lib/agent-1207/fake-llm --model chaos" ] && [ ! -e "$0/agent/tracks/llm/.exec" ]' "$T" "$H"
c "$L: 7.20 extra: one-line files in the track folder (when-step first, when-timeout 5)" bash -c '[ "$(cat "$0/agent/tracks/report/when-step")" = first ] && [ "$(cat "$0/agent/tracks/report/when-timeout")" = 5 ]' "$T"
tree "$T" > tree-tracks.txt
cmp -s <(grep -v '	copy	' show-tracks.txt) <(grep -v '^agent/tracks/report/\.exec	' tree-tracks.txt) && ok "$L: 7.21 show = build for the tracks agent" || no "$L: 7.21 show = build" "$(diff show-tracks.txt tree-tracks.txt | head -4 | tr '\n' '|')"
OUT=$("$T/.exec" agent llm 2>&1); RC=$?; want "$L: 7.22 the prototype reads it: S agent llm is the picker" 0 "^tracks-llm\$"
OUT=$("$T/agent/tracks-llm" --ls 2>&1); RC=$?; want "$L: 7.22b S/agent/tracks-llm --ls finds S/agent/tracks/ by itself, reads every track" 0 "^tracks: $T/agent/tracks\$"
printf '%s\n' "$OUT" | grep -q "^report	2.5	exec	program	first	-$" && printf '%s\n' "$OUT" | grep -q "^llm	1	llm	always	any	-$" && printf '%s\n' "$OUT" | grep -q "^greet	9	exec	re ^(hi|hello)	any	-$" && ok "$L: 7.22c ... no problem in any track (weight, kind, when as written)" || no "$L: 7.22c tracks-llm --ls" "$OUT"
OUT=$("$T/.exec" agent system 2>&1); RC=$?; want "$L: 7.23 ... S agent system" 0 '^s$'
lx tracks.lua S-random "$H/lib/agent-1207" random; c "$L: 7.24 pick = random -> agent/tracks/pick random" bash -c '[ "$(cat S-random/agent/tracks/pick)" = random ]'

echo; echo "# 8. [$L] the examples and --show"
mkdir -p ex
OUT=$(cd ex && "$A" --lua "$L" "$TP/examples/1-minimal.lua" e1 2>&1); RC=$?; want "$L: 8.1 examples/1-minimal.lua" 0 '^latest	link	README\.txt$'
printf '%s\n' "$OUT" > ex/show1.txt; c "$L: 8.2 ... show = build" bash -c 'cmp -s ex/show1.txt <(python3 -I "$0" ex/e1)' "$W/tree.py"
c "$L: 8.3 ... the files run (hello, date)" bash -c '[ "$(ex/e1/hello)" = hello ] && ex/e1/date > /dev/null'
OUT=$(cd ex && "$A" --lua "$L" "$TP/examples/2-tool.lua" e2 2>&1); RC=$?; want "$L: 8.4 examples/2-tool.lua" 0 '^shout/tooldef\.json	file	'
jcheck ex/e2/shout/tooldef.json 'v["name"] == "shout" and v["inputSchema"]["required"] == ["text"]' && ok "$L: 8.5 ... its tooldef.json parses and is right" || no "$L: 8.5 tooldef"
jcheck ex/e2/meta.json 'v == {"about": "one tool"}' && ok "$L: 8.6 ... its meta.json parses" || no "$L: 8.6 meta"
OUT=$(printf '{"text": "hi"}' | ex/e2/shout/.exec); RC=$?; want "$L: 8.7 ... the tool runs" 0 '^\{"TEXT": "HI"\}$'
OUT=$(cd ex && AOS_HOME=$H "$A" --lua "$L" "$TP/examples/3-agent.lua" e3 2>&1); RC=$?; want "$L: 8.8 examples/3-agent.lua (AOS_HOME)" 0 '^agent/tracks/pick	file	9$'
OUT=$("$D/ex/e3/.exec" agent tools ls 2>&1); RC=$?; want "$L: 8.9 ... the prototype lists its tool" 0 '^now	UTC time\.$'
OUT=$(cd ex && "$A" --lua "$L" "$TP/examples/3-agent.lua" e3b 2>&1); RC=$?; want "$L: 8.10 ... without AOS_HOME and runtime -> the error says what to give" 1 '^aos-lua: aos: aos\.agent: no runtime'
OUT=$(cd ex && "$A" --lua "$L" --show "$TP/examples/1-minimal.lua" e-dry 2>&1); RC=$?; want "$L: 8.11 aos-lua --show: aos.build prints, writes nothing" 0 '^# aos\.build e-dry \(--show: nothing written\)$'
c "$L: 8.12 ... e-dry not made" bash -c '[ ! -e ex/e-dry ]'
OUT=$("$A" --lua "$L" 2>&1); RC=$?; want "$L: 8.13 aos-lua with no file -> usage, 2" 2 '^usage: aos-lua'
OUT=$("$A" --lua "$L" --nope x.lua 2>&1); RC=$?; want "$L: 8.14 aos-lua with an unknown option -> 2" 2 'unknown option --nope'
OUT=$("$A" --lua no-such-lua x.lua 2>&1); RC=$?; want "$L: 8.15 aos-lua --lua with a Lua not there -> 2" 2 'no Lua interpreter no-such-lua'
OUT=$(cd ex && AOS_HOME=$H "$A" --lua "$L" "$TP/examples/4-tracks.lua" e4 2>&1); RC=$?; want "$L: 8.19 examples/4-tracks.lua (three tracks)" 0 '^agent/tracks-llm	link	'
OUT=$(cd ex && AOS_HOME=$H "$A" --lua "$L" "$TP/examples/4-tracks.lua" e4r random 42 2>&1); RC=$?; want "$L: 8.20 examples/4-tracks.lua random 42" 0 '^agent/tracks/pick	file	7$'
c "$L: 8.21 ... agent/llm tracks-llm --seed 42, pick random" bash -c '[ "$(cat ex/e4r/agent/llm)" = "tracks-llm --seed 42" ] && [ "$(cat ex/e4r/agent/tracks/pick)" = random ]'
# a temp folder left by a killed build: removed by the next build of the same target only when old, ours, and marked or empty
mkdir -p st && cd st && P0=.out.aos-lua-tmp.
mkdir "${P0}111111" "${P0}222222" "${P0}333333" "${P0}444444" "${P0}555555.old" ".other.aos-lua-tmp.666666" "${P0}77" && touch "${P0}111111/.aos-lua-built" "${P0}222222/.aos-lua-built" "${P0}555555.old/.aos-lua-built" ".other.aos-lua-tmp.666666/.aos-lua-built" "${P0}77/.aos-lua-built"
printf x > "${P0}444444/data"; mkdir -p real && ln -s real "${P0}888888"
touch -d '2 hours ago' "${P0}111111" "${P0}333333" "${P0}444444" "${P0}555555.old" ".other.aos-lua-tmp.666666" "${P0}77" "${P0}888888" real
cd ..; printf 'local aos = require "aos"; aos.build({ a = "a" }, arg[1])\n' > st.lua; lx st.lua st/out; want "$L: 8.22 a build next to old temp folders of the same target" 0 ''
c "$L: 8.23 ... removed: older than an hour and marked (also .old), older and empty" bash -c 'cd st && [ ! -e .out.aos-lua-tmp.111111 ] && [ ! -e .out.aos-lua-tmp.555555.old ] && [ ! -e .out.aos-lua-tmp.333333 ]'
c "$L: 8.24 ... kept: a fresh one, an old one without the marker holding a file, another target's, a name not in the pattern, a link" bash -c 'cd st && [ -d .out.aos-lua-tmp.222222 ] && [ -f .out.aos-lua-tmp.444444/data ] && [ -d .other.aos-lua-tmp.666666 ] && [ -d .out.aos-lua-tmp.77 ] && [ -L .out.aos-lua-tmp.888888 ] && [ -d real ] && [ -f out/a ]'
printf 'error("plain")\n' > bad.lua; lx bad.lua; want "$L: 8.16 a plain Lua error -> 1, aos-lua: and the message" 1 '^aos-lua: bad\.lua:1: plain'
printf 'print(arg[0], arg[1], arg[2], select("#", ...))\n' > args.lua; lx args.lua "a b" "-c"; want "$L: 8.17 the file gets its arguments in arg and ..." 0 '^args\.lua	a b	-c	2$'
c "$L: 8.18 no luac.out or temp file left in the working folder" bash -c '[ ! -e luac.out ] && [ "$(ls -A | grep -c "aos-lua-tmp")" = 0 ]'
cd "$W" || exit 2
done

echo; echo "# 9. the same output from every Lua"
sums() { (cd "$1" && find . -printf '%P %y %m %l\n' | LC_ALL=C sort && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum); }
F=; for L in $LUAS; do
  if [ -z "$F" ]; then F=$L; continue; fi
  for o in out-kinds "中文 夾" S-plain S-tracks S-opts js ex/e1 ex/e2 ex/e3 ex/e4 ex/e4r; do
    [ "$(sums "$W/$F/$o")" = "$(sums "$W/$L/$o")" ] && ok "9.1 $o: $L wrote the same as $F (names, kinds, modes, link targets, bytes)" || no "9.1 $o: $L differs from $F" "$(diff <(sums "$W/$F/$o") <(sums "$W/$L/$o") | head -3 | tr '\n' '|')"
  done
done
[ "$F" = "${LUAS# }" ] && echo "  (one Lua only: nothing to compare)"

echo; echo "# 10. a folder made by aos.lua, started by the prototype's kernel (fake model)"
L=${LUAS# }; L=${L%% *}
S=$W/$L/S-plain
K=$W/K
"$PROTO/kernel" "$K" > "$W/kernel.out" 2>&1 & KPID=$!
waitfor '[ -S "$K/.sock" ]' 300 && ok "10.1 kernel K is up" || no "10.1 kernel K is up" "$(head -3 "$W/kernel.out")"
OUT=$("$RQ" "$K" kernel exec "$S" 2>&1); RC=$?; P=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
want "10.2 kernel exec <the folder aos.lua made> -> rc 0, an id" 0 '.'
waitfor '[ -S "$P/.sock" ]' 300 && ok "10.3 the agent is up ($P/.sock)" || no "10.3 the agent is up" "$OUT"
OUT=$("$RQ" "$P" agent llm 2>&1); RC=$?; want "10.4 the running one's llm is the one from the folder" 0 "fake-llm --model lua-1\$"
OUT=$("$RQ" "$P" agent ask 'hello there' 2>&1); RC=$?; want "10.5 agent ask: the fake model answers" 0 '^echo: hello there$'
OUT=$("$RQ" "$P" agent ask 'use shout {"text": "from the kernel"}' 2>&1); RC=$?; want "10.6 agent ask: the model calls the tool made in Lua" 0 'tool results: .*FROM THE KERNEL'
"$RQ" "$K" kernel kill "$(basename "$P")" > /dev/null 2>&1

echo; echo "# 11. examples/4-tracks.lua end to end: written in Lua, started by the kernel, answering by weight (tracks-llm)"
S4=$W/$L/ex/e4
OUT=$("$RQ" "$K" kernel exec "$S4" 2>&1); X4=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1); XL=$X4/agent/tracks.log
waitfor '[ -S "$X4/.sock" ]' 300 && ok "11.1 kernel exec the tracks agent -> up" || no "11.1 tracks agent up" "$OUT"
# lastpick: the track the last line of tracks.log says was picked
lastpick() { tail -1 "$XL" 2>/dev/null | sed -n 's/.* -> \([^ ]*\) (exit.*/\1/p'; }
OUT=$("$RQ" "$X4" agent ask 'hi there' 2>&1); RC=$?; want "11.2 'hi there' -> the greet track answers (plain text, wrapped)" 0 '^Hello from the greet track\.$'
c "11.3 ... tracks.log: call=1, greet usable, report not (its when program said 1), -> greet; the model not asked" bash -c 'tail -1 "$0" | grep -q "call=1 pick=priority step=first round=\"hi there\" tracks=greet:9,llm:1,report:5 usable=greet,llm skipped=report(when: exit 1) -> greet (exit 0"' "$XL"
OUT=$("$RQ" "$X4" agent ask 'report please' 2>&1); RC=$?; want "11.4 'report please' -> the report track (its program read the request JSON)" 0 "^Report track: you said 'report please'\.\$"
c "11.5 ... tracks.log: -> report (greet: when no match)" bash -c 'tail -1 "$0" | grep -q "call=2 .*skipped=greet(when: no match) -> report (exit 0"' "$XL"
OUT=$("$RQ" "$X4" agent ask 'what is up' 2>&1); RC=$?; want "11.6 'what is up' -> no deterministic track fits: the model (fake-llm)" 0 '^echo: what is up$'
c "11.7 ... tracks.log: usable=llm -> llm" bash -c 'tail -1 "$0" | grep -q "call=3 .*usable=llm skipped=greet(when: no match),report(when: exit 1) -> llm (exit 0"' "$XL"
echo 0 > "$S4/agent/tracks/greet/weight"
OUT=$("$RQ" "$X4" agent ask 'hi again' 2>&1); RC=$?; want "11.8 echo 0 > S/agent/tracks/greet/weight, then 'hi again' -> not greet: the model" 0 '^echo: hi again$'
c "11.9 ... tracks.log: greet:0, skipped greet(weight 0) -> llm" bash -c 'tail -1 "$0" | grep -q "call=4 .*tracks=greet:0,llm:1,report:5 usable=llm skipped=greet(weight 0),report(when: exit 1) -> llm (exit 0"' "$XL"
echo "  tracks.log of the priority agent:"; sed 's/^/    /' "$XL"
"$RQ" "$K" kernel kill "$(basename "$X4")" > /dev/null 2>&1
# random with seed 42: two agents from the same folder, the same six questions -> the same picks
S4R=$W/$L/ex/e4r; SEQ=
for n in 1 2; do
  OUT=$("$RQ" "$K" kernel exec "$S4R" 2>&1); XR=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
  waitfor '[ -S "$XR/.sock" ]' 300 || no "11.10 random agent $n up" "$OUT"
  for q in 'hi report' 'hi report' 'hello report' 'hi report' 'report hi' 'hi report'; do "$RQ" "$XR" agent ask "$q" > /dev/null 2>&1; done
  S1=$(sed -n 's/.* -> \([^ ]*\) (exit.*/\1/p' "$XR/agent/tracks.log" | tr '\n' ' ')
  c "11.10 random agent $n: six calls logged with pick=random and a seed" bash -c '[ "$(grep -c "pick=random seed=[0-9]* " "$0")" = 6 ]' "$XR/agent/tracks.log"
  echo "  random agent $n picked: $S1"
  [ -z "$SEQ" ] && SEQ=$S1 || { [ "$SEQ" = "$S1" ] && ok "11.11 random, --seed 42: the second agent picked the same sequence ($S1)" || no "11.11 same sequence" "$SEQ / $S1"; }
  "$RQ" "$K" kernel kill "$(basename "$XR")" > /dev/null 2>&1
done
kill "$KPID" 2>/dev/null
waitfor '! kill -0 "$KPID" 2>/dev/null' 300 && ok "10.7 the kernel ended" || no "10.7 the kernel ended"
KPID=
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 300 && ok "10.8 no process left with the scratch folder in its command line" || no "10.8 no process left" "$(pgrep -af -- "$W")"
AFTER=$(snap "$TP")
[ "$BEFORE" = "$AFTER" ] && ok "10.9 the pack's copy is the same after the run (no luac.out, nothing written next to aos.lua)" || no "10.9 pack unchanged" "$(diff <(printf '%s\n' "$BEFORE") <(printf '%s\n' "$AFTER") | head -3)"
BUGS=$(grep -rh '^Traceback' "$W" --include='*log' --include='*.out' 2>/dev/null | head -3)
[ -z "$BUGS" ] && ok "10.10 no Traceback in the logs" || no "10.10 no Traceback in the logs" "$BUGS"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
if [ "$FAIL" = 0 ]; then chmod -R u+rwX "$W" 2>/dev/null; rm -rf "$W"; else echo "(scratch kept for a look: $W)"; fi
[ "$FAIL" = 0 ]
