#!/bin/bash
# test.sh: checks proto9/py/iface-check against iface-check 0.2.1 and iface 0.3.0 (proto9/spec/aos/) -- the call, the answers, one deadline for a whole check, rules 1-5 with the iface meta's "layout", timeout, rules, readonly, kind; prints one ok/NO line a case and "passed N, failed M", exits 0 when all pass.
# usage: test.sh [WORK]   WORK: a new folder for the cases (default ~/.aos/scratch/iface-check/test-<time>-XXXX; kept).
#        Runs iface-check with HOME=WORK/home, so its kept timeout and readonly list stay in WORK. Unsets AOS_*.
set -u
for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_SESSION_ID CLAUDE_CODE_BRIDGE_SESSION_ID CLAUDE_CODE_CHILD_SESSION CLAUDE_PID CLAUDECODE      # a live Claude Code session's own names (its inbox socket; experiments/agent-1207/tests/nocli.sh NOCLI_SESSION_ENV): never carried into a test
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
W=${1:-}
[ -n "$W" ] || { mkdir -p "$HOME/.aos/scratch/iface-check" && W=$(mktemp -d "$HOME/.aos/scratch/iface-check/test-$(date +%m%d-%H%M%S)-XXXX"); }
mkdir -p "$W" && W=$(cd "$W" && pwd) || exit 2
mkdir -p "$W/home"
P=0; F=0
ok() { P=$((P+1)); echo "ok   $1"; }
no() { F=$((F+1)); echo "NO   $1"; [ -n "${2:-}" ] && printf '%s\n' "$2" | head -6 | sed 's/^/       /'; }
ic() { OUT=$(HOME="$W/home" "$HERE/iface-check" "$@" 2>"$W/stderr"); RC=$?; ERR=$(cat "$W/stderr"); }
# want NAME RC REGEX: the last ic gave exit RC, stdout matches REGEX (grep -E), stderr empty
want() { if [ "$RC" = "$2" ] && printf '%s\n' "$OUT" | grep -Eq -- "$3" && [ -z "$ERR" ]; then ok "$1"
         else no "$1" "rc=$RC (want $2): $OUT${ERR:+ / stderr: $ERR}"; fi; }
x() { printf '#!/bin/sh\n%s\n' "$2" > "$1" && chmod +x "$1"; }   # x FILE SHELL-LINE: a small checker
PATH=$HERE/../aos:$PATH; export PATH
cd "$W" || exit 2
T=$W/t; mkdir -p "$T"; echo hi > "$T/f"; mkdir -p "$T/d"

echo "# 1. the call (iface-check rules 1, 2)"
ic --help; want "1.1 --help -> 0, the usage" 0 '^usage: iface-check iface check'
ic; want "1.2 no argument -> 2" 2 '^error: '
ic check /a /b; want "1.3 no domain (check without iface) -> 2" 2 '^error: .*domain is iface'
ic iface check rel "$T/f"; want "1.4 an interface that is no absolute path and no kind -> 2, says so" 2 "^error: .*no kind 'rel'"
x "$W/yes" 'echo ok'
ic iface check "$W/yes" t/f; want "1.5 a relative target -> 2" 2 '^error: .*not an absolute path'
ic iface check --nope "$W/yes" "$T/f"; want "1.6 an unknown flag -> 2" 2 '^error: .*unknown flag'
ic iface check -t 0 "$W/yes" "$T/f"; want "1.7 -t 0 -> 2" 2 '^error: .*seconds > 0'
ic iface frob; want "1.8 an unknown subcommand -> 2" 2 '^error: .*unknown subcommand'

