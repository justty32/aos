# tests/22-round17.sh: run.sh section 22 (round 17: base spec 0.4.0 call rule 3a -- the caller writes an argument with a blank, a newline or a leading ", or an empty one, as a JSON string; the side that receives reads it back; a first line that is not well formed is not run) -- self-exec, .sock, .in/.out, kernel procs and the agent all get the same argv; the three kinds of bad line; the old way (no quotes) as before; the tool pack's call.py; and 22.7: eca-a2a on by default (the user's part 263: no --a2a needed, --no-a2a turns it off, off when the CLI's flags have their own --settings, --a2a still taken; codex has none) with section 21's stand-in Claude Code. Sourced by run.sh in order (uses $C, $K, $S, $W, newagent); not a script of its own.
echo; echo "# 22. round 17: base spec 0.4.0 call rule 3a: arguments with blanks over .sock and .in/.out; eca-a2a on by default"
R17=$W/r17; mkdir -p "$R17/ex" "$R17/srv" "$R17/io" "$R17/tree/my dir"
printf '#!/usr/bin/env python3\nimport json, sys\nprint(json.dumps(sys.argv[1:], ensure_ascii=False))\n' > "$R17/ex/.exec"
cp "$R17/ex/.exec" "$R17/tree/my dir/.exec"; chmod +x "$R17/ex/.exec" "$R17/tree/my dir/.exec"
cat > "$R17/argvsrv.py" <<'PYEOF'
# argvsrv.py: round 17 test servers on the prototype's own pair (aoslib): SOCK served by aoslib.serve, BASE+"in"/"out"
# read with aoslib.read_argv_line; both answer the argv they got as one JSON line (then "stdin=<it>" when there is
# stdin); each call that is run appends its argv to CALLS. usage: python3 -B argvsrv.py ME SOCK BASE CALLS
import json, os, sys
sys.path.insert(0, sys.argv[1])
import aoslib as L
SOCK, B, CALLS = sys.argv[2:5]


def answer(argv, data):
    with open(CALLS, 'a', encoding='utf-8') as f:
        f.write(json.dumps(argv, ensure_ascii=False) + '\n')
    return json.dumps(argv, ensure_ascii=False) + '\n' + (f'stdin={data.decode()}\n' if data else '')


def h(argv, stdin, out):
    out.write(answer(argv, stdin.read()))
    return 0


L.serve(SOCK, h, 'argvsrv')
for n in ('in', 'out'):
    if not os.path.exists(B + n):
        os.mkfifo(B + n)
while True:
    with open(B + 'in', 'rb') as f:
        req = f.read()
    line, _, rest = req.partition(b'\n')
    try:
        body, rc = answer(L.read_argv_line(line.decode('utf-8', 'replace')), rest), 0
    except L.LineError as e:
        body, rc = L.bad_line_text(str(e)), L.BAD_LINE_RC
    with open(B + 'out', 'wb') as f:
        f.write(body.encode() + L.trailer(rc))
PYEOF
cat > "$R17/rawio.py" <<'PYEOF'
# rawio.py: writes one raw first line (no stdin) to BASE+"in", reads the raw reply b from BASE+"out", exits 0 when the
# Python expression holds, else prints repr(b). usage: python3 rawio.py BASE 'LINE' 'EXPR'
import os, sys
B = sys.argv[1]
fd = os.open(B + 'in', os.O_WRONLY)
os.write(fd, sys.argv[2].encode() + b'\n')
os.close(fd)
fd = os.open(B + 'out', os.O_RDONLY)
b = b''.join(iter(lambda: os.read(fd, 65536), b''))
os.close(fd)
ok = eval(sys.argv[3])
if not ok:
    print(repr(b))
sys.exit(0 if ok else 1)
PYEOF
python3 -B "$R17/argvsrv.py" "$ME" "$R17/srv/.sock" "$R17/io/." "$R17/calls" > "$R17/argvsrv.log" 2>&1 & ASP=$!; BG+=("$ASP")
waitfor '[ -S "$R17/srv/.sock" ] && [ -p "$R17/io/.in" ] && [ -p "$R17/io/.out" ]' 200
x "$C" "$K" kernel add "$R17/srv"; KS17=$(printf '%s\n' "$OUT" | tail -1)
x "$C" "$K" kernel add "$R17/ex"; KE17=$(printf '%s\n' "$OUT" | tail -1)
c "22.0 the test servers are up; the kernel has them added ($KS17, $KE17)" [ -S "$R17/srv/.sock" -a -n "$KS17" -a -n "$KE17" ]

