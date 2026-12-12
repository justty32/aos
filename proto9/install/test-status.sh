#!/bin/bash
# test-status.sh: checks aos9-status on a scratch aos9 root (never ~/aos9) -- an empty root, then one installed and running (version, the tree and its states, unread mail, employees, slots, cost, --json, the 60-line page and --long), read only (and --mark writing persist/status-seen only), since last look, broken files, all without a model CLI.
# usage: proto9/install/test-status.sh > out.txt 2>&1     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/s-<time>-XXXX/ (left in place)
# It installs a home from the proto9 it is in (run it from a git archive copy). The repo section is checked against
# STATUS_TEST_REPO (default ~/repo/aos when it is a git work tree; only read-only git is run there). Prints PASS/FAIL
# per item and "TOTAL: N PASS, M FAIL"; exit 0 when nothing failed.
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test-status.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }     # called through a link: the file it leads to (the only outside command before the guard)
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test-status.sh || exit 2   # no real claude, codex or pi on PATH; first, before any outside command
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 400 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
for v in $(env | grep -o '^AOS9_[A-Za-z0-9_]*'); do unset "$v"; done
unset TMUX
export LC_ALL=C
umask 022
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/s-$(date +%H%M%S)-XXXX") || exit 2
A=$W/a; RUN=$A/run       # the scratch aos9 root and its run folder
nocli_scratch install/test-status.sh "$RUN" || exit 2
case "$(realpath -m "$A")" in "$(realpath -m "$HOME/aos9")"|"$(realpath -m "$HOME/aos9")"/*) echo "refused: the scratch root is ~/aos9"; exit 2;; esac
echo "scratch: $W"
mkdir -p "$RUN" "$W/tmux" "$W/e" || exit 2
export TMUX_TMPDIR=$W/tmux
ST=$HERE/aos9-status; HI=$HERE/aos9-hire
GR=${STATUS_TEST_REPO:-$HOME/repo/aos}
[ "$(git -C "$GR" rev-parse --show-toplevel 2>/dev/null)" = "$GR" ] || GR=
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
up() { AOS_HOME=$A/home AOS9_RUN=$RUN AOS9_CWD=$W "$A/home/bin/aos9-up"; }
down() { AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-down"; }
cleanup() {
  [ -n "$(pgrep -f -- "$W")" ] && down >/dev/null 2>&1
  for s in "$W"/tmux/tmux-*/*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done; wait 2>/dev/null
}
trap cleanup EXIT
snap() { find "$A" -printf '%P %y %m %s %T@ %l\n' | sort; }
hire() { "$HI" --root "$A" "$@"; }
st() { "$ST" --root "$A" "$@"; }
# sect TITLE: the lines of one section of the page on stdin (its title line not included)
sect() { awk -v t="$1" 'index($0, "== " t) == 1 { on = 1; next } /^== / { on = 0 } on'; }
TITLES='version|tree (id, kind, state, model, unread mail, screen)|employees (kernel, dept/name, notes.md, cabinet files, status age, status)|slots (kind, dept/name, model, state, open for)|mail to the person (no., from, status, title, time)|cost (task, start_pct, end_pct, asks)|since last look|'

echo "# 0. the parts"
OUT=$("$ST" -h); [ $? = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -1 | cut -c1-5)" = "exit:" ] && ! printf '%s\n' "$OUT" | grep -q '^import ' \
  && ok "0.1 -h -> 0, the header only (ends with the exit line)" || no "0.1 -h" "$OUT"
r=; for args in "--bogus" "--root" "--root rel/x" "--root $W/nope" "-x"; do OUT=$("$ST" $args 2>&1); r="$r $?"; printf '%s\n' "$OUT" | grep -q '^error: aos9-status: ' || r="$r(no error line)"; done
[ "$r" = " 2 2 2 2 2" ] && ok "0.2 bad use -> 2 with one error line: unknown flag, --root with no folder, relative, missing, -x" || no "0.2 bad use" "$r"

echo; echo "# 1. an empty root: every section there, (none)-like, exit 0"
B0=$(find "$W/e" -printf '%P %s %T@\n' | sort)
OUT=$("$ST" --root "$W/e" 2>&1); rc=$?
printf '%s\n' "$OUT" > "$W/empty.txt"
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | grep '^== ' | cut -c4- | tr '\n' '|')" = "$TITLES" ] \
  && ok "1.1 exit 0; the seven sections in order, each with its title (no repo section: none found)" || no "1.1 sections" "rc=$rc: $OUT"