echo "# 2. rule 1: an executable file"
ic iface check "$W/yes" "$T/f"; want "2.1 a checker printing ok -> ok, 0" 0 '^ok$'
x "$W/why" 'echo "$1: too short"; exit 1'
ic iface check "$W/why" "$T/f"; want "2.2 a checker printing a reason -> 1, our line then its own" 1 "^$T/f: too short\$"
x "$W/quiet0" 'exit 0'; ic iface check "$W/quiet0" "$T/f"; want "2.3 nothing on stdout, exit 0 -> ok" 0 '^ok$'
x "$W/quiet2" 'exit 2'; ic iface check "$W/quiet2" "$T/f"; want "2.4 nothing on stdout, exit 2 -> cannot tell, 2" 2 '^error: '
x "$W/errline" 'echo "error: broken"'; ic iface check "$W/errline" "$T/f"; want "2.5 line 1 error: -> 2" 2 '^error: .*broken'
x "$W/loud" 'echo noise >&2; echo ok'; ic iface check "$W/loud" "$T/f"; want "2.6 a checker's stderr is dropped: nothing on ours" 0 '^ok$'
x "$W/envy" 'echo "${AOS_PROC_SELF-none} ${AOS_AGENT_SELF-none} ${KEEP-none}"'
OUT=$(AOS_PROC_SELF=/p AOS_AGENT_SELF=/a KEEP=k HOME="$W/home" "$HERE/iface-check" iface check "$W/envy" "$T/f"); RC=$?; ERR=
want "2.7 the checker runs without AOS_PROC_SELF and AOS_AGENT_SELF, other env kept (rule 6)" 1 '^none none k$'
printf 'not a program\n' > "$W/notprog"; chmod +x "$W/notprog"
ic iface check "$W/notprog" "$T/f"; want "2.8 x bit but not a program, no --with: a description -> 2" 2 'description'

echo "# 3. one deadline for the whole check (rules 3, 4)"
mkdir -p "$W/slow" "$T/slow"; x "$W/slow/a" 'sleep 1.2; echo ok'; x "$W/slow/b" 'sleep 1.2; echo ok'
touch "$T/slow/a" "$T/slow/b"
S=$(date +%s%N); ic iface check -t 2 "$W/slow" "$T/slow"; E=$(( ($(date +%s%N) - S) / 1000000 ))
want "3.1 two checkers of 1.2 s with -t 2: cannot tell (not 'does not fit'), says who and how long" 2 '^error: timed out: waited 2s in all, still waiting for .*/slow/b'
[ $E -lt 2900 ] && ok "3.2 ... answered in ${E} ms (< 2.9 s)" || no "3.2 answered in ${E} ms"
ic iface check -t 3 "$W/slow" "$T/slow"; want "3.3 the same with -t 3 -> ok" 0 '^ok$'
ic iface timeout; want "3.4 timeout -> 3 (the default)" 0 '^3$'
ic iface timeout 1.5; [ $RC = 0 ] && [ -z "$OUT" ] && ok "3.5 timeout 1.5 -> 0, nothing printed" || no "3.5 timeout 1.5" "rc=$RC $OUT"
ic iface timeout; want "3.6 ... kept: timeout -> 1.5" 0 '^1\.5$'
ic iface check "$W/slow" "$T/slow"; want "3.7 ... and used by a check without -t" 2 'waited 1.5s in all'
ic iface timeout -1; [ $RC != 0 ] && printf '%s' "$OUT" | grep -q 'seconds > 0' && ok "3.8 timeout -1 -> not 0, says why" || no "3.8 timeout -1" "rc=$RC $OUT"
ic iface timeout; want "3.9 ... nothing changed" 0 '^1\.5$'
HOME="$W/home" "$HERE/iface-check" iface timeout 3
rm -f "$W/mark"; x "$W/sleeper" "sleep 2; touch $W/mark; echo ok"
x "$W/outer" "exec $HERE/iface-check iface check -t 10 $W/sleeper \"\$1\""
ic iface check -t 1 "$W/outer" "$T/f"; want "3.10 a checker that runs iface-check itself, past -t 1 -> 2" 2 'timed out'
sleep 2.5; [ ! -e "$W/mark" ] && ok "3.11 ... and the inner checker was taken down too (no mark 2.5 s later)" || no "3.11 inner checker still ran"