J() { python3 -c 'import json, sys; print(json.dumps(sys.argv[1:], ensure_ascii=False))' "$@"; }
# same NAME ARGS...: the same argv arrives self-executed, over .sock, over .in/.out, and through "kernel procs" (the
# kernel's .sock forwards it to the .sock one and to the self-executed one: rule 3a "the same as it got")
same() { local n=$1 want; shift; want=$(J "$@")
  x "$C" "$R17/ex" "$@"; [ "$RC" = 0 ] && [ "$OUT" = "$want" ] && ok "$n: self-exec" || no "$n: self-exec" "rc=$RC want $want got $OUT"
  x "$C" "$R17/srv" "$@"; [ "$RC" = 0 ] && [ "$(printf '%s\n' "$OUT" | head -1)" = "$want" ] && ok "$n: .sock" || no "$n: .sock" "rc=$RC want $want got $OUT"
  x "$C" "$R17/io" "$@"; [ "$RC" = 0 ] && [ "$(printf '%s\n' "$OUT" | head -1)" = "$want" ] && ok "$n: .in/.out" || no "$n: .in/.out" "rc=$RC want $want got $OUT"
  x "$C" "$K/.sock" kernel procs "$KS17" "$@"; [ "$RC" = 0 ] && [ "$(printf '%s\n' "$OUT" | head -1)" = "$want" ] && ok "$n: kernel procs -> .sock" || no "$n: kernel procs -> .sock" "rc=$RC want $want got $OUT"
  x "$C" "$K/.sock" kernel procs "$KE17" "$@"; [ "$RC" = 0 ] && [ "$OUT" = "$want" ] && ok "$n: kernel procs -> self-exec" || no "$n: kernel procs -> self-exec" "rc=$RC want $want got $OUT"; }

# --- 22.1 the cases of rule 3a: each arrives as it was given, every way ---
same "22.1 a blank: X agent ask \"hi hello\" (the user's example)" agent ask "hi hello"
same "22.1 a newline" $'line one\nline two'
same "22.1 empty arguments" a "" b ""
same "22.1 starting with a double quote" '"quoted"' '"' '"x y'
same "22.1 a \" and a \\ inside (with a blank)" 'say "hi" to C:\dir\ please' 'a\b' 'end\'
same "22.1 a\"b is a plain word (a \" not at the start)" 'a"b' 'x""y' 'tail"'
same "22.1 Chinese" '中文 字' '你好' '全形　空白'
same "22.1 TAB, runs of blanks, blanks at the ends, only blanks" $'a\tb' 'a  b' ' lead' 'trail ' '   '
same "22.1 many arguments, mixed" kernel exec --cwd '/tmp/my dir' '' '"' 'two words' plain $'x\ny' 'a"b' '-t 5'
same "22.1 the old way: plain words only" kernel ls -l x y

# --- 22.2 what goes over the wire (the caller's side) and the old way read as before (the receiving side) ---
x python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import aoslib as L; sys.stdout.write(repr(L.argv_line(sys.argv[2:])))' "$ME" agent ask "hi hello" "" '"q' 'a"b' $'x\ny' 'b\s'
c "22.2 the line written: agent ask \"hi hello\" \"\" \"\\\"q\" a\"b \"x\\ny\" b\\s" [ "$OUT" = "b'agent ask \"hi hello\" \"\" \"\\\\\"q\" a\"b \"x\\\\ny\" b\\\\s\\n'" ]
: > "$R17/calls"
c "22.2 a raw line with no quotes: runs of blanks and TABs are one gap, the ends are nothing (as before)" rawchk "$R17/srv/.sock" $'  a   b\tc  ' 'b == b"[\"a\", \"b\", \"c\"]\n\0exit 0\n"'
c "22.2 a raw a\"b and x\"\" are plain words" rawchk "$R17/srv/.sock" 'a"b x"" "y"' 'b == b"[\"a\\\"b\", \"x\\\"\\\"\", \"y\"]\n\0exit 0\n"'
c "22.2 a raw JSON string with \\u escapes is read as JSON" rawchk "$R17/srv/.sock" '"\u4e2d\t" z' 'b == "[\"中\\t\", \"z\"]\n\0exit 0\n".encode()'
c "22.2 the old kernel line: 'kernel ls' (no quotes) -> 0" rawchk "$K/.sock" 'kernel ls' 'b.endswith(b"\0exit 0\n")'

