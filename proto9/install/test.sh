#!/bin/bash
# test.sh: checks proto9/install/install -- installs into a new scratch folder, checks the tree against
# proto9/spec/aos/home.md, then runs a kernel and an agent from the installed copy only (fake model, no network)
# and checks the installed tree did not change. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL".
# usage: proto9/install/test.sh > out.txt 2>&1      scratch: ~/.aos/scratch/install/test-<time>-XXXX/ (left in place)
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 300 "$0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
umask 022
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SCR=$HOME/.aos/scratch/install; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2
echo "scratch: $W"
H=$W/home          # the AOS_HOME under test
R=$W/run           # what runs (home.md rule 11): kernel root, bodies, logs
mkdir -p "$R"
PASS=0; FAIL=0; KPID=
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
c() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else no "$n"; fi; }
# waitfor COND TENTHS: poll a condition every 0.1 s, up to TENTHS tries (no fixed sleep)
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
cleanup() { [ -n "$KPID" ] && kill "$KPID" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
snap() { find "$H" -printf '%P %y %m %s %T@ %l\n' | LC_ALL=C sort; }

echo "# 1. install"
OUT=$("$HERE/install" "$H" 2>&1); rc=$?
[ $rc = 0 ] && ok "1.1 install <new folder> -> 0" || no "1.1 install <new folder> -> 0" "rc=$rc: $OUT"
OUT=$("$HERE/install" "$H" 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | head -1 | grep -q '^error: install: .*not empty' \
  && ok "1.2 install into a folder that is not empty -> 2, 'error: install: ... not empty', nothing changed" \
  || no "1.2 install into a non-empty folder -> 2" "rc=$rc: $OUT"
OUT=$("$HERE/install" "$W/with space" 2>&1); rc=$?
[ $rc = 2 ] && ok "1.3 a dest with white space -> 2 (home.md rule 1)" || no "1.3 a dest with white space -> 2" "rc=$rc"
rm -rf "$W/with space"

echo; echo "# 2. the layout (home.md)"
for d in bin lib src tool iface doc; do c "2.1 \$AOS_HOME/$d/ is a folder (rules 2-7)" test -d "$H/$d" -a ! -L "$H/$d"; done
c "2.2 nothing else at the top" bash -c '[ "$(ls -A "$0" | tr "\n" " ")" = "bin doc iface lib src tool " ]' "$H"
for x in kernel aoscall layout-check llm-kernel user-brain aos-user aos-mcp eca-llm schema-check iface-check iface-ls iface-test; do
  c "2.3 bin/$x: a link into lib/, executable (rules 2, 8, 9)" bash -c '[ -L "$0" ] && [ -x "$0" ] && case "$(realpath "$0")" in "$1"/lib/*) true;; *) false;; esac' "$H/bin/$x" "$H"
done
c "2.4 bin/ holds only executables (rule 8)" bash -c 'for f in "$0"/bin/*; do [ -f "$f" ] && [ -x "$f" ] || exit 1; done' "$H"
c "2.5 no .py module in bin/ (libraries go to lib/, rule 8)" bash -c '! ls "$0"/bin | grep -q "\.py$"' "$H"
c "2.6 src/alice: a source folder kernel exec can start (.exec runs) (rules 4, 9)" test -x "$H/src/alice/.exec"
c "2.7 src/llm: the llm kernel's source folder (.exec + llm/conf.json)" test -x "$H/src/llm/.exec" -a -f "$H/src/llm/llm/conf.json"
c "2.8 tool/<pack>/<tool>: tool/demo/echo and tool/demo/add/tooldef.json (rules 5, 10)" test -x "$H/tool/demo/echo" -a -f "$H/tool/demo/add/tooldef.json"
c "2.9 no 'packs' anywhere (rule 10)" bash -c '[ -z "$(find "$0" -name packs)" ]' "$H"
c "2.10 iface/tool and iface/tools (rule 6)" test -x "$H/iface/tool" -a -x "$H/iface/tools"
c "2.11 doc/README.md (rule 7)" test -s "$H/doc/README.md"
c "2.12 every link stays inside the tree (copied, not linked back to the repo)" bash -c 'find "$0" -type l | while read -r l; do case "$(realpath -m "$l")" in "$0"/*) ;; *) echo "$l"; exit 1;; esac; done | grep -q . && exit 1; exit 0' "$H"
c "2.13 every link resolves" bash -c '[ -z "$(find "$0" -xtype l)" ]' "$H"
c "2.14 no key in the tree: no *.key, conf.json has no key_file (rule 13)" bash -c '[ -z "$(find "$0" -name "*.key")" ] && ! grep -q key_file "$0/src/llm/llm/conf.json"' "$H"
c "2.15 nothing in the tree names the repo (no path back into it)" bash -c '! grep -rIl -- "$1" "$0"' "$H" "$(cd "$HERE/../.." && pwd)"
c "2.16 src/eca: an eca's source folder: .exec runs, agent/llm is the tree's own eca-llm (a relative path inside the tree; round 14)" \
  bash -c '[ -x "$0/src/eca/.exec" ] && read -r f r < "$0/src/eca/agent/llm" && case "$f" in /*) false;; esac && [ "$(realpath -m "$0/src/eca/agent/$f")" = "$0/lib/agent-1207/eca-llm" ] && [ -x "$0/src/eca/agent/$f" ]' "$H"

export AOS_HOME=$H
export PATH=$H/bin:/usr/bin:/bin
cd "$R" || exit 2
echo; echo "# 3. the checkers from bin/ (rule 2)"
for x in schema-check iface-check iface-ls iface-test; do c "3.1 $x --help -> 0" "$x" --help; done
OUT=$(iface-ls "$H/iface/tools" 2>&1); rc=$?
[ $rc = 0 ] && ok "3.2 iface-ls \$AOS_HOME/iface/tools -> 0" || no "3.2 iface-ls \$AOS_HOME/iface/tools -> 0" "rc=$rc: $(printf '%s' "$OUT" | head -2)"
# hole 162: iface/tool found tool_lib.py at ../py (only there in the repo); the installed copy has it in lib/checkers/
mkdir -p "$R/tt" && printf '#!/bin/sh\necho hi\n' > "$R/tt/hi" && chmod +x "$R/tt/hi" \
  && printf '{"name": "hi", "description": "Say hi.", "inputSchema": {"type": "object", "properties": {}}}\n' > "$R/tt/hi.json" \
  && printf '#!/bin/sh\n' > "$R/tt/bad" && chmod +x "$R/tt/bad"
OUT=$("$H/iface/tool" "$R/tt/hi" 2>&1); rc=$?
[ $rc = 0 ] && [ -z "$OUT" ] && ok "3.3 \$AOS_HOME/iface/tool <a tool that fits> -> 0, nothing printed (hole 162: finds lib/checkers/tool_lib.py)" || no "3.3 iface/tool from the tree (hole 162)" "rc=$rc: $(printf '%s' "$OUT" | head -3)"
OUT=$("$H/iface/tool" "$R/tt/bad" 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^$R/tt/bad.json: " && ! printf '%s' "$OUT" | grep -q Traceback && ok "3.4 ... a tool without T.json -> 1, one 'path: reason' line, no Traceback" || no "3.4 iface/tool on a tool that does not fit -> 1" "rc=$rc: $(printf '%s' "$OUT" | head -3)"
OUT=$("$H/iface/tools" "$R/tt" 2>&1); rc=$?
[ $rc = 1 ] && ! printf '%s' "$OUT" | grep -q Traceback && ok "3.5 \$AOS_HOME/iface/tools <the folder> -> 1 (it runs iface/tool next to it; bad does not fit)" || no "3.5 iface/tools from the tree" "rc=$rc: $(printf '%s' "$OUT" | head -3)"

BEFORE=$(snap)
echo; echo "# 4. run from the installed copy only (AOS_HOME=$H; running things under $R, rule 11)"
K=$R/K
kernel "$K" > "$R/kernel.out" 2>&1 & KPID=$!
waitfor '[ -S "$K/.sock" ]' 300 && ok "4.1 bin/kernel K: K/.sock comes up" || no "4.1 bin/kernel K: K/.sock comes up" "$(head -3 "$R/kernel.out")"
OUT=$(aoscall "$K" kernel exec "$H/src/alice" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -1)" = alice ] && ok "4.2 aoscall K kernel exec \$AOS_HOME/src/alice -> 0, alice" || no "4.2 kernel exec src/alice" "rc=$rc: $OUT"
A=$K/kernel/procs/alice
waitfor '[ -S "$A/.sock" ] && [ -S "$A/agent/.sock" ]' 300 && ok "4.3 alice is up (its .sock under K, not under AOS_HOME)" || no "4.3 alice is up"
OUT=$(aoscall "$A" agent ask 'use add {"a": 2, "b": 3}' 2>&1); rc=$?
[ $rc = 0 ] && printf '%s' "$OUT" | grep -q 'tool results: 5' && ok "4.4 agent ask 'use add {a:2,b:3}' (fake model, tool from tool/demo) -> 'tool results: 5'" || no "4.4 agent ask" "rc=$rc: $OUT"
OUT=$(aoscall "$A" agent ask hi 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = "echo: hi" ] && ok "4.5 agent ask hi -> 'echo: hi'" || no "4.5 agent ask hi" "rc=$rc: $OUT"
OUT=$(layout-check "$K" 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = ok ] && ok "4.6 bin/layout-check K -> ok (base spec 0.2.0 call rule 9)" || no "4.6 layout-check K" "rc=$rc: $OUT"
OUT=$(aoscall "$K" kernel exec "$H/src/llm" 2>&1); rc=$?
LN=$(printf '%s\n' "$OUT" | tail -1); LK=$K/kernel/procs/$LN
[ $rc = 0 ] && ok "4.7 kernel exec \$AOS_HOME/src/llm -> 0 ($LN)" || no "4.7 kernel exec src/llm" "rc=$rc: $OUT"
waitfor '[ -S "$LK/.sock" ]' 300 || true
OUT=$(aoscall "$LK" llm models 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^fake	' && ok "4.8 the llm kernel from src/llm: llm models -> fake (the shipped example)" || no "4.8 llm models" "rc=$rc: $OUT"
OUT=$(printf '{"system": "", "history": [{"role": "user", "text": "hi"}], "tools": []}' | aoscall "$LK" llm call --model fake 2>&1); rc=$?
[ $rc = 0 ] && printf '%s' "$OUT" | grep -q '"text"' && ok "4.9 llm call --model fake -> a reply" || no "4.9 llm call --model fake" "rc=$rc: $OUT"
OUT=$(aoscall "$K" kernel exec "$H/bin/user-brain" 2>&1); rc=$?
B=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
[ $rc = 0 ] && ok "4.10 kernel exec \$AOS_HOME/bin/user-brain -> 0" || no "4.10 kernel exec user-brain" "rc=$rc: $OUT"
waitfor '[ -S "$B/.sock" ]' 300 || true
OUT=$(AOS_USER=$B aos-user ls 2>&1); rc=$?
[ $rc = 0 ] && ok "4.11 bin/aos-user ls (AOS_USER=B) -> 0" || no "4.11 aos-user ls" "rc=$rc: $OUT"
# user.md header and rule 5: AOS_USER (absolute) is set in the shell's profile like AOS_HOME; here a fake profile in the run
# folder, read by a fresh bash that has no AOS_* of its own (the real profile is never touched)
PROF=$R/fake-profile
printf 'export AOS_HOME=%s\nexport PATH=$AOS_HOME/bin:/usr/bin:/bin\nexport AOS_USER=%s\n' "$H" "$B" > "$PROF"
OUT=$(env -u AOS_HOME -u AOS_USER bash --noprofile --norc -c '. "$0"; aos-user ls; echo "rc=$?"; aoscall "$AOS_USER" state' "$PROF" 2>&1); rc=$?
printf '%s\n' "$OUT" | grep -q '^rc=0$' && printf '%s\n' "$OUT" | tail -1 | grep -q '^running$' \
  && ok "4.12 a fake shell profile sets AOS_HOME, PATH, AOS_USER: a new shell runs aos-user ls -> 0, aoscall \$AOS_USER state -> running (user.md header, rule 5)" \
  || no "4.12 aos-user through a fake profile" "rc=$rc: $(printf '%s' "$OUT" | tail -3)"
OUT=$(env -u AOS_USER aos-user ls 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | head -1 | grep -q '^error: aos-user: AOS_USER' && ok "4.13 aos-user with no AOS_USER -> 2, 'error: aos-user: AOS_USER ...'" || no "4.13 aos-user with no AOS_USER -> 2" "rc=$rc: $OUT"
# aos mcp from bin/ (round 14): an MCP server over stdio for one agent's own tools
OUT=$(printf '%s\n' '{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}}' \
  '{"jsonrpc": "2.0", "method": "notifications/initialized"}' '{"jsonrpc": "2.0", "id": 2, "method": "tools/list"}' \
  '{"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "add", "arguments": {"a": 2, "b": 3}}}' \
  | AOS_AGENT_SELF=$A timeout 60 aos-mcp 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | python3 -c '
import json, sys
r = {m["id"]: m for m in map(json.loads, sys.stdin) if "id" in m}
names = sorted(t["name"] for t in r[2]["result"]["tools"])
ok = "add" in names and "echo" in names and r[3]["result"]["content"][0]["text"].strip() == "5" and not r[3]["result"]["isError"]
sys.exit(0 if ok else 1)' && ok "4.14 bin/aos-mcp (AOS_AGENT_SELF=alice): initialize, tools/list has add and echo, tools/call add {2,3} -> 5" \
  || no "4.14 bin/aos-mcp" "rc=$rc: $(printf '%s' "$OUT" | head -c 400)"
# the eca example source (round 14): starts, its llm is the tree's eca-llm; peek status needs no CLI and calls no model
OUT=$(aoscall "$K" kernel exec "$H/src/eca" 2>&1); rc=$?
EN=$(printf '%s\n' "$OUT" | tail -1); EA=$K/kernel/procs/$EN
waitfor '[ -S "$EA/.sock" ]' 300 || true
OUT2=$(aoscall "$EA" eca peek status 2>&1); rc2=$?
[ $rc = 0 ] && [ $rc2 = 0 ] && printf '%s\n' "$OUT2" | grep -q '^cli: claude --model haiku$' && printf '%s\n' "$OUT2" | grep -q '^screen: closed$' \
  && ok "4.15 kernel exec \$AOS_HOME/src/eca -> an eca; eca peek status -> cli: claude --model haiku, screen: closed (no model call)" \
  || no "4.15 src/eca + eca peek status" "rc=$rc/$rc2: $OUT | $OUT2"

echo; echo "# 5. stop"
for p in alice "$LN" "$(basename "$B")" "$EN"; do aoscall "$K" kernel kill "$p" >/dev/null 2>&1; done
kill "$KPID" 2>/dev/null
waitfor '! kill -0 "$KPID" 2>/dev/null' 300 && ok "5.1 the kernel ended" || no "5.1 the kernel ended"
KPID=
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 300 && ok "5.2 no process left with the scratch folder in its command line" || no "5.2 no process left" "$(pgrep -af -- "$W")"
AFTER=$(snap)
[ "$BEFORE" = "$AFTER" ] && ok "5.3 \$AOS_HOME is the same after the run: nothing written into it (rule 12)" \
  || no "5.3 \$AOS_HOME unchanged (rule 12)" "$(diff <(printf '%s\n' "$BEFORE") <(printf '%s\n' "$AFTER") | head -5)"
c "5.4 the running things are under the run folder, not AOS_HOME (rule 11)" test -d "$K/kernel/procs"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