v=$(printf '%s\n' "$OUT" | sect version)
printf '%s\n' "$v" | grep -qx '  home: (none)' && printf '%s\n' "$v" | grep -qx '  installed-from: (not recorded)' && printf '%s\n' "$v" | grep -qx '  (no other home to go back to)' \
  && [ "$(printf '%s\n' "$OUT" | sect 'tree')" = "  (none)" ] && [ "$(printf '%s\n' "$OUT" | sect employees)" = "  (none)" ] \
  && [ "$(printf '%s\n' "$OUT" | sect slots)" = "  (none)" ] && [ "$(printf '%s\n' "$OUT" | sect 'mail to')" = "  (none)" ] \
  && [ "$(printf '%s\n' "$OUT" | sect cost)" = "  (none)" ] && [ "$(printf '%s\n' "$OUT" | sect since)" = "  (never marked: run with --mark)" ] \
  && ok "1.2 each section says (none), (not recorded), (no other home to go back to), (never marked: run with --mark)" || no "1.2 none" "$OUT"
OUT=$("$ST" --root "$W/e" -j 2>&1); printf '%s\n' "$OUT" | python3 -c 'import json, sys; d = json.load(sys.stdin); sys.exit(0 if d["tree"]["procs"] == [] and d["employees"] == [] and d["repo"] is None else 1)' \
  && [ "$(find "$W/e" -printf '%P %s %T@\n' | sort)" = "$B0" ] && ok "1.3 -j on it: JSON, empty tree and employees, repo null; the root still empty" || no "1.3 json empty" "$OUT"

echo; echo "# 2. installed and running: version, tree, mail, employees, slots, cost, --json"
"$HERE/install" --commit 1234567abc "$A/home-t" > "$W/install.out" 2>&1 && ln -s home-t "$A/home" || { echo "install failed: $(tail -3 "$W/install.out")"; exit 2; }
mkdir -p "$A/home-old" || exit 2
OUT=$(up 2>&1) || { echo "aos9-up failed: $OUT"; exit 2; }
AOS=$A/home/bin/aos; K=$RUN/main; X=$K/kernel/procs/eca-claude
printf 'JOBMARK\n' > "$W/job.txt"
OUT=$(hire new --kernel main --under "$K" --dept think --name rec --model haiku --job "$W/job.txt" --boss "$X" --go 2>&1) || { echo "hire rec failed: $OUT"; exit 2; }
OUT=$(hire new --kind fsm --kernel main --under "$K" --dept ops --name help --job "$W/job.txt" --boss "$X" --go 2>&1) || { echo "hire help failed: $OUT"; exit 2; }
OUT=$("$AOS" req "$X" ext add kernel 2>&1) || { echo "ext add kernel failed: $OUT"; exit 2; }
OUT=$(hire new --kind fsm --kernel main --under "$X" --dept sub --name one --job "$W/job.txt" --boss "$X" --go 2>&1) || { echo "hire sub-one failed: $OUT"; exit 2; }
# the person's mailbox: a kernel "user" with a human agent "main" (src/human, by a link named main)
mkdir -p "$RUN/user" "$RUN/src-user" && ln -s "$A/home/src/human" "$RUN/src-user/main" || exit 2
( cd / && exec setsid env PATH="$A/home/bin:$PATH" "$A/home/bin/kernel" "$RUN/user" </dev/null >/dev/null 2>&1 ) &
echo $! > "$RUN/user.pid"
waitfor '[ -S "$RUN/user/.sock" ]' 100 && OUT=$("$AOS" req "$RUN/user" kernel exec "$RUN/src-user/main" 2>&1) || { echo "the user kernel did not come up: $OUT"; exit 2; }
U=$RUN/user/kernel/procs/main
waitfor '[ -S "$U/agent/.sock" ]' 100
echo "SECRET-BODY-ONE" | "$AOS" req "$X" agent mail send --to "$U" --status REQUEST "first question" >/dev/null 2>&1
echo "SECRET-BODY-TWO" | "$AOS" req "$X" agent mail send --to "$U" --status DONE "second note" >/dev/null 2>&1
printf '{"contract": "wf-table/1", "columns": ["task", "start_pct", "end_pct", "asks", "note"], "rows": [%s]}\n' \
  "$(for i in 1 2 3 4 5; do printf '{"task": "task-%s %s", "start_pct": "%s0", "end_pct": "%s5", "asks": "%s", "note": "n"}' "$i" "$(printf 'x%.0s' $(seq 60))" "$i" "$i" "$i"; [ $i -lt 5 ] && printf ', '; done)" \
  > "$W/ledger.json" && mkdir -p "$A/persist/main/repo-aos" && cp "$W/ledger.json" "$A/persist/main/repo-aos/ledger.json"