# --- 22.3 three kinds of bad line: not run, exit 2 (not 0), English on stdout ---
N0=$(wc -l < "$R17/calls")
c "22.3 the quote not closed before the end of the line -> 2, English" rawchk "$R17/srv/.sock" 'say "hi there' 'b.startswith(b"error: the first line (the argv) is not well formed: argument 2 (character 5): its opening \" is not closed") and b.endswith(b"\0exit 2\n")'
c "22.3 the closing \" followed by another character -> 2, English" rawchk "$R17/srv/.sock" 'say "hi"there' 'b.startswith(b"error: the first line (the argv) is not well formed: argument 2 (character 5): its closing \" is followed by") and b.endswith(b"\0exit 2\n")'
c "22.3 a bad escape -> 2, English" rawchk "$R17/srv/.sock" 'say "bad \q"' 'b.startswith(b"error: the first line (the argv) is not well formed: argument 2 (character 5): not a valid JSON string (Invalid \\escape") and b.endswith(b"\0exit 2\n")'
c "22.3 ... none of the three was run (the server logged no call)" [ "$(wc -l < "$R17/calls")" = "$N0" ]
c "22.3 ... the reply is all English (ASCII)" rawchk "$R17/srv/.sock" 'say "x' 'b.isascii()'
c "22.3 a bad line on the kernel's .sock -> 2" rawchk "$K/.sock" 'kernel "ls' 'b.startswith(b"error: the first line") and b.endswith(b"\0exit 2\n")'
c "22.3 a bad line on .in/.out -> 2, English, not run" python3 -B "$R17/rawio.py" "$R17/io/." 'x "y"z' 'b.startswith(b"error: the first line (the argv) is not well formed: argument 2 (character 3): its closing") and b.endswith(b"\0exit 2\n")'
c "22.3 ... (no call logged)" [ "$(wc -l < "$R17/calls")" = "$N0" ]
c "22.3 ours: a NUL by \\u0000 -> 2 too (no program can get it)" rawchk "$R17/srv/.sock" 'say "a\u0000b"' 'b.startswith(b"error: the first line") and b"NUL" in b and b.endswith(b"\0exit 2\n")'
c "22.3 ours: a raw TAB inside a quoted argument is not a JSON string -> 2" rawchk "$R17/srv/.sock" $'"a\tb"' 'b.startswith(b"error: the first line") and b"Invalid control character" in b and b.endswith(b"\0exit 2\n")'

# --- 22.4 the agent: a quoted sentence over .sock == one-shot (self-exec); a bad line changes nothing ---
newagent; A22=$P; waitfor '[ -S "$A22/.sock" ]' 200
xt "22.4 agent ask \"hi  hello\" over .sock (the running agent) -> the words as given, two blanks kept" 0 '^echo: hi  hello$' "$C" "$A22" agent ask "hi  hello"
xt "22.4 ... one-shot S agent ask \"hi  hello\" (self-exec) -> the same" 0 '^echo: hi  hello$' "$C" "$S" agent ask "hi  hello"
xt "22.4 agent ask \"fix the -t bug\" over .sock -> one argument, -t is a word (hole 179 with rule 3a)" 0 '^echo: fix the -t bug$' "$C" "$A22" agent ask "fix the -t bug"
xt "22.4 ... through kernel procs (the kernel forwards the same argv)" 0 '^echo: fix the -t bug$' "$C" "$K/.sock" kernel procs "$ID" agent ask "fix the -t bug"
xt "22.4 agent ask hi hello (two words, the old way) -> as before" 0 '^echo: hi hello$' "$C" "$A22" agent ask hi hello
xt "22.4 agent ask '中文 你好' -t 5 over .sock" 0 '^echo: 中文 你好$' "$C" "$A22" agent ask '中文 你好' -t 5
xt "22.4 agent say with a newline in one argument -> taken" 0 '^m[0-9]+$' "$C" "$A22" agent say $'first line\nsecond line'
SQ22=$(printf '%s\n' "$OUT" | tail -1)
xt "22.4 ... its answer keeps both lines" 0 '^second line$' "$C" "$A22" agent listen "$SQ22"
"$C" "$A22" agent history ls -a > "$R17/h0.txt" 2>&1
c "22.4 a bad line to the agent's .sock: agent say \"unclosed -> 2" rawchk "$A22/.sock" 'agent say "unclosed' 'b.startswith(b"error: the first line") and b.endswith(b"\0exit 2\n")'
"$C" "$A22" agent history ls -a > "$R17/h1.txt" 2>&1
c "22.4 ... not run: the history did not change" cmp -s "$R17/h0.txt" "$R17/h1.txt"
xt "22.4 agent tools add --desc \"says it back\" over .sock -> one argument" 0 '^echo22$' "$C" "$A22" agent tools add --name echo22 --desc "says it back" "$ME/tools/echo"
xt "22.4 ... ls" 0 "^echo22${TAB}says it back\$" "$C" "$A22" agent tools ls