echo "# 4. rules 2 and 3"
printf 'a description\n' > "$W/desc"
ic iface check "$W/desc" "$T/f"; want "4.1 a readable file without --with -> 2 (a description)" 2 'give --with'
x "$W/prog" 'echo "ok"; echo "$1 $2" > '"$W/prog.args"
ic iface check --with="$W/prog" "$W/desc" "$T/f"; want "4.2 --with=PROGRAM: runs PROGRAM A TARGET" 0 '^ok$'
[ "$(cat "$W/prog.args")" = "$W/desc $T/f" ] && ok "4.3 ... with A and TARGET as its arguments" || no "4.3 args" "$(cat "$W/prog.args")"
mkfifo "$W/fifo"; ( read -r t r < "$W/fifo"; echo ok > "$r" ) & sleep 0.3
ic iface check "$W/fifo" "$T/f"; want "4.4 rule 3: a FIFO, the other end writes ok at <result> -> ok" 0 '^ok$'
ic iface check -t 0.5 "$W/fifo" "$T/f"; want "4.5 rule 3 with nobody reading -> 2" 2 'nobody is reading'

echo "# 5. rule 4: a folder with an entry"
mkdir -p "$W/e1" "$W/e2" "$W/e3"; x "$W/e1/.iface" 'echo ok'; x "$W/e1/.exec" 'echo "no"'
ic iface check "$W/e1" "$T/f"; want "5.1 .iface first" 0 '^ok$'
x "$W/e2/.exec" 'echo ok'; ic iface check "$W/e2" "$T/f"; want "5.2 else .exec" 0 '^ok$'
echo nope > "$W/e3/.iface"; ic iface check "$W/e3" "$T/f"; want "5.3 .iface not executable -> 2, no rule 5" 2 'an entry must be an executable file'
printf '{"meta": {"iface": "m.json"}}' > "$W/e2/.aosm"
ic iface check "$W/e2" "$T/f"; want "5.4 an entry folder whose .aosm points to a meta: ok and one warning" 0 'warning: .*runs only its entry'

echo "# 6. rule 5: layouts"
mkdir -p "$W/l1/d" && echo x > "$W/l1/f" && echo x > "$W/l1/d/g"
mkdir -p "$T/l1/d" && echo x > "$T/l1/f" && echo x > "$T/l1/d/g" && echo x > "$T/l1/extra"
ic iface check "$W/l1" "$T/l1"; want "6.1 same layout plus an extra name -> ok" 0 '^ok$'
rm "$T/l1/d/g"; ic iface check "$W/l1" "$T/l1"; want "6.2 a name gone -> 1, T/x: missing" 1 "^$T/l1/d/g: missing\$"
echo x > "$T/l1/d/g"; rm -r "$T/l1/d"; echo x > "$T/l1/d"
ic iface check "$W/l1" "$T/l1"; want "6.3 a file where a folder is wanted -> 1" 1 "^$T/l1/d: is a file, want a folder\$"
mkdir -p "$W/esc" "$T/esc"; echo '{}' > "$W/esc/.aosmi"
ic iface check "$W/esc" "$T/esc"; want "6.4 .aosmi asks for the target's .aosm" 1 "^$T/esc/.aosm: missing\$"
echo '{}' > "$T/esc/.aosm"; ic iface check "$W/esc" "$T/esc"; want "6.5 ... there -> ok" 0 '^ok$'
mkdir -p "$W/run1" "$T/run1"; x "$W/run1/c" "touch $W/ran; echo ok"; touch "$T/run1/c"; mkdir -p "$W/run1/must"; rm -f "$W/ran"
ic iface check "$W/run1" "$T/run1"; want "6.6 something missing: 1 ..." 1 'run1/must: missing'
[ ! -e "$W/ran" ] && ok "6.7 ... and no checker ran (all that is missing is listed first)" || no "6.7 a checker ran"
ic iface check --run=no "$W/l1" "$T/l1"; want "6.8 --run=no compares layouts only" 1 'is a file, want a folder'