waitfor '[ "$("$AOS" req "$K/kernel/procs/think-rec" state 2>/dev/null)" = running ] && [ "$("$AOS" req "$X/kernel/procs/sub-one" state 2>/dev/null)" = running ]' 100
OUT=$(st 2>&1); rc=$?; printf '%s\n' "$OUT" > "$W/p1.txt"
v=$(printf '%s\n' "$OUT" | sect version)
[ $rc = 0 ] && printf '%s\n' "$v" | grep -qx '  home -> home-t' && printf '%s\n' "$v" | grep -qx '  commit 1234567abc' && printf '%s\n' "$v" | grep -qx '  dirty no' \
  && printf '%s\n' "$v" | grep -q '^  installed 20' && printf '%s\n' "$v" | grep -qx '  can go back to: home-old' \
  && ok "2.1 version: home -> home-t, the three lines of installed-from, can go back to home-old" || no "2.1 version" "rc=$rc: $v"
T=$(printf '%s\n' "$OUT" | sect tree)
printf '%s\n' "$T" > "$W/tree1.txt"
re() { printf '%s\n' "$T" | grep -qE "$1"; }
re '^  main +kernel +running +-$' && re '^    eca-claude +eca\+kernel +running +- +mail 0 +screen closed$' && re '^      sub-one +agent +running +alice-1 +mail 0$' \
  && re '^    think-rec +eca +running +haiku +mail 0 +screen closed$' && re '^    ops-help +agent +running +alice-1 +mail 0$' \
  && re '^  user +kernel +running +-$' && re '^    main +human +running +- +mail 2$' && [ "$(printf '%s\n' "$T" | wc -l)" = 7 ] \
  && ok "2.2 tree: the two kernels, their procs one level in, sub-one two levels in (under the eca that is a kernel); kinds, states, model haiku, mail 2 for the person" || no "2.2 tree" "$T"
M=$(printf '%s\n' "$OUT" | sect 'mail to')
printf '%s\n' "$M" | grep -qE '^  user/kernel/procs/main: 2 unread, the oldest waits [0-9]+[smh]$' && printf '%s\n' "$M" | grep -qE '^    #1 +kernel/procs/eca-claude +REQUEST +first question +[0-9]{2}-[0-9]{2} ' \
  && printf '%s\n' "$M" | grep -qE '^    #2 +kernel/procs/eca-claude +DONE +second note ' && ! grep -q SECRET-BODY "$W/p1.txt" \
  && ok "2.3 mail to the person: 2 unread, the oldest's wait, one line each (no., from cut to three parts, status, title, time); no letter text" || no "2.3 mail" "$M"
"$AOS" req "$U" agent mail show 1 >/dev/null 2>&1
OUT=$(st 2>&1); printf '%s\n' "$OUT" | sect tree | grep -qE '^    main +human +running +- +mail 1$' && printf '%s\n' "$OUT" | sect 'mail to' | grep -q '^  user/kernel/procs/main: 1 unread' \
  && ok "2.4 after the person reads one (mail show 1): mail 1 in the tree and 1 unread" || no "2.4 read one" "$OUT"
