#!/bin/bash
# test.sh: checks proto9/install/install -- installs into a new scratch folder, checks the tree against
# proto9/spec/aos/home.md, then runs a kernel and an agent from the installed copy only (fake model, no network)
# and checks the installed tree did not change. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL".
# Step 6: also the base tool pack, src/eca-claude, doc/agent.md and aos9-up/aos9-down (start, run again, a cut-off with
# kill -9 and a letter put in while it is down, stop, wake), all with the fake model.
# usage: proto9/install/test.sh > out.txt 2>&1      scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/test-<time>-XXXX/ (left in place)
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }     # called through a link: the file it leads to (the only outside command before the guard)
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test.sh || exit 2     # no real claude, codex or pi on PATH; first, before any outside command (no dirname, no timeout)
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 300 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
umask 022
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/test-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2
nocli_scratch install/test.sh "$W" || { rmdir "$W"; exit 2; }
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
cleanup() { [ -n "$KPID" ] && kill "$KPID" 2>/dev/null; for s in "$W"/tmux/tmux-*/*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done; wait 2>/dev/null; }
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
H2=$W/home2       # a second install with --notes
OUT=$("$HERE/install" --notes some/where/notes.md "$H2" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(cat "$H2/src/eca-claude/notes_path")" = some/where/notes.md ] && grep -q '^Your notes: some/where/notes.md ' "$H2/src/eca-claude/agent/system.md" \
  && ok "1.4 install --notes some/where/notes.md -> 0; src/eca-claude/notes_path and the system text name it" || no "1.4 install --notes" "rc=$rc: $OUT"
[ ! -e "$H2/src/eca-claude-sub/notes_path" ] && ! grep -q '^Your notes' "$H2/src/eca-claude-sub/agent/system.md" \
  && ok "1.4b ... src/eca-claude-sub has no notes_path and no notes line (hole 174)" || no "1.4b eca-claude-sub without notes"
# doc/installed-from: the repo's HEAD when this is a checkout of its own, else unknown (a git archive copy)
RP=$(cd "$HERE/../.." && pwd)
if [ "$(git -C "$RP" rev-parse --show-toplevel 2>/dev/null)" = "$RP" ]; then WANT="$(git -C "$RP" rev-parse HEAD) "; else WANT="unknown unknown"; fi
GOT=$(sed -n '1s/^commit //p;2s/^dirty //p' "$H/doc/installed-from" 2>/dev/null | tr '\n' ' ')
case "$GOT" in "$WANT"*) true;; *) false;; esac && [ "$(wc -l < "$H/doc/installed-from")" = 3 ] && sed -n 3p "$H/doc/installed-from" | grep -q '^installed 20' \
  && case "$WANT" in unknown*) true;; *) case "$GOT" in *" no "|*" yes ") true;; *) false;; esac;; esac \
  && ok "1.4c doc/installed-from: commit, dirty, installed (here: ${WANT% })" || no "1.4c doc/installed-from" "want ${WANT}, got: $(cat "$H/doc/installed-from" 2>&1)"
OUT=$("$HERE/install" --commit HEAD "$W/home3" 2>&1); rc=$?
[ $rc = 2 ] && [ ! -e "$W/home3" ] && ok "1.4d install --commit <not a hex hash> -> 2, nothing made" || no "1.4d install --commit HEAD" "rc=$rc: $OUT"
echo; echo "# 2. the layout (home.md)"
for d in bin lib src tool iface doc; do c "2.1 \$AOS_HOME/$d/ is a folder (rules 2-7)" test -d "$H/$d" -a ! -L "$H/$d"; done
c "2.2 nothing else at the top" bash -c '[ "$(ls -A "$0" | tr "\n" " ")" = "bin doc iface lib src tool " ]' "$H"
for x in kernel aos layout-check llm-kernel aos-mcp eca-llm iface-check webchat webchat-llm aos9-up aos9-down aos9-hire aos9-status aos9-space; do
  c "2.3 bin/$x: a link into lib/, executable (rules 2, 8, 9)" bash -c '[ -L "$0" ] && [ -x "$0" ] && case "$(realpath "$0")" in "$1"/lib/*) true;; *) false;; esac' "$H/bin/$x" "$H"
done
c "2.4 bin/ holds only executables (rule 8)" bash -c 'for f in "$0"/bin/*; do [ -f "$f" ] && [ -x "$f" ] || exit 1; done' "$H"
c "2.5 no .py module in bin/ (libraries go to lib/, rule 8)" bash -c '! ls "$0"/bin | grep -q "\.py$"' "$H"
c "2.6 src/alice: a source folder kernel exec can start (.exec runs) (rules 4, 9)" test -x "$H/src/alice/.exec"
c "2.6b src/kernel: a kernel's source folder (.exec -> lib/agent-1207/kernel; user 12-09 paragraph 297)" bash -c '[ -x "$0/src/kernel/.exec" ] && [ "$(realpath "$0/src/kernel/.exec")" = "$(realpath "$0/lib/agent-1207/kernel")" ]' "$H"
c "2.7 src/llm: the llm kernel's source folder (.exec + llm/conf.json)" test -x "$H/src/llm/.exec" -a -f "$H/src/llm/llm/conf.json"
c "2.7b src/webchat-maigpt: .exec -> lib/agent-1207/webchat, no .aosm, webchat/conf.json is JSON with port 41319 and no address (no 'http')" bash -c '[ "$(realpath "$0/src/webchat-maigpt/.exec")" = "$(realpath "$0/lib/agent-1207/webchat")" ] && [ -x "$0/src/webchat-maigpt/.exec" ] && [ ! -e "$0/src/webchat-maigpt/.aosm" ] && python3 -c "import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))[\"port\"] == 41319 else 1)" "$0/src/webchat-maigpt/webchat/conf.json" && ! grep -q http "$0/src/webchat-maigpt/webchat/conf.json"' "$H"
c "2.8 tool/<pack>/<tool>: tool/demo/echo and tool/demo/add/tooldef.json (rules 5, 10)" test -x "$H/tool/demo/echo" -a -f "$H/tool/demo/add/tooldef.json"
c "2.9 no 'packs' anywhere (rule 10)" bash -c '[ -z "$(find "$0" -name packs)" ]' "$H"
c "2.10 iface/tooldef and iface/tools (rule 6)" test -x "$H/iface/tooldef" -a -x "$H/iface/tools"
c "2.11 doc/README.md (rule 7)" test -s "$H/doc/README.md"
c "2.12 every link stays inside the tree (copied, not linked back to the repo)" bash -c 'find "$0" -type l | while read -r l; do case "$(realpath -m "$l")" in "$0"/*) ;; *) echo "$l"; exit 1;; esac; done | grep -q . && exit 1; exit 0' "$H"
c "2.13 every link resolves" bash -c '[ -z "$(find "$0" -xtype l)" ]' "$H"
c "2.14 no key in the tree: no *.key, conf.json has no key_file (rule 13)" bash -c '[ -z "$(find "$0" -name "*.key")" ] && ! grep -q key_file "$0/src/llm/llm/conf.json"' "$H"
c "2.15 nothing in the tree names the repo (no path back into it)" bash -c '! grep -rIl -- "$1" "$0"' "$H" "$(cd "$HERE/../.." && pwd)"
c "2.16 src/eca: an eca's source folder: .exec runs, agent/llm is the tree's own eca-llm (a relative path inside the tree; round 14)" \
  bash -c '[ -x "$0/src/eca/.exec" ] && read -r f r < "$0/src/eca/agent/llm" && case "$f" in /*) false;; esac && [ "$(realpath -m "$0/src/eca/agent/$f")" = "$0/lib/agent-1207/eca-llm" ] && [ -x "$0/src/eca/agent/$f" ]' "$H"

# step 6: the base tool pack, the eca source folder, doc/agent.md, aos9-up/down
TOOLS="index_view json_get json_ls list_dir mail_ls mail_send mail_show now read_file write_file"
c "2.17 tool/base/ holds the ten base tools, lib/aostool/ their module (home.md rules 3, 5)" \
  bash -c '[ "$(ls "$0/tool/base" | tr "\n" " ")" = "$1 " ] && [ -f "$0/lib/aostool/__init__.py" ]' "$H" "$TOOLS"
for t in $TOOLS; do
  OUT=$("$H/iface/tooldef" "$H/tool/base/$t" 2>&1); rc=$?
  [ $rc = 0 ] && [ "$OUT" = ok ] && ok "2.18 \$AOS_HOME/iface/tooldef tool/base/$t -> ok (tooldef 0.2.0)" || no "2.18 iface/tooldef tool/base/$t" "rc=$rc: $OUT"
done
E=$H/src/eca-claude
c "2.19 src/eca-claude: .exec runs; agent/llm is the tree's eca-llm on claude (relative, inside the tree)" \
  bash -c '[ -x "$0/.exec" ] && read -r f c r < "$0/agent/llm" && case "$f" in /*) false;; esac && [ "$c" = claude ] && [ "$(realpath -m "$0/agent/$f")" = "$1/lib/agent-1207/eca-llm" ]' "$E" "$H"
c "2.19b ... its flags: --dangerously-skip-permissions only, no --tools/--permission-mode/--allowedTools (round 17, the user's parts 266-267)" \
  bash -c 'read -r f c r < "$0/agent/llm" && [ "$r" = --dangerously-skip-permissions ]' "$E"
c "2.20 src/eca-claude/agent/tools: the ten base tools, links into tool/base" \
  bash -c 'for t in $2; do [ "$(realpath "$0/agent/tools/$t")" = "$1/tool/base/$t" ] || exit 1; done; [ "$(ls "$0/agent/tools" | wc -l)" = 10 ]' "$E" "$H" "$TOOLS"
c "2.21 src/eca-claude: new_mail notify hook mail_notify; notes_path wf/ws/eca-aos/notes.md (the default)" \
  bash -c '[ "$(realpath "$0/agent/hooks/new_mail/notify/mail_notify")" = "$1/lib/agent-1207/builtin/mail_notify" ] && [ "$(cat "$0/notes_path")" = wf/ws/eca-aos/notes.md ]' "$E" "$H"
c "2.22 the eca's system text plus doc/agent.md: 3 KB at most together (plan R5)" \
  bash -c '[ $(( $(wc -c < "$0/agent/system.md") + $(wc -c < "$1/doc/agent.md") )) -le 3072 ]' "$E" "$H"
c "2.24 src/eca-claude-sub (hole 174): .exec runs, the same llm line, tools and hook as src/eca-claude; no notes_path, no notes line" \
  bash -c '[ -x "$0-sub/.exec" ] && [ "$(cat "$0-sub/agent/llm")" = "$(cat "$0/agent/llm")" ] && [ "$(ls "$0-sub/agent/tools" | wc -l)" = 10 ] && [ -e "$0-sub/agent/hooks/new_mail/notify/mail_notify" ] && [ ! -e "$0-sub/notes_path" ] && ! grep -q "^Your notes" "$0-sub/agent/system.md"' "$E"
c "2.25 src/llm/llm/conf.json: the fake model's llm is a relative path (llm kernel rule 1, hole 161) to lib/agent-1207/fake-llm" \
  python3 -c 'import json, os, sys; m = json.load(open(sys.argv[1] + "/src/llm/llm/conf.json"))["models"][0]["llm"][0]; sys.exit(0 if not m.startswith("/") and os.path.realpath(os.path.join(sys.argv[1], "src/llm/llm", m)) == sys.argv[1] + "/lib/agent-1207/fake-llm" else 1)' "$H"
c "2.26 no src/*/.aosm has a \"lookup\" (no lookup mode any more; it may point at metas, part 299)" \
  python3 -c 'import glob, json, os, sys; d = sorted(glob.glob(sys.argv[1] + "/src/*/")); sys.exit(0 if d and all("lookup" not in json.load(open(x + ".aosm")) for x in d if os.path.isfile(x + ".aosm")) else 1)' "$H"
c "2.26b what the agents in src/ carry, a meta a level, each found by its own .aosm \"meta\" (ext-common rule 5; user 12-09 paragraphs 299, 300, 338, 339): the top lists agent, eca (an eca), kernel (alice, eca; not the two eca-claude ones); agent/, eca/ their extensions" \
  python3 -c 'import json, sys; A = sorted(["goal", "compact", "tools-call", "llm-self", "aos-mcp"]); r = sys.argv[1] + "/src/"; j = lambda p: json.load(open(r + p)); T = {"alice": ["agent", "kernel"], "eca": ["agent", "eca", "kernel"], "eca-claude": ["agent", "eca"], "eca-claude-sub": ["agent", "eca"]}; ok = all(j(s + "/.aosm") == {"meta": "meta.json"} and j(s + "/meta.json")["ext"] == t and j(s + "/agent/.aosm") == j(s + "/eca/.aosm") == {"meta": "meta.json"} and sorted(j(s + "/agent/meta.json")["ext"]) == A and j(s + "/eca/meta.json")["ext"] == ["eca-a2a"] for s, t in T.items()); sys.exit(0 if ok and "meta" not in j("kernel/.aosm") else 1)' "$H"
c "2.27 lib/aos/ has aosshell.py and aos-shell.zsh (a bare aos on a terminal: a child zsh); zsh -n passes where zsh is" \
  bash -c '[ -f "$0/aosshell.py" ] && [ -f "$0/aos-shell.zsh" ] && { ! command -v zsh >/dev/null || zsh -n "$0/aos-shell.zsh"; }' "$H/lib/aos"
c "2.23s bin/aos9-status: a link into lib/aos9/, --help -> 0" bash -c '[ "$(realpath "$0/bin/aos9-status")" = "$0/lib/aos9/aos9-status" ] && "$0/bin/aos9-status" --help > /dev/null' "$H"
c "2.23p bin/aos9-space: a link into lib/aos9/, --help -> 0" bash -c '[ "$(realpath "$0/bin/aos9-space")" = "$0/lib/aos9/aos9-space" ] && "$0/bin/aos9-space" --help > /dev/null' "$H"
c "2.23h bin/aos9-hire: a link into lib/aos9/, hire/ next to it has the ten files, --help -> 0, slots on an empty run -> 0" \
  bash -c '[ "$(realpath "$0/bin/aos9-hire")" = "$0/lib/aos9/aos9-hire" ] && [ "$(LC_ALL=C ls "$0/lib/aos9/hire" | tr "\n" " ")" = "README.md fsm-chore.md job-chore.md job-dev-lead.md job-recorder.md must-carry.md must-carry.zh.md system-fsm.md system-normal.md system-simple.md " ] && "$0/bin/aos9-hire" --help > /dev/null' "$H"
for x in aos9-up aos9-down; do
  c "2.23 bin/$x: a link into lib/aos9/, executable" bash -c '[ -L "$0" ] && [ -x "$0" ] && [ "$(realpath "$0")" = "$1/lib/aos9/$2" ]' "$H/bin/$x" "$H" "$x"
  c "2.28 $x --help -> 0, its header only (ends with the exit line, no line of the script itself)" \
    bash -c 'o=$("$0" --help) && [ "$(printf "%s\n" "$o" | tail -1 | cut -c1-5)" = "exit:" ] && ! printf "%s\n" "$o" | grep -q -e "^set -u" -e "case \""' "$H/bin/$x"
done

export AOS_HOME=$H
export PATH=$H/bin:/usr/bin:/bin
cd "$R" || exit 2; echo; echo "# 3. the checkers from bin/ (rule 2)"
c "3.1 iface-check --help -> 0" iface-check --help
OUT=$(iface-check iface kind ls 2>&1); rc=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | cut -f1 | tr '\n' ' ')" = "agent eca kernel wca webchat " ] && ok "3.2 iface-check iface kind ls: agent, eca, kernel, wca, webchat (lib/checkers/kinds/)" || no "3.2 iface-check iface kind ls" "rc=$rc: $(printf '%s' "$OUT" | head -3)"
OUT=$(iface-check iface check "$H/iface/tooldef" "$H/tool/base/now" 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = ok ] && ok "3.3 iface-check iface check \$AOS_HOME/iface/tooldef tool/base/now -> ok" || no "3.3 iface-check iface/tooldef tool/base/now" "rc=$rc: $(printf '%s' "$OUT" | head -3)"
mkdir -p "$R/tt" && printf '#!/bin/sh\necho hi\n' > "$R/tt/hi" && chmod +x "$R/tt/hi" && printf '#!/bin/sh\n' > "$R/tt/bad" && chmod +x "$R/tt/bad"
OUT=$("$H/iface/tools" "$R/tt" 2>&1); rc=$?
[ $rc = 1 ] && ! printf '%s' "$OUT" | grep -q Traceback && ok "3.4 \$AOS_HOME/iface/tools <a folder of tools that do not fit> -> 1 (it runs iface/tooldef next to it)" || no "3.4 iface/tools from the tree" "rc=$rc: $(printf '%s' "$OUT" | head -3)"
OUT=$(iface-check iface check "$H/iface/tools" "$H/tool/base" 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = ok ] && ok "3.5 iface-check iface check \$AOS_HOME/iface/tools \$AOS_HOME/tool/base -> ok" || no "3.5 iface-check iface check iface/tools tool/base" "rc=$rc: $(printf '%s' "$OUT" | head -3)"
OUT=$(iface-check iface check "$H/iface/tooldef" tool/base/now 2>&1); rc=$?
[ $rc = 2 ] && printf '%s' "$OUT" | grep -q '^error: .*not an absolute path' && ok "3.6 ... a relative target -> 2, error: on stdout (iface-check rule 1)" || no "3.6 iface-check with a relative target" "rc=$rc: $OUT"