# --- 22.5 rule 4 with a name that has a blank (ours: a plain name may have one) ---
xt "22.5 going down over a name with a blank: tree \"my dir\" \"a b\" -> my dir/.exec gets [\"a b\"]" 0 '^\["a b"\]$' "$C" "$R17/tree" "my dir" "a b"

# --- 22.6 the tool pack (proto9/tool/lib/aostool/call.py) writes the same line ---
TL=$(cd "$ME/../../tool/lib" 2>/dev/null && pwd)
x python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from aostool import call; rc, b = call.call(sys.argv[2], sys.argv[3:]); sys.stdout.write(b.decode()); sys.exit(rc)' "$TL" "$R17/srv" "a b" "" '"q' $'x\ny' 'a"b'
c "22.6 aostool call over .sock: the same argv" [ "$RC" = 0 -a "$(printf '%s\n' "$OUT" | head -1)" = "$(J "a b" "" '"q' $'x\ny' 'a"b')" ]
x python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from aostool import call; rc, b = call.call(sys.argv[2], sys.argv[3:]); sys.stdout.write(b.decode()); sys.exit(rc)' "$TL" "$R17/io" "a b" "" '中 文'
c "22.6 aostool call over .in/.out: the same argv" [ "$RC" = 0 -a "$(printf '%s\n' "$OUT" | head -1)" = "$(J "a b" "" '中 文')" ]
c "22.6 ... the line written is aoslib's (one pair of rules)" python3 -B -c 'import sys; sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2]); import aoslib as L; from aostool import call; a = ["a b", "", "\"q", "x\ny", "a\"b", "中 文", "t\tb", "b\\s"]; sys.exit(0 if L.argv_line(a) == call.argv_line(a) else 1)' "$ME" "$TL"