head -c 3000 /dev/zero | tr '\0' 'n' >> "$A/persist/main/think/rec/notes.md"; echo "a matter" > "$A/persist/main/think/rec/cabinet/m.md"
echo "think/rec: reading the quotes, then idle" > "$A/persist/main/think/rec/status"
E=$(st | sect employees)
printf '%s\n' "$E" | grep -qE '^  main +think/rec +notes [0-9]+B over 2KB +cabinet 1 +[0-9]+s +think/rec: reading the quotes, then idle$' \
  && printf '%s\n' "$E" | grep -qE '^  main +ops/help +notes [0-9]+B +cabinet 0 +[0-9]+[sm] +ops/help \(fsm, kernel main\), reports to ' \
  && ! printf '%s\n' "$E" | grep 'ops/help' | grep -q 'over 2KB' && [ "$(printf '%s\n' "$E" | wc -l)" = 3 ] \
  && ok "2.5 employees: one line each (3), its status line, notes over 2 KB marked (only that one), cabinet files, status age" || no "2.5 employees" "$E"
S=$(st | sect slots); H=$(hire slots | head -1)
n=$(printf '%s\n' "$S" | sed -n 's/^  [a-z0-9_-]*: \([0-9]*\) open.*/\1/p' | awk '{ s += $1 } END { print s + 0 }')
[ "$H" = "$n open" ] && [ "$n" = 3 ] && printf '%s\n' "$S" | grep -qx '  main: 3 open (0 parked)' && printf '%s\n' "$S" | grep -qE '^    eca +think/rec +haiku +hired +[0-9]+[sm]$' \
  && ok "2.6 slots: 3 open, the same as aos9-hire slots ($H); one line each (kind, dept/name, model, state, age)" || no "2.6 slots" "$H | $S"
C=$(st | sect cost)
printf '%s\n' "$C" | grep -qx '  main: 5 row(s); the last 3:' && printf '%s\n' "$C" | grep -qE '^    task-3 x+\.\.\. +start 30 +end 35 +asks 3$' \
  && printf '%s\n' "$C" | grep -q '^    task-5 ' && ! printf '%s\n' "$C" | grep -q 'task-2' && [ "$(printf '%s\n' "$C" | grep '^    task-' | head -1 | awk '{print length($1) + length($2) + 1}')" = 50 ] \
  && ok "2.7 cost: the last 3 rows of the ledger (task cut to 50, start_pct, end_pct, asks)" || no "2.7 cost" "$C"
OUT=$(st -j 2>&1)
printf '%s\n' "$OUT" | python3 -c '
import json, sys
d = json.load(sys.stdin)
ids = {(p["depth"], p.get("id")) for p in d["tree"]["procs"]}
em = {(e["dept"], e["name"]) for e in d["employees"]}
ok = {(0, "main"), (0, "user"), (1, "eca-claude"), (2, "sub-one"), (1, "think-rec"), (1, "ops-help")} <= ids and \
     em == {("think", "rec"), ("ops", "help"), ("sub", "one")} and d["slots"]["main"]["open"] == 3 and \
     d["mail_to_the_person"][0]["unread"] == 1 and d["version"]["link"] == "home-t" and len(d["cost"]["main"]["last"]) == 3
sys.exit(0 if ok else 1)' && ! printf '%s\n' "$OUT" | grep -q SECRET-BODY && ok "2.8 --json: one JSON object with the same kernels, procs, employees, slots, mail, version, cost; no letter text" || no "2.8 json" "$(printf '%s\n' "$OUT" | head -20)"
if [ -n "$GR" ]; then
  OUT=$(st --repo "$GR" 2>&1); R=$(printf '%s\n' "$OUT" | sect repo)
  printf '%s\n' "$R" | grep -q "^  HEAD $(git -C "$GR" rev-parse --short HEAD) " && [ "$(printf '%s\n' "$R" | grep -c '^    [0-9][0-9]-[0-9][0-9] ')" = 2 ] \
    && printf '%s\n' "$R" | grep -qE '^  (not committed: [0-9]+ file\(s\)|nothing uncommitted)' \
    && [ "$(st --repo "$GR" -l | sect repo | grep -c '^    [0-9][0-9]-[0-9][0-9] ')" = 5 ] \
    && ok "2.9 --repo $GR: HEAD, the 2 commits before it (5 with --long), uncommitted count" || no "2.9 repo" "$R"
else ok "2.9 skipped: no git work tree at STATUS_TEST_REPO"; fi