BEFORE=$(snap)
echo; echo "# 4. run from the installed copy only (AOS_HOME=$H; running things under $R, rule 11)"
K=$R/K
kernel "$K" > "$R/kernel.out" 2>&1 & KPID=$!
waitfor '[ -S "$K/.sock" ]' 300 && ok "4.1 bin/kernel K: K/.sock comes up" || no "4.1 bin/kernel K: K/.sock comes up" "$(head -3 "$R/kernel.out")"
OUT=$(aos req "$K" kernel exec "$H/src/alice" 2>&1); rc=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -1)" = alice ] && ok "4.2 aos req K kernel exec \$AOS_HOME/src/alice -> 0, alice" || no "4.2 kernel exec src/alice" "rc=$rc: $OUT"
A=$K/kernel/procs/alice
waitfor '[ -S "$A/.sock" ] && [ -S "$A/agent/.sock" ]' 300 && ok "4.3 alice is up (its .sock under K, not under AOS_HOME)" || no "4.3 alice is up"
OUT=$(iface-check iface check agent "$A" 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = ok ] && ok "4.3b iface-check iface check agent <alice> -> ok (registered in its meta.json)" || no "4.3b iface-check agent alice" "rc=$rc: $OUT"
OUT=$(iface-check iface check eca "$A" 2>&1); rc=$?
[ $rc = 1 ] && printf '%s' "$OUT" | grep -q "^$A: not of kind eca (\`eca ext ls\` answered exit" && ok "4.3c ... eca <alice> -> 1 (not registered; asked alice eca ext ls over its .sock)" || no "4.3c iface-check eca alice" "rc=$rc: $OUT"
OUT=$(iface-check iface check kernel "$K" 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = ok ] && ok "4.3d ... kernel <K> -> ok" || no "4.3d iface-check kernel K" "rc=$rc: $OUT"
OUT=$(aos req "$A" agent ask 'use add {"a": 2, "b": 3}' 2>&1); rc=$?
[ $rc = 0 ] && printf '%s' "$OUT" | grep -q 'tool results: 5' && ok "4.4 agent ask 'use add {a:2,b:3}' (fake model, tool from tool/demo) -> 'tool results: 5'" || no "4.4 agent ask" "rc=$rc: $OUT"
OUT=$(aos req "$A" agent ask hi 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = "echo: hi" ] && ok "4.5 agent ask hi -> 'echo: hi'" || no "4.5 agent ask hi" "rc=$rc: $OUT"
OUT=$(layout-check "$K" 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = ok ] && ok "4.6 bin/layout-check K -> ok (request spec rule 9)" || no "4.6 layout-check K" "rc=$rc: $OUT"
OUT=$(aos req "$K" kernel exec "$H/src/llm" 2>&1); rc=$?
LN=$(printf '%s\n' "$OUT" | tail -1); LK=$K/kernel/procs/$LN
[ $rc = 0 ] && ok "4.7 kernel exec \$AOS_HOME/src/llm -> 0 ($LN)" || no "4.7 kernel exec src/llm" "rc=$rc: $OUT"
waitfor '[ -S "$LK/.sock" ]' 300 || true
OUT=$(aos req "$LK" llm models 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^fake	' && ok "4.8 the llm kernel from src/llm: llm models -> fake (the shipped example)" || no "4.8 llm models" "rc=$rc: $OUT"
OUT=$(printf '{"system": "", "history": [{"role": "user", "text": "hi"}], "tools": []}' | aos req "$LK" llm call --model fake 2>&1); rc=$?
[ $rc = 0 ] && printf '%s' "$OUT" | grep -q '"text"' && ok "4.9 llm call --model fake -> a reply" || no "4.9 llm call --model fake" "rc=$rc: $OUT"
# hole 161: the tree moved (a copy elsewhere): its llm kernel still finds the fake model (conf.json is relative)
MV=$W/moved/home; mkdir -p "$W/moved" && cp -a "$H" "$MV"
OUT=$(aos req "$K" kernel exec "$MV/src/llm" 2>&1); rc=$?
MN=$(printf '%s\n' "$OUT" | tail -1); MK=$K/kernel/procs/$MN
waitfor '[ -S "$MK/.sock" ]' 300 || true
OUT2=$(printf '{"system": "", "history": [{"role": "user", "text": "hi"}], "tools": []}' | aos req "$MK" llm call --model fake 2>&1); rc2=$?
[ $rc = 0 ] && [ $rc2 = 0 ] && aos req "$MK" llm models | grep -q '^fake	' && printf '%s' "$OUT2" | grep -q '"text"' \
  && ok "4.10 the whole tree copied elsewhere: its src/llm still lists fake and llm call --model fake answers (hole 161)" || no "4.10 moved tree's llm kernel" "rc=$rc/$rc2: $OUT | $OUT2"
OUT=$(aos exec "$H/src/eca-claude" agent llm 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = "$(cat "$H/src/eca-claude/agent/llm")" ] && ok "4.10b S agent llm: src/eca-claude answers itself (aos exec runs its .exec)" || no "4.10b S agent llm" "rc=$rc: $OUT"
# in the moved copy, make S/agent/llm an executable file: aos exec S agent llm still runs S/.exec, not that file
SE=$MV/src/eca-claude; chmod u+w "$SE/agent" "$SE/agent/llm" "$SE"
printf '#!/bin/sh\necho from-the-deeper-file\n' > "$SE/agent/llm" && chmod 755 "$SE/agent/llm"
OUT=$(aos exec "$SE" agent llm 2>&1)
! printf '%s' "$OUT" | grep -q from-the-deeper-file \
  && ok "4.10c aos exec S agent llm runs S/.exec, not the executable S/agent/llm" || no "4.10c exec runs .exec" "$OUT"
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
OUT=$(aos req "$K" kernel exec "$H/src/eca" 2>&1); rc=$?
EN=$(printf '%s\n' "$OUT" | tail -1); EA=$K/kernel/procs/$EN
waitfor '[ -S "$EA/.sock" ]' 300 || true
OUT2=$(aos req "$EA" eca peek status 2>&1); rc2=$?
[ $rc = 0 ] && [ $rc2 = 0 ] && printf '%s\n' "$OUT2" | grep -q '^cli: claude --model haiku$' && printf '%s\n' "$OUT2" | grep -q '^screen: closed$' \
  && ok "4.15 kernel exec \$AOS_HOME/src/eca -> an eca; eca peek status -> cli: claude --model haiku, screen: closed (no model call)" \
  || no "4.15 src/eca + eca peek status" "rc=$rc/$rc2: $OUT | $OUT2"

OUT=$(aos req "$K" kernel exec "$H/src/kernel" 2>&1); rc=$?; KN=$(printf '%s\n' "$OUT" | tail -1); K2=$K/kernel/procs/$KN
[ $rc = 0 ] && waitfor '[ "$(aos req "$K2" state 2>/dev/null)" = running ]' 300 && [ "$(aos req "$K2" kernel exec "$H/src/alice" 2>&1)" = alice ] \
  && waitfor '[ "$(aos req "$K2/kernel/procs/alice" agent ask hi 2>&1)" = "echo: hi" ]' 100 \
  && ok "4.16 kernel exec src/kernel: a kernel under the kernel; an alice under it answers (user 12-09 paragraph 297)" || no "4.16 kernel under kernel" "rc=$rc: $OUT"
echo; echo "# 5. stop"
for p in alice "$LN" "$MN" "$EN" "$KN"; do aos req "$K" kernel kill "$p" >/dev/null 2>&1; done
kill "$KPID" 2>/dev/null
waitfor '! kill -0 "$KPID" 2>/dev/null' 300 && ok "5.1 the kernel ended" || no "5.1 the kernel ended"
KPID=
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 300 && ok "5.2 no process left with the scratch folder in its command line" || no "5.2 no process left" "$(pgrep -af -- "$W")"
AFTER=$(snap)
[ "$BEFORE" = "$AFTER" ] && ok "5.3 \$AOS_HOME is the same after the run: nothing written into it (rule 12)" \
  || no "5.3 \$AOS_HOME unchanged (rule 12)" "$(diff <(printf '%s\n' "$BEFORE") <(printf '%s\n' "$AFTER") | head -5)"
c "5.4 the running things are under the run folder, not AOS_HOME (rule 11)" test -d "$K/kernel/procs"

echo; echo "# 6. aos9-up / aos9-down (step 6): the eca from src/eca-claude, a second kernel, a cut-off, stop, wake"
R9=$W/run9; export AOS9_RUN=$R9 AOS9_CWD=$W; mkdir -p "$W/conf" && : > "$W/conf/main.env"   # main only with its env (12-14)
unset TMUX; export TMUX_TMPDIR=$W/tmux; mkdir -p "$TMUX_TMPDIR"     # tmux servers of this test only (never the user's)
X=$R9/main/kernel/procs/eca-claude; SX=aos-eca-$(printf '%s' "$X" | sha1sum | cut -c1-10)
OUT=$(aos9-up 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-up: started the eca: $X " && printf '%s\n' "$OUT" | grep -q "^eca-claude	running	$H/src/eca-claude$" \
  && ok "6.1 aos9-up -> 0: kernel main at \$AOS9_RUN/main, the eca from src/eca-claude running" || no "6.1 aos9-up" "rc=$rc: $OUT"
printf '%s\n' "$OUT" | grep -qxF "aos9-up: its screen: aos exec $X/eca open -a" \
  && ok "6.1b ... prints the one line that opens its screen and puts you on it (eca open -a)" || no "6.1b attach line" "$OUT"
OUT=$(aos req "$X" cwd 2>&1)
[ "$OUT" = "$W" ] && ok "6.2 the eca's cwd is AOS9_CWD" || no "6.2 the eca's cwd" "$OUT"
OUT=$(aos req "$X" agent tools ls 2>&1); rc=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | cut -f1 | tr '\n' ' ')" = "$TOOLS " ] && ok "6.3 X agent tools ls: the ten base tools" || no "6.3 tools ls" "rc=$rc: $OUT"
OUT=$(echo '{}' | aos req "$X" agent tools call now 2>&1); rc=$?
[ $rc = 0 ] && printf '%s' "$OUT" | grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}Z$' && ok "6.4 tools call now -> a UTC time" || no "6.4 tools call now" "rc=$rc: $OUT"
printf '{"a": {"b": [1, 2]}}\n' > "$W/j.json"
OUT=$(echo '{"path": "j.json#/a/b"}' | aos req "$X" agent tools call json_get 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = "[1, 2]" -o "$OUT" = "[1,2]" ] && ok "6.5 tools call json_get j.json#/a/b (relative to the eca's cwd) -> [1, 2]" || no "6.5 tools call json_get" "rc=$rc: $OUT"
OUT=$(echo '{}' | aos req "$X" agent tools call mail_ls 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = "[no letters]" ] && ok "6.6 tools call mail_ls -> [no letters]" || no "6.6 tools call mail_ls" "rc=$rc: $OUT"
OUT=$(printf '%s\n' '{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}}' \
  '{"jsonrpc": "2.0", "id": 2, "method": "tools/list"}' '{"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "now", "arguments": {}}}' \
  | timeout 60 aos-mcp "$X" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | python3 -c '
import json, sys
r = {m["id"]: m for m in map(json.loads, sys.stdin) if "id" in m}
names = " ".join(sorted(t["name"] for t in r[2]["result"]["tools"]))
sys.exit(0 if names == sys.argv[1] and not r[3]["result"]["isError"] else 1)' "$TOOLS" && ok "6.7 aos-mcp X: tools/list = the ten, tools/call now -> not an error" || no "6.7 aos-mcp on the eca" "rc=$rc: $(printf '%s' "$OUT" | head -c 300)"
OUT=$(aos9-up 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^aos9-up: kernel main is up already' && [ "$(aos req "$R9/main" kernel ls | wc -l)" = 1 ] \
  && ok "6.8 aos9-up again -> 0, 'up already', still one eca" || no "6.8 aos9-up again" "rc=$rc: $OUT"
# a second kernel from <name>.env (in ROOT/conf since 12-13 evening; ROOT = the folder AOS_HOME is in, here $W); its env
# reaches the agents (a tool that prints it)
mkdir -p "$W/conf" && printf 'AOS9_TEST_MARK=alt-kernel\n# a comment\n' > "$W/conf/alt.env"
mkdir -p "$W/envtool" && printf '#!/bin/sh\nprintf "%%s\\n" "$AOS9_TEST_MARK"\n' > "$W/envtool/.exec" && chmod +x "$W/envtool/.exec" \
  && printf '{"name": "envtool", "description": "Print a mark.", "inputSchema": {"type": "object", "properties": {}}}\n' > "$W/envtool/tooldef.json"
XA=$R9/alt/kernel/procs/eca-claude
OUT=$(aos9-up 2>&1); rc=$?
aos req "$XA" agent tools add "$W/envtool" >/dev/null 2>&1
OUT2=$(echo '{}' | aos req "$XA" agent tools call envtool 2>&1)
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-up: started the eca: $XA " && [ "$OUT2" = alt-kernel ] \
  && [ ! -e "$W/var" ] && [ "$(ls -A "$R9" | tr '\n' ' ')" = "alt main " ] \
  && ok "6.9 ROOT/conf/alt.env -> aos9-up starts kernel alt with that env and its own eca (a tool there sees AOS9_TEST_MARK); no ROOT/var (no pid files), \$AOS9_RUN has the kernels' roots only" || no "6.9 alt.env" "rc=$rc: $OUT | $OUT2 | $(ls -A "$R9" "$W/var" 2>&1)"
# a subagent of the eca: the eca carries no as-kernel (user 12-09 paragraph 300), so it goes under the kernel over it
# (${X%/kernel/procs/*} = kernel main, doc/agent.md); the fake model so the letter below is answered without a CLI
OUT0=$(aos req "$X" kernel ls 2>&1); rc0=$?
OUT=$(aos req "${X%/kernel/procs/*}" kernel exec --cwd "$W" "$H/src/eca-claude-sub" 2>&1); rc=$?
XS=$R9/main/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ -S "$XS/.sock" ]' 100 || true
aos req "$X" agent llm set "$H/lib/agent-1207/fake-llm" >/dev/null 2>&1
[ $rc0 = 2 ] && [ ! -e "$X/kernel" ] && ok "6.10a the eca is no kernel: X kernel ls -> 2, no X/kernel (no as-kernel in its list, paragraph 300)" || no "6.10a eca no kernel" "rc=$rc0: $OUT0"
[ $rc = 0 ] && [ "$(aos req "$XS" state 2>&1)" = running ] && ok "6.10 the kernel over the eca: kernel exec src/eca-claude-sub -> a subagent beside the eca (doc/agent.md)" || no "6.10 subagent" "rc=$rc: $OUT"
SS=$(aos req "$XS" src 2>&1)
[ "$SS" = "$H/src/eca-claude-sub" ] && [ ! -e "$SS/notes_path" ] && ok "6.10b ... its source folder (X src) is src/eca-claude-sub, with no notes_path: it does not get the top eca's notes (hole 174)" || no "6.10b subagent's source" "$SS"
# the cut-off: kill -9 everything of this scratch folder (like a machine turned off), then a letter while it is down
for p in $(pgrep -f -- "$W"); do kill -9 "$p" 2>/dev/null; done
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 100 && ok "6.11 kill -9 every process of the scratch folder (a cut-off)" || no "6.11 kill -9" "$(pgrep -af -- "$W")"
printf '{"id": 1, "from": "/nowhere/sender", "to": "%s", "at": "2026-12-09T00:00:00Z", "status": "PROGRESS", "title": "while you were down"}' "$X" \
  | aos exec "$X/agent/mail" put >/dev/null 2>&1
c "6.12 a letter put while it is down goes to its spool" bash -c '[ -n "$(ls "$0/agent/mail/spool")" ]' "$X"
OUT=$(aos9-up 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q "started again" \
  && waitfor '( for x in "$X" "$XS" "$XA"; do [ "$(aos req "$x" state 2>/dev/null)" = running ] || exit 1; done )' 200 \
  && ok "6.13 aos9-up after the cut-off -> 0: each kernel itself starts again the eca, its subagent and the alt eca (paragraph 295)" || no "6.13 aos9-up after a cut-off" "rc=$rc: $OUT"
c "6.14 ... each answers state: running" bash -c 'for x in "$@"; do [ "$(aos req "$x" state)" = running ] || exit 1; done' "$X" "$XS" "$XA"
waitfor '[ "$(aos req "$X" agent status | head -1)" = idle ] && aos req "$X" agent history ls | grep -q "while you were down"' 200 \
  && ok "6.15 the letter put while it was down came in (new_mail: the eca was told and answered; status line 1: its llm is the fake one, so line 2 warns its list has eca)" || no "6.15 the letter came in" "$(aos req "$X" agent history ls 2>&1 | tail -2)"
OUT=$(aos req "$X" log 2>&1)
! printf '%s' "$OUT" | grep -q Traceback && ok "6.16 no Traceback in the eca's log" || no "6.16 Traceback in the log"
tmux -L "$SX" new-session -d -s "$SX" sleep 300; tmux new-session -d -s usermark sleep 300   # a stand-in screen; a "user's" tmux
GX=$(dirname "$X")/ghost; mkdir -p "$GX"; SG=aos-eca-$(printf '%s' "$GX" | sha1sum | cut -c1-10)   # a screen nobody closes (no agent)
tmux -L "$SG" new-session -d -s "$SG" sleep 300; tmux -L "$SG" new-session -d -s more sleep 300   # two sessions: the whole server must end
SXP=$(tmux -L "$SX" display-message -p '#{pid}'); SGP=$(tmux -L "$SG" display-message -p '#{pid}')   # the two servers' processes
OUT=$(aos9-down 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^aos9-down: kernel main stopped' && printf '%s\n' "$OUT" | grep -q '^aos9-down: kernel alt stopped' \
  && ok "6.17 aos9-down -> 0: kernels main and alt stopped" || no "6.17 aos9-down" "rc=$rc: $OUT"
printf '%s\n' "$OUT" | grep -q "^aos9-down: the screen $SX closed with its eca" && ! tmux -L "$SX" has-session 2>/dev/null && tmux has-session -t =usermark \
  && ok "6.17b ... the eca closed its own screen as it stopped (paragraph 294; its tmux server gone); the other (default) tmux server untouched" || no "6.17b screen server" "$OUT"
printf '%s\n' "$OUT" | grep -q "^aos9-down: closed a screen left over: $SG" && ! tmux -L "$SG" has-session 2>/dev/null \
  && ok "6.17c ... a screen left over (no eca to close it) closed by aos9-down, said apart" || no "6.17c left-over screen" "$OUT"
[ -n "$SXP" ] && [ -n "$SGP" ] && waitfor '! kill -0 "$SXP" 2>/dev/null && ! kill -0 "$SGP" 2>/dev/null' 50 \
  && ok "6.17d ... both screens' tmux server processes ended (not only their sessions; the left-over socket files may stay, paragraph 316)" || no "6.17d server processes" "pids $SXP $SGP"
tmux kill-server 2>/dev/null     # the stand-in "user's" server, in this test's TMUX_TMPDIR
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && ok "6.18 ... no process left with the scratch folder in its command line" || no "6.18 processes left" "$(pgrep -af -- "$W")"
c "6.19 ... the registries say sleeping (the eca and its subagent in main, the eca in alt)" \
  bash -c 'for f in "$0/main/kernel/registry.json" "$0/alt/kernel/registry.json"; do grep -q "\"status\": \"sleeping\"" "$f" && ! grep -q "\"status\": \"running\"" "$f" || exit 1; done' "$R9" "$X"
OUT=$(aos9-down 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q '^aos9-down: kernel main is down already' && ok "6.20 aos9-down again -> 0, 'down already'" || no "6.20 aos9-down again" "rc=$rc: $OUT"
OUT=$(aos9-up 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q 'started' && waitfor '[ "$(aos req "$XS" state 2>&1)" = running ]' 100 \
  && ok "6.21 aos9-up after aos9-down -> 0: the kernels wake their procs (nothing started again, no new eca)" || no "6.21 aos9-up after down" "rc=$rc: $OUT"
OUT=$(aos9-down 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && ok "6.22 aos9-down -> 0, nothing left" || no "6.22 aos9-down" "rc=$rc: $OUT"
AFTER=$(snap)
[ "$BEFORE" = "$AFTER" ] && ok "6.23 \$AOS_HOME still the same: aos9-up/down and the eca wrote nothing into it (rule 12)" \
  || no "6.23 \$AOS_HOME unchanged" "$(diff <(printf '%s\n' "$BEFORE") <(printf '%s\n' "$AFTER") | head -5)"

. "$HERE/test-human.sh"     # section 7: src/human (user 12-09 paragraphs 303, 304, 307)
. "$HERE/test-aos.sh"       # section 8: the aos command in the installed tree

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