# --- 22.7 eca-a2a on by default (round 17, the user's part 263), with section 21's stand-in Claude Code ---
mode21 normal
K22=$W/K22
PATH="$E21/bin:$PATH" "$ME/kernel" "$K22" > "$W/kernel22.log" 2>&1 & K22P=$!; BG+=("$K22P")
waitfor '[ -S "$K22/.sock" ]' 200
x "$C" "$K22" kernel exec "$S"; I22=$(printf '%s\n' "$OUT" | tail -1); X22=$K22/kernel/procs/$I22
waitfor '[ -S "$X22/.sock" ]' 200
SN22=aos-eca-$(printf '%s' "$X22" | sha1sum | cut -c1-10)
xt "22.7 agent llm set <eca-llm> claude (no --a2a written)" 0 '' "$C" "$X22" agent llm set "$ME/eca-llm" claude
xt "22.7 ... peek status: a2a: on, wait 30 s (on by default)" 0 '^a2a: on, wait 30 s$' "$C" "$X22" eca peek status
: > "$E21/screen-argv.log"
xt "22.7 ... eca open -> 0" 0 "^$SN22\$" "$C" "$X22" eca open
c "22.7 ... the screen's claude got --settings <X/eca/a2a/settings.json>" waitfor 'grep -q -- "--settings $X22/eca/a2a/settings.json" "$E21/screen-argv.log"' 200
c "22.7 ... its SessionStart hook told the inbox" waitfor 'grep -q "\"ev\": \"start\".*inbox-" "$X22/eca/a2a/events.jsonl"' 200
: > "$E21/ran.log"
xt "22.7 ask while the screen is open -> 0, answered by the screen's CLI" 0 '^cli: aos-notify: hello default$' "$C" "$X22" agent ask hello default
xt "22.7 ... a quoted sentence over .sock goes in as one: agent ask \"fix the -t bug\"" 0 '^cli: aos-notify: fix the -t bug$' "$C" "$X22" agent ask "fix the -t bug"
c "22.7 ... (no claude -p ran)" [ ! -s "$E21/ran.log" ]
xt "22.7 ... eca close" 0 '' "$C" "$X22" eca close
xt "22.7 --no-a2a: agent llm set <eca-llm> claude --no-a2a" 0 '' "$C" "$X22" agent llm set "$ME/eca-llm" claude --no-a2a
xt "22.7 ... peek status: a2a: off (--no-a2a)" 0 '^a2a: off \(--no-a2a\)$' "$C" "$X22" eca peek status
c "22.7 ... (cli: claude; --no-a2a is eca-llm's own, not the CLI's)" bash -c 'printf "%s\n" "$0" | grep -qx "cli: claude"' "$OUT"
: > "$E21/screen-argv.log"
xt "22.7 ... eca open" 0 "^$SN22\$" "$C" "$X22" eca open
c "22.7 ... the screen got no --settings" bash -c 'waitfor() { local i; for i in $(seq 200); do eval "$1" && return 0; sleep 0.05; done; return 1; }; waitfor "grep -q . $0" && ! grep -q -- --settings "$0"' "$E21/screen-argv.log"
x "$C" "$X22" agent ask blocked when off; IN22=$(printf '%s\n' "$OUT" | tail -1)
t "22.7 ... ask while open: blocked as eca rule 6 (3), says eca-a2a is off: --no-a2a" T 'no answer by this path while it is open \(eca-a2a is off: --no-a2a\)'
xt "22.7 ... eca close -> the round runs again by itself (hole 180), claude -p answers" 0 '' "$C" "$X22" eca close
xt "22.7 ... (listen)" 0 '^cli -p: ' "$C" "$X22" agent listen "$IN22"
printf '{"hooks": {}}\n' > "$E21/user-settings.json"
xt "22.7 the CLI's flags have their own --settings (hole 197): agent llm set <eca-llm> claude --settings F" 0 '' "$C" "$X22" agent llm set "$ME/eca-llm" claude --settings "$E21/user-settings.json"
xt "22.7 ... peek status: a2a: off, their own --settings" 0 "^a2a: off \\(the CLI's flags have their own --settings" "$C" "$X22" eca peek status
: > "$E21/screen-argv.log"
xt "22.7 ... eca open" 0 "^$SN22\$" "$C" "$X22" eca open
c "22.7 ... the screen got their --settings only (ours not added, theirs not changed)" bash -c 'waitfor() { local i; for i in $(seq 200); do eval "$1" && return 0; sleep 0.05; done; return 1; }; waitfor "grep -q . $0" && [ "$(grep -o -- "--settings [^ ]*" "$0")" = "--settings $1" ]' "$E21/screen-argv.log" "$E21/user-settings.json"
x "$C" "$X22" agent ask blocked by settings; IS22=$(printf '%s\n' "$OUT" | tail -1)
t "22.7 ... ask while open: blocked as eca rule 6 (3), says why" T "eca-a2a is off: the CLI's flags have their own --settings"
xt "22.7 ... eca close; the round runs again by itself" 0 '' "$C" "$X22" eca close
xt "22.7 ... (listen)" 0 '^cli -p: ' "$C" "$X22" agent listen "$IS22"
xt "22.7 --a2a is still taken (changes nothing): agent llm set <eca-llm> claude --a2a" 0 '' "$C" "$X22" agent llm set "$ME/eca-llm" claude --a2a
xt "22.7 ... peek status: a2a: on, wait 30 s" 0 '^a2a: on, wait 30 s$' "$C" "$X22" eca peek status
xt "22.7 codex: no inbox, so off: peek status has no a2a line (four lines, as before)" 0 '' "$C" "$X22" agent llm set "$ME/eca-llm" codex --a2a
x "$C" "$X22" eca peek status
c "22.7 ... (4 lines)" [ "$RC" = 0 -a "$(lines)" = 4 ]
kill "$K22P" 2>/dev/null; waitfor '! kill -0 $K22P 2>/dev/null' 200
c "22.7 the stand-in screens are gone" bash -c '! pgrep -f "$0/bin/claude" > /dev/null' "$E21"

"$C" "$K" kernel rm "$KS17" > /dev/null; "$C" "$K" kernel rm "$KE17" > /dev/null
"$C" "$K" kernel rm --kill "$ID" > /dev/null
kill "$ASP" 2>/dev/null; wait "$ASP" 2>/dev/null