echo; echo "# 3. states: kernel kill, a dead pid, the 60-line page"
"$AOS" req "$K" kernel kill ops-help >/dev/null 2>&1
st | sect tree | grep -qE '^    ops-help +agent +stopped +alice-1 ' && ok "3.1 kernel kill ops-help -> stopped in the tree" || no "3.1 stopped" "$(st | sect tree)"
mkdir -p "$RUN/ghost/kernel/procs/p1" && echo running > "$RUN/ghost/state" && echo 999999999 > "$RUN/ghost.pid" \
  && printf '{"p1": {"kind": "exec", "target": "/nowhere", "cwd": null, "status": "running", "pid": 999999999}}\n' > "$RUN/ghost/kernel/registry.json"
T=$(st | sect tree)
printf '%s\n' "$T" | grep -qE '^  ghost +kernel +running\? ' && printf '%s\n' "$T" | grep -qE '^    p1 +\? +running\? ' \
  && ok "3.2 a kernel and a proc said running whose pids are gone: running? (kind ? when it cannot tell)" || no "3.2 running?" "$T"
rm -rf "$RUN/ghost" "$RUN/ghost.pid"
for i in $(seq -w 1 30); do mkdir -p "$A/persist/k9/bulk/e$i/cabinet" && echo "bulk/e$i: idle" > "$A/persist/k9/bulk/e$i/status"; done
OUT=$(st --repo "${GR:-$W}" 2>/dev/null); [ -n "$GR" ] || OUT=$(st)
L=$(st -l | sect employees | grep -c 'bulk/e')
[ "$(printf '%s\n' "$OUT" | wc -l)" -le 60 ] && printf '%s\n' "$OUT" | sect employees | grep -qE '^  \.\.\. [0-9]+ more line\(s\): aos9-status --long$' && [ "$L" = 30 ] \
  && ok "3.3 33 employees: the page is $(printf '%s\n' "$OUT" | wc -l) lines (<= 60), employees cut with '... N more line(s)'; --long lists all 30" || no "3.3 60 lines" "$(printf '%s\n' "$OUT" | wc -l) lines, long $L"
rm -rf "$A/persist/k9"

echo; echo "# 4. since last look"
OUT=$(st --mark 2>&1); rc=$?
[ $rc = 0 ] && [ -f "$A/persist/status-seen" ] && python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(0 if d["at"] > 0 and d["procs"] else 1)' "$A/persist/status-seen" \
  && ok "4.1 --mark -> 0; persist/status-seen written (the time and what it saw)" || no "4.1 mark" "rc=$rc: $OUT"
OUT=$(hire new --kernel main --under "$K" --dept ops --name two --job "$W/job.txt" 2>&1) || no "4.2 hire two" "$OUT"
echo "SECRET-BODY-THREE" | "$AOS" req "$X" agent mail send --to "$U" --status REQUEST "third one" >/dev/null 2>&1
"$AOS" req "$K" kernel start ops-help >/dev/null 2>&1
S=$(st | sect since)
printf '%s\n' "$S" | grep -qE '^  last marked [0-9-]+ [0-9:]+ \([0-9]+[sm] ago\)$' && printf '%s\n' "$S" | grep -qx '  new employees: ops/two' \
  && printf '%s\n' "$S" | grep -qx '  new homes: (none); new letters to the person: 1' && printf '%s\n' "$S" | grep -qx '  procs changed: procs/ops-help: stopped -> running' \
  && ok "4.2 after a new employee, a letter to the person, ops-help started again: the section lists the three" || no "4.2 since" "$S"

echo; echo "# 5. aos9-down: sleeping; printed with nothing running; read only"
OUT=$(down 2>&1); rc=$?
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50
T=$(st | sect tree)
[ $rc = 0 ] && [ -z "$(pgrep -f -- "$W")" ] && printf '%s\n' "$T" | grep -qE '^  main +kernel +stopped ' && printf '%s\n' "$T" | grep -qE '^    eca-claude +eca\+kernel +sleeping ' \
  && printf '%s\n' "$T" | grep -qE '^      sub-one +agent +sleeping ' && printf '%s\n' "$T" | grep -qE '^    think-rec +eca +sleeping +haiku ' \
  && printf '%s\n' "$T" | grep -qE '^    main +human +sleeping +- +mail 2$' \
  && ok "5.1 after aos9-down (nothing of the scratch running): kernels stopped, their procs sleeping, the person's mail 2" || no "5.1 down" "rc=$rc: $T"