echo "# 7. rule 5: the iface meta's layout"
L=$W/m; TL=$T/m; mkdir -p "$L" "$TL"
meta() { printf '{"meta": {"iface": "meta.json"}}' > "$L/.aosm"; printf '%s' "$1" > "$L/meta.json"; }
echo x > "$L/a"; echo x > "$L/b"; meta '{"layout": {"optional": ["a"]}}'; echo x > "$TL/b"
ic iface check "$L" "$TL"; want "7.1 optional: a may be missing; meta.json in the level is no member" 0 '^ok$'
meta '{"layout": {"all_optional": true}}'; rm "$TL/b"; ic iface check "$L" "$TL"; want "7.2 all_optional: all may be missing" 0 '^ok$'
meta '{"layout": {"all_optional": true, "required": ["b", "c"]}}'
ic iface check "$L" "$TL"; want "7.3 required, also a name A does not have -> missing" 1 "^$TL/b: missing\$"
printf '%s\n' "$OUT" | grep -q "^$TL/c: missing\$" && ok "7.4 ... both listed" || no "7.4" "$OUT"
echo x > "$TL/b"; echo x > "$TL/c"; echo x > "$TL/z"
meta '{"layout": {"all_optional": true, "required": ["b", "c"], "others": false}}'
ic iface check "$L" "$TL"; want "7.5 others false: z not allowed" 1 "^$TL/z: not allowed \(not in the interface\)\$"
x "$W/isz" '[ "$(cat "$1")" = x ] && echo ok || echo "$1: not x"'
meta '{"layout": {"all_optional": true, "others": "../isz"}}'
ic iface check "$L" "$TL"; want "7.6 others an interface path (from the meta's folder): every other member fits it" 0 '^ok$'
echo y > "$TL/z"; ic iface check "$L" "$TL"; want "7.7 ... one does not" 1 "z: not x"
rm "$TL/z"; mkdir -p "$TL/svc" "$TL/dead"; x "$TL/svc/.exec" 'true'; x "$TL/run" 'true'
meta '{"layout": {"all_optional": true, "callable": [".", "svc", "run", "dead"]}}'
ic iface check "$L" "$TL"; want "7.8 callable: a folder without .exec -> not callable" 1 "^$TL/dead: not callable"
printf '%s\n' "$OUT" | grep -q "^$TL: not callable" && ! printf '%s\n' "$OUT" | grep -q -e svc -e "/run:" && ok "7.9 ... . too; svc (.exec) and run (an executable) are callable" || no "7.9" "$OUT"
x "$TL/.exec" 'true'; x "$TL/dead/.exec" true; ic iface check "$L" "$TL"; want "7.10 ... all callable -> ok" 0 '^ok$'
meta '{"layout": {"optional": ["gone"], "callable": ["gone"]}}'; rm -f "$L/a" "$L/b"
ic iface check "$L" "$TL"; want "7.11 optional and callable, not there -> ok" 0 '^ok$'
bad() { meta "$1"; ic iface check "$L" "$TL"; want "$2" 2 "$3"; }
bad '{"layout": {"optional": ["a"], "required": ["a"]}}' "7.12 a name in optional and required -> 2" 'both in "optional" and in "required"'
bad '{"layout": {"optional": ["a/b"]}}' "7.13 a name with / -> 2" 'bad name'
bad '{"layout": {"required": ["."]}}' "7.14 . in required -> 2" '"\." cannot be in "required"'
bad '{"layout": {"optional": ["a", "a"]}}' "7.15 a name twice in one list -> 2" 'twice'
bad '{"layout": {"others": "nowhere"}}' "7.16 others: an interface path not there -> 2" 'not there'
bad '{"layout": {"others": 1}}' "7.17 others not true/false/a path -> 2" '"others" is not'
bad '{"layout": {"all_optional": "yes"}}' "7.18 all_optional not true/false -> 2" 'all_optional'
bad '{"layout": {"shape": 1}}' "7.19 an unknown key in layout -> 2" 'does not know: shape'
bad '{"rules": {}}' "7.20 an unknown key in the meta -> 2" 'does not know: rules'
bad '[1]' "7.21 a meta that is no JSON object -> 2" 'not a JSON object'
printf '{"meta": {"iface": "nowhere.json"}}' > "$L/.aosm"; ic iface check "$L" "$TL"; want "7.22 a meta not there -> 2" 2 'is not there'
printf '{"meta": 1}' > "$L/.aosm"; ic iface check "$L" "$TL"; want "7.23 \"meta\" not an object -> 2" 2 '"meta" is not an object'
printf 'nope' > "$L/.aosm"; ic iface check "$L" "$TL"; want "7.24 a .aosm that is no JSON -> 2" 2 'not a JSON object'
printf '{"meta": {"iface": "$AOS_HOME/mh.json"}}' > "$L/.aosm"; echo '{"layout": {"all_optional": true}}' > "$W/mh.json"
OUT=$(AOS_HOME=$W HOME="$W/home" "$HERE/iface-check" iface check "$L" "$TL"); RC=$?; ERR=
want "7.25 a meta path starting with \$AOS_HOME/" 0 '^ok$'
rm -f "$L/meta.json"; printf '{"description": "x", "meta": {"other": "y"}}' > "$L/.aosm"; ic iface check "$L" "$TL"; want "7.26 other keys in .aosm and \"meta\": read, nothing changes" 0 '^ok$'

