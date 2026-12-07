#!/bin/bash
# schema-check.sh: test proto9/py/schema-check on built objects, with jsonschema and with the builtin checker (python3 -s), and run interface files through their "#!" line. usage: tests/schema-check.sh > tests/schema-check.out.txt 2>&1
cd "$(dirname "$0")/.." || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
PY=$PWD; SC=$PY/schema-check
mkdir -p "$HOME/.aos/scratch/iface-exec-1205"
W=$(mktemp -d "$HOME/.aos/scratch/iface-exec-1205/sc-XXXXXX") || exit 2
trap 'chmod -R u+rwX "$W" 2>/dev/null; rm -rf "$W"' EXIT
. tests/aos-home.sh "$W/home" || exit 2                     # a scratch AOS_HOME: tool/schema-check, bin/aos-directive
mkdir -p "$W/nojs"; echo 'raise ImportError("hidden: the builtin run")' > "$W/nojs/jsonschema.py"   # python3 -s does not hide a system-wide jsonschema
NOJS=(env PYTHONPATH="$W/nojs" python3 -s)                    # the builtin checker's runs
ok=0; no=0
show() { sed "s|$W/||g; s|$PY/||g; s|$(id -un)|ME|g"; }
judge() {  # judge <wanted> <got> <what> <out>
  echo "\$ $3" | show; [ -n "$4" ] && printf '%s\n' "$4" | show | sed 's/^/  /'
  if [ "$2" = "$1" ]; then ok=$((ok+1)); echo "  -> $2"; else no=$((no+1)); echo "  -> $2   NOT AS WANTED (want $1)"; fi
}
yes_() { if eval "$2"; then ok=$((ok+1)); echo "  ok: $1"; else no=$((no+1)); echo "  NOT AS WANTED: $1"; fi; }   # yes_ <what> <shell test>
run() {  # run <wanted exit> <command...>: once, as it is
  local want=$1 out e; shift; out=$("$@" 2>&1); e=$?; judge "$want" "$e" "$*" "$out"
}
both() {  # both <wanted exit> <args...>: schema-check with jsonschema and with the builtin checker; the two must say the same
  local want=$1 out e o2 e2; shift
  out=$("$SC" "$@" 2>&1); e=$?; o2=$("${NOJS[@]}" "$SC" "$@" 2>&1); e2=$?
  if [ "$o2|$e2" != "$out|$e" ]; then e="$e (builtin said $e2: $(echo "$o2" | show | tr '\n' ' '))"; fi
  judge "$want" "$e" "schema-check $*" "$out"
}
python3 -c 'import jsonschema' 2>/dev/null && echo "(jsonschema: yes)" || echo "(jsonschema: no, both runs use the builtin checker)"
"${NOJS[@]}" -c 'import jsonschema' 2>/dev/null && echo "(the builtin run still finds jsonschema: the builtin checker is not exercised)"

# interfaces: written like aos's own, "#!" line then JSON
I=$W/iface; O=$W/obj; mkdir -p "$I" "$O"
HB='#!/usr/bin/env -S ${AOS_HOME}/tool/schema-check'
mk() { { echo "$HB"; cat; } > "$I/$1"; chmod 755 "$I/$1"; }   # mk <name> < JSON
mk proc <<'E'
{".aos": {"name": "proc", "mode": "daaaaaaaaa", "all_required": true}, "properties": {".aos": {"properties": {"proc": {}}}}}
E
mk kernel <<'E'
{".aos": {"name": "kernel", "mode": "daaaaaaaaa", "all_required": true},
 "properties": {"exec": {".aos": {"mode": "aaaxaaaaaa"}}, "procs_ctl": {".aos": {"mode": "aaaxaaaaaa"}},
   "procs": {".aos": {"mode": "daaaaaaaaa"}, "required": [], "patternProperties": {"^\\.aos$": true}, "additionalProperties": {"$ref": "proc"}}}}
E
mk kernel-ns <<'E'
{"$override": "kernel", ".aos": {"description": "a mod: kernel plus ns"}, "properties": {"ns": {".aos": {"mode": "araaaaaaaa"}}}}
E
mk closed <<'E'
{".aos": {"mode": "daaaaaaaaa"}, "required": ["a"], "properties": {"a": {}}, "additionalProperties": false}
E
mk mine <<'E'
{".aos": {"owner": "root"}}
E
mk either <<'E'
{"anyOf": [{"required": ["a"]}, {"required": ["b"]}], "not": {"required": ["c"]}}
E
mk side <<'E'
{"properties": {"p": {"$ref": "proc", "description": "dropped by N-45"}}}
E
mk loop-a <<<'{"$override": "loop-b"}'; mk loop-b <<<'{"$override": "loop-a"}'
mk typed <<<'{"properties": {"a": {"type": "string"}}}'
mk badmode <<<'{".aos": {"mode": "--x"}}'
mk counted <<<'{"minProperties": 5}'
printf '%s\n{"properties": ' "$HB" > "$I/broken"; chmod 755 "$I/broken"
tail -n +2 "$I/proc" > "$I/proc.schema.json"                 # the same interface, plain JSON, not executable
cp "$I/kernel" "$I/kernel-nox"; chmod 644 "$I/kernel-nox"