B1=$(snap)
for args in "" "-l" "-j" "--repo ${GR:-$W/e}"; do st $args > /dev/null 2>&1; done
"$ST" --root "$W/e" > /dev/null 2>&1
B2=$(snap)
[ "$B1" = "$B2" ] && [ -z "$(find "$HERE" "$A" -name __pycache__ -newer "$W/p1.txt" 2>/dev/null)" ] \
  && ok "5.2 read only: plain, -l, -j, --repo: the root's files, sizes and times the same; no __pycache__ made" || no "5.2 read only" "$(diff <(echo "$B1") <(echo "$B2") | head -5)"
st --mark > /dev/null 2>&1; B3=$(snap)
D=$(diff <(echo "$B2") <(echo "$B3") | grep '^[<>]' | awk '{print $2}' | sort -u | tr '\n' ' ')
[ "$D" = "persist/status-seen " ] && ok "5.3 --mark: only persist/status-seen changed" || no "5.3 mark writes" "$D"

echo; echo "# 6. broken files: that part unreadable or skipped, the rest printed, exit 0"
echo "this is not json" >> "$A/persist/main/slots.jsonl"
echo "{broken" > "$X/kernel/registry.json"
echo "[1, 2" > "$A/persist/main/repo-aos/ledger.json"
OUT=$(st 2>&1); rc=$?; printf '%s\n' "$OUT" > "$W/broken.txt"
S=$(printf '%s\n' "$OUT" | sect slots); T=$(printf '%s\n' "$OUT" | sect tree); C=$(printf '%s\n' "$OUT" | sect cost)
[ $rc = 0 ] && printf '%s\n' "$S" | grep -qx '  main: 4 open (0 parked); 1 unreadable line(s) skipped' \
  && printf '%s\n' "$T" | grep -qE "^      \(unreadable: .*registry.json: " && printf '%s\n' "$T" | grep -qE '^    think-rec +eca ' && ! printf '%s\n' "$T" | grep -q sub-one \
  && printf '%s\n' "$C" | grep -q '^  main: (unreadable: ' && [ "$(printf '%s\n' "$OUT" | grep '^== ' | cut -c4- | tr '\n' '|')" = "$TITLES" ] \
  && printf '%s\n' "$OUT" | sect employees | grep -q 'think/rec' && ! grep -q Traceback "$W/broken.txt" \
  && ok "6.1 a slots line not JSON (skipped, counted), a broken registry (one unreadable line where its procs were), a broken ledger: exit 0, every section printed" || no "6.1 broken" "rc=$rc: $OUT"
OUT=$(st -j 2>&1); printf '%s\n' "$OUT" | python3 -c 'import json, sys; json.load(sys.stdin)' && ok "6.2 --json on the broken root: still one JSON object" || no "6.2 json broken" "$(printf '%s\n' "$OUT" | tail -3)"
chmod 000 "$A/persist/main/slots.jsonl"; OUT=$(st 2>&1); rc=$?; chmod 644 "$A/persist/main/slots.jsonl"
[ $rc = 0 ] && printf '%s\n' "$OUT" | sect slots | grep -q '^  main: (unreadable: ' && printf '%s\n' "$OUT" | sect employees | grep -q 'think/rec' \
  && ok "6.3 a slots file it may not read: that line unreadable, the rest printed, exit 0" || no "6.3 permission" "rc=$rc: $(printf '%s\n' "$OUT" | sect slots)"
echo "garbage" > "$A/persist/status-seen"; OUT=$(st 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | sect since | grep -q '^  (unreadable: ' && ok "6.4 a status-seen it cannot read: (unreadable: ...), exit 0" || no "6.4 seen broken" "rc=$rc: $(printf '%s\n' "$OUT" | sect since)"

echo; echo "# 7. the end"
! grep -q Traceback "$K/log" "$RUN/user/log" && ok "7.1 no Traceback in the kernels' logs" || no "7.1 Traceback"
[ -z "$(pgrep -f -- "$W")" ] && ok "7.2 nothing left with the scratch folder in its command line" || no "7.2 left" "$(pgrep -af -- "$W")"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