echo "# 8. rules, readonly, kind (rules 7-9)"
# fake DIR [FIRST-LINE]: DIR with a .sock answering agent status and webchat status with FIRST-LINE (default idle), kernel ls with nothing (a small server, FK); it notes each request in DIR.called
FK=$W/fk.py; PIDS=
cat > "$FK" <<'PYEOF'
import socket, sys, time
p, first, log = sys.argv[1], sys.argv[2], sys.argv[3]
s = socket.socket(socket.AF_UNIX); s.bind(p); s.listen(4)
open(p + ".up", "w").close()
while True:
    c, _ = s.accept(); line = b""
    while not line.endswith(b"\n"):
        b = c.recv(4096)
        if not b: break
        line += b
    cmd = line.decode().strip()
    with open(log, "a") as fh: fh.write(cmd + "\n")
    if first == "SLEEP": time.sleep(5)
    if cmd in ("agent status", "webchat status"): r = first + "\nsecond line\n\0exit 0\n"
    elif cmd == "kernel ls": r = "\0exit 0\n"
    else: r = "unknown call: " + cmd + "\n\0exit 1\n"
    try: c.sendall(r.encode())
    except OSError: pass
    c.close()
PYEOF
fake() { mkdir -p "$1"; python3 "$FK" "$1/.sock" "${2:-idle}" "$1.called" & PIDS="$PIDS $!"
  for _ in $(seq 50); do [ -e "$1/.sock.up" ] && break; sleep 0.1; done; }