# objects
x() { : > "$1"; chmod "$2" "$1"; }
mkdir -p "$O/K/procs/a/.aos"; x "$O/K/exec" 755; x "$O/K/procs_ctl" 755; ln -s /proc/$$ "$O/K/procs/a/.aos/proc"
mkdir -p "$O/Kbad/procs/b/.aos" "$O/Kbad/procs/c/.aos"; x "$O/Kbad/exec" 644; ln -s /nonexistent-$$ "$O/Kbad/procs/b/.aos/proc"
: > "$O/Kbad/procs/c/.aos/proc"; : > "$O/Kbad/procs/junk"
mkdir -p "$O/Kfile"; x "$O/Kfile/exec" 755; x "$O/Kfile/procs_ctl" 755; : > "$O/Kfile/procs"
mkdir -p "$O/C"; : > "$O/C/a"; : > "$O/C/extra"; mkdir "$O/C/more"
mkdir -p "$O/AB/a" "$O/AB/c"
mkdir -p "$O/T/.aos"; ln -s /proc/$$ "$O/T/.aos/proc"; mkfifo "$O/T/fifo"
printf '#!/bin/sh\ntouch "%s/RAN"\n' "$W" > "$O/T/trap"; chmod 755 "$O/T/trap"
cp -a "$O/K" "$O/KR"; x "$O/KR/ns" 444

echo "# 1. fits and does not fit (want 0 / 1); every line starts with the target's path as given"
both 0 "$I/proc" "$O/K/procs/a"
both 0 "$I/kernel" "$O/K"
both 1 "$I/kernel" "$O/Kbad"
both 1 "$I/kernel" "$O/Kfile"
both 1 "$I/proc" "$O/K"
both 1 "$I/proc" "$O/K/"
both 1 "$I/closed" "$O/C"
both 1 "$I/mine" "$O/C"
both 0 "$I/either" "$O/C"
both 1 "$I/either" "$O/AB"
both 0 "$I/proc.schema.json" "$O/K/procs/a"
echo "## the target not there: does not fit, \"TARGET: missing\" (12-07, seg. 92); the interface not there is still 2"
both 1 "$I/proc" "$O/no-such"
both 1 "$I/proc" "$O/K/exec/x"
yes_ "the one line is the target as given, then missing" "[ \"\$('$SC' '$I/proc' '$O/no-such')\" = '$O/no-such: missing' ]"
yes_ "fits: stdout is just ok (12-07, seg. 93)" "[ \"\$('$SC' '$I/proc' '$O/K/procs/a' 2>/dev/null)\" = ok ]"
echo "## \$override (a mod, two lines) and \$ref to a file whose first line is #!"
both 1 "$I/kernel-ns" "$O/K"
both 0 "$I/kernel-ns" "$O/KR"
echo "## the target is only looked at: a FIFO is not opened, an executable member is not run"
both 0 "$I/proc" "$O/T"
run 1 test -e "$W/RAN"

echo; echo "# 2. a broken interface or bad usage (want 2)"
both 2 "$I/loop-a" "$O/K"
both 2 "$I/typed" "$O/K"
both 2 "$I/badmode" "$O/K"
both 2 "$I/broken" "$O/K"
both 2 "$I/no-such" "$O/K"
both 2 "$I/proc"
both 2
run 2 "${NOJS[@]}" "$SC" "$I/counted" "$O/C"                   # the builtin checker refuses what it does not know
run 1 "$SC" "$I/counted" "$O/C"                               # jsonschema knows minProperties
echo "## a warning does not change the answer: it goes on stdout after the answer, so line 1 stays the answer (12-07, seg. 93)"
both 0 "$I/side" "$O/K"
yes_ "line 1 is ok, the warning after it, nothing on stderr" "[ \"\$('$SC' '$I/side' '$O/K' 2>/dev/null | head -n1)\" = ok ] && [ -z \"\$('$SC' '$I/side' '$O/K' 2>&1 >/dev/null)\" ] && '$SC' '$I/side' '$O/K' | sed -n 2p | grep -q 'warning: /properties/p: keys next to'"
both 1 "$I/side" "$O/no-such"
yes_ "does not fit: the reason first, the warning after it" "[ \"\$('$SC' '$I/side' '$O/no-such' | head -n1)\" = '$O/no-such: missing' ]"

echo; echo "# 3. --schema: put together, no directive left"
run 0 sh -c "'$SC' --schema '$I/kernel-ns' | python3 -c 'import json,sys; d=json.load(sys.stdin); assert \"\$override\" not in d and \"ns\" in d[\"properties\"] and d[\"properties\"][\"procs\"][\"additionalProperties\"][\".aos\"][\"name\"] == \"proc\"; print(\"ok\")'"
run 0 sh -c "tail -n +2 '$I/kernel' | python3 -c 'import json,sys; json.load(sys.stdin); print(\"line 2 on is plain JSON\")'"

echo; echo "# 4. an interface file is a program: IFACE TARGET (AOS_HOME = the scratch home)"
run 0 "$I/kernel" "$O/K"
run 1 "$I/kernel-ns" "$O/K"
run 0 "$PY/aos-call" "$I/proc" "$O/K/procs/a"
run 126 "$I/kernel-nox" "$O/K"
run 127 env -u AOS_HOME "$I/kernel" "$O/K"

echo; echo "$ok as wanted, $no not"
[ "$no" = 0 ]