ic iface rules; want "8.1 rules: readonly and kind, NAME TAB ACTIONS TAB words" 0 $'^readonly\tls,add,rm\t'
DEF=$'agent status\neca ext ls\nkernel ls\nwca ext ls\nwebchat status'
ic iface readonly ls; [ $RC = 0 ] && [ "$OUT" = "$DEF" ] && ok "8.2 readonly ls at first: the calls the kinds make" || no "8.2" "$OUT"
ic iface readonly add kernel ls -l; [ $RC = 0 ] && [ -z "$OUT" ] && ok "8.3 readonly add kernel ls -l -> 0" || no "8.3" "$OUT"
ic iface readonly add state; ic iface readonly ls; want "8.4 ... ls shows both, one a line" 0 '^kernel ls -l$'
ic iface readonly add state; [ $RC = 1 ] && ok "8.5 adding one there -> 1" || no "8.5" "rc=$RC $OUT"
ic iface readonly add "two words"; [ $RC = 1 ] && ok "8.6 a word with a blank -> 1" || no "8.6" "rc=$RC $OUT"
ic iface readonly rm kernel ls -x; [ $RC = 1 ] && ok "8.7 removing one not there (kernel ls -x) -> 1" || no "8.7" "rc=$RC"
ic iface readonly rm state; ic iface readonly ls; [ "$OUT" = "$DEF"$'\nkernel ls -l' ] && ok "8.8 rm state -> kept: ls shows the rest" || no "8.8" "$OUT"
[ "$(cat "$W/home/.aos/iface-check/readonly")" = "$OUT" ] && ok "8.9 kept in ~/.aos/iface-check/ (outside \$AOS_HOME)" || no "8.9"
ic iface kind ls; [ $RC = 0 ] && [ "$(printf '%s\n' "$OUT" | cut -f1 | tr '\n' ' ')" = "agent eca kernel wca webchat " ] && ok "8.10 kind ls: agent, eca, kernel, wca, webchat (one file each in kinds/)" || no "8.10" "$OUT"
printf '%s\n' "$OUT" | grep -q $'^agent\t[^\t]*\tagent status$' && ok "8.11 ... NAME TAB how TAB the call" || no "8.11" "$OUT"
ic iface kind add x; [ $RC != 0 ] && printf '%s' "$OUT" | grep -q 'not supported' && ok "8.12 kind add -> not supported" || no "8.12" "$OUT"
ic iface check nokind "$T/f"; want "8.13 a kind not on kind ls -> 2, lists the kinds" 2 "^error: .*no kind 'nokind' .*agent, eca, kernel, wca, webchat"

WK=$W/wk; mkdir -p "$WK/w"; x "$WK/w/.exec" "echo called > \"$WK/w.called\""; printf '{"meta": "meta.json"}' > "$WK/w/.aosm"; printf '{"ext": ["wca"]}' > "$WK/w/meta.json"
ic iface check wca "$WK/w"; [ "$RC" = 0 ] && [ "$OUT" = ok ] && [ ! -e "$WK/w.called" ] && ok "8.14 wca listed in the meta's ext -> ok, nothing called" || no "8.14" "rc=$RC $OUT $(ls "$WK")"
fake "$WK/wc" idle; ic iface check webchat "$WK/wc"; want "8.15 webchat status answering idle -> webchat, ok" 0 '^ok$'
fake "$WK/wr" running; ic iface check webchat "$WK/wr"; want "8.16 webchat status answering running -> 1, not of kind webchat" 1 "not of kind webchat .*'running'"

echo "# 9. the interfaces next door (proto9/iface) through iface-check"
IF=$(cd "$HERE/../iface" 2>/dev/null && pwd)
if [ -n "$IF" ] && [ -x "$IF/tools" ] && [ -x "$IF/tooldef" ]; then
  B=$(cd "$HERE/../tool/base" 2>/dev/null && pwd)
  [ -n "$B" ] && { ic iface check "$IF/tools" "$B"; want "9.1 proto9/tool/base fits iface/tools (every member fits tooldef)" 0 '^ok$'; }
  TS=$W/tools; mkdir -p "$TS/good" "$TS/bad" "$TS/.hidden"; x "$TS/good/.exec" cat; x "$TS/bad/.exec" cat
  printf '{"name": "good", "description": "", "inputSchema": {"type": "object"}}' > "$TS/good/tooldef.json"
  ic iface check "$IF/tools" "$TS"; want "9.2 a tools folder with one tool without tooldef.json -> 1, its reason" 1 "^$TS/bad/tooldef.json: missing\$"
  rm -r "$TS/bad"; ic iface check "$IF/tools" "$TS"; want "9.3 ... without it (.hidden is no tool) -> ok" 0 '^ok$'
  ic iface check "$IF/tools" "$T/f"; want "9.4 a file is no tools folder -> 1" 1 'not a folder'
  ic iface check "$IF/tooldef" "$TS/good"; want "9.5 iface/tooldef through iface-check" 0 '^ok$'
else no "9.x proto9/iface/tools and tooldef not next to this folder"; fi
. "$HERE/test-kind.sh"     # section 10: checking by kind

echo
echo "passed $P, failed $F  (work: $W)"
[ $F = 0 ]
