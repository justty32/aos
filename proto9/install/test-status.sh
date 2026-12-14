#!/bin/bash
# test-status.sh: checks aos9-status on a scratch aos9 root (never ~/aos9) -- an empty root, then one installed and running (version, the tree and its states, unread mail, desks (RUN/<kernel>/desks: occupant from occupant.json, shared/, desks left at the old place (a kernel RUN has, not archive/, occupant.json or a ledger line); an eca's prompt cache warm or cold from its eca/usage.jsonl), slots, cost, --json, the 60-line page and --long), read only (and --mark writing persist/status-seen only), since last look, broken files, all without a model CLI.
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
# scratch_ok DIR: the scratch folder may be anywhere but in the live aos9 (~/aos9 itself, its run, home, home-*, persist,
# mnt or any other part of it), except inside ~/aos9/scratch/ -- checked on DIR as given and with its links resolved
scratch_ok() {
  local l9 r p
  [ -n "$1" ] && l9=$(realpath -m "$HOME/aos9") && r=$(realpath -m -- "$1") || return 1
  for p in "$1" "$r"; do
    case $p in "$HOME"/aos9/scratch/?*|"$l9"/scratch/?*) case /$p/ in */../*|*/./*) ;; *) continue;; esac;; esac
    case $p in "$HOME"/aos9|"$HOME"/aos9/*|"$l9"|"$l9"/*) return 1;; esac
  done
  return 0
}
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}
if [ "${1:-}" = --check-scratch ]; then scratch_ok "${2:-}" && { echo ok; exit 0; }; echo refused; exit 2; fi   # the guard alone (makes nothing)
scratch_ok "$SCR" || { echo "refused: the scratch folder $SCR is in the live ~/aos9 (there only ~/aos9/scratch/<a folder> is fine)"; exit 2; }
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/s-$(date +%H%M%S)-XXXX") || exit 2
A=$W/a; RUN=$A/run       # the scratch aos9 root and its run folder
nocli_scratch install/test-status.sh "$RUN" || exit 2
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
up() { mkdir -p "$A/conf" && { [ -e "$A/conf/main.env" ] || : > "$A/conf/main.env"; } && AOS_HOME=$A/home AOS9_RUN=$RUN AOS9_CWD=$W "$A/home/bin/aos9-up"; }   # main only with its env (12-14)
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
# names: the first word of each section title, in order
names() { grep '^== ' | cut -c4- | awk '{ printf "%s|", $1 }'; }
TITLES='summary|version|tree|desks|connections|mail|cost|since|'
# colstart WORD: the display width (CJK full-width = 2) before WORD on each line of stdin that has it, one a line
colstart() { python3 -c 'import sys, unicodedata
w = lambda s: sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)
for l in sys.stdin.read().splitlines():
    if sys.argv[1] in l:
        print(w(l[:l.index(sys.argv[1])]))' "$1"; }

echo "# 0. the parts"
OUT=$("$ST" -h); [ $? = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -1 | cut -c1-5)" = "exit:" ] && ! printf '%s\n' "$OUT" | grep -q '^import ' \
  && ok "0.1 -h -> 0, the header only (ends with the exit line)" || no "0.1 -h" "$OUT"
r=; for args in "--bogus" "--root" "--root rel/x" "--root $W/nope" "-x"; do OUT=$("$ST" $args 2>&1); r="$r $?"; printf '%s\n' "$OUT" | grep -q '^error: aos9-status: ' || r="$r(no error line)"; done
[ "$r" = " 2 2 2 2 2" ] && ok "0.2 bad use -> 2 with one error line: unknown flag, --root with no folder, relative, missing, -x" || no "0.2 bad use" "$r"

echo; echo "# 0g. the guard of the scratch folder (--check-scratch DIR: the guard alone; on a stand-in home, never ~/aos9)"
FH=$W/fh; mkdir -p "$FH/aos9/home-x" "$FH/aos9/scratch" && ln -s home-x "$FH/aos9/home" && ln -s "$FH/aos9/run" "$W/to-run"
gs() { HOME=$FH "$HERE/test-status.sh" --check-scratch "$1"; }
G0=$(find "$FH" "$W/to-run" | sort)
r=; for p in "$FH/aos9" "$FH/aos9/" "$FH/aos9/home" "$FH/aos9/home/t" "$FH/aos9/home-x/t" "$FH/aos9/run/t" "$FH/aos9/persist/t" "$FH/aos9/mnt" "$FH/aos9/scratch" "$FH/aos9/scratch/../run/t" "$W/to-run/t" ""; do o=$(gs "$p"); r="$r $?$o"; done
[ "$r" = "$(for _ in $(seq 12); do printf ' 2refused'; done)" ] && ok "0g.1 refused (2): ~/aos9 itself (with and without /), home (a link) and in it, home-x, run, persist, mnt, scratch itself, scratch/../run, a link elsewhere into run, empty" || no "0g.1 refused" "$r"
r=; for p in "$FH/aos9/scratch/t" "$W/elsewhere" "$FH/.aos/scratch/install"; do o=$(gs "$p"); r="$r $?$o"; done
[ "$r" = " 0ok 0ok 0ok" ] && ok "0g.2 ok (0): inside ~/aos9/scratch/, elsewhere, the default ~/.aos/scratch/install" || no "0g.2 ok" "$r"
OUT=$(HOME=$FH INSTALL_TEST_SCRATCH=$FH/aos9/run/x "$HERE/test-status.sh" 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q '^refused: the scratch folder ' && ok "0g.3 a whole run with INSTALL_TEST_SCRATCH in run -> 2, refused before anything is made" || no "0g.3 refused run" "rc=$rc: $OUT"
[ "$(find "$FH" "$W/to-run" | sort)" = "$G0" ] && [ ! -e "$W/elsewhere" ] && ok "0g.4 ... nothing made by any of them (no run/, no scratch/t, no elsewhere)" || no "0g.4 made" "$(find "$FH" "$W/elsewhere" 2>&1)"

echo; echo "# 1. an empty root: every section there, (none)-like, exit 0"
B0=$(find "$W/e" -printf '%P %s %T@\n' | sort)
OUT=$("$ST" --root "$W/e" 2>&1); rc=$?
printf '%s\n' "$OUT" > "$W/empty.txt"
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | names)" = "$TITLES" ] \
  && ok "1.1 exit 0; the eight sections in order, summary first (no repo section: none found)" || no "1.1 sections" "rc=$rc: $OUT"
v=$(printf '%s\n' "$OUT" | sect version)
printf '%s\n' "$v" | grep -qx '  home: (none)' && printf '%s\n' "$v" | grep -qx '  source commit: (none: no home installed)' && printf '%s\n' "$v" | grep -qx '  cannot go back: no home installed' \
  && [ "$(printf '%s\n' "$OUT" | sect 'tree')" = "  (none)" ] && [ "$(printf '%s\n' "$OUT" | sect desks)" = "  (none: no $W/e/run/<kernel>/desks yet)" ] \
  && [ "$(printf '%s\n' "$OUT" | sect connections)" = "  (none: no $W/e/persist yet)" ] && [ "$(printf '%s\n' "$OUT" | sect 'mail to')" = "  (none)" ] \
  && [ "$(printf '%s\n' "$OUT" | sect cost)" = "  (none)" ] && [ "$(printf '%s\n' "$OUT" | sect since)" = "  (never marked: run with --mark)" ] \
  && ok "1.2 each section says (none), (none: no <run>/<kernel>/desks yet), (none: no <persist> yet), no home installed, (never marked: run with --mark)" || no "1.2 none" "$OUT"
[ "$(printf '%s\n' "$OUT" | sect summary)" = "  nothing is running
  nothing waits for you
  version: no home installed
  cannot go back: no home installed" ] && ok "1.2b summary of an empty root: nothing is running, nothing waits for you, no home installed (four lines)" || no "1.2b summary empty" "$(printf '%s\n' "$OUT" | sect summary)"
OUT=$("$ST" --root "$W/e" -j 2>&1); printf '%s\n' "$OUT" | python3 -c 'import json, sys; d = json.load(sys.stdin); sys.exit(0 if d["tree"]["procs"] == [] and d["desks"] == {"list": [], "shared": [], "old_place": []} and d["repo"] is None else 1)' \
  && [ "$(find "$W/e" -printf '%P %s %T@\n' | sort)" = "$B0" ] && ok "1.3 -j on it: JSON, empty tree and desks ({list, shared, old_place} all empty), repo null; the root still empty" || no "1.3 json empty" "$OUT"

TT=$(printf '%s\n' "$(cat "$W/empty.txt")" | grep '^== ')
printf '%s\n' "$TT" | grep -qx '== connections (slots: one line per agent or subagent that holds a model connection)' \
  && printf '%s\n' "$TT" | grep -qx '== cost (the last tasks in each ledger: quota % at start and at end, questions asked)' \
  && [ "$(printf '%s\n' "$TT" | grep -c '^== [a-z]* *[a-z ]*(.\+)$')" = 7 ] && ! grep -qE 'slots \(kind|start_pct|ahead of upstream|installed-from' "$W/empty.txt" \
  && ok "1.4 the titles: connections (slots: ...), cost (... quota % ...), every section but summary with a note in brackets; no old terms" || no "1.4 titles" "$TT"

echo; echo "# 1b. version and the three kinds of empty, on a root with homes only (nothing installed for real)"
V=$W/v; mkdir -p "$V/home-a/doc" "$V/home-b/doc" && touch -d "2026-12-01 10:00" "$V/home-b/doc" && ln -s home-a "$V/home" || exit 2
OUT=$("$ST" --root "$V" 2>&1)
[ "$(printf '%s\n' "$OUT" | sect version | sed -n 2p)" = "  source commit: not recorded (this home was installed before installs wrote it down)" ] \
  && printf '%s\n' "$OUT" | sect summary | grep -qx '  version: home-a, commit not recorded (installed before installs wrote it down)' \
  && printf '%s\n' "$OUT" | sect summary | grep -qx '  can go back to: home-b' \
  && ok "1b.1 no doc/installed-from: source commit not recorded (... before installs wrote it down), in version and summary; can go back to home-b" || no "1b.1 not recorded" "$OUT"
printf 'commit abcdef0123456789\ndirty yes\ninstalled 2026-12-12T13:40:00+08:00\n' > "$V/home-a/doc/installed-from"; rm -rf "$V/home-b"
OUT=$("$ST" --root "$V" 2>&1)
printf '%s\n' "$OUT" | sect version | grep -qE '^  source commit: abcdef012 \(dirty\), installed 12-12 [0-9]{2}:40$' \
  && printf '%s\n' "$OUT" | sect version | grep -qx '  cannot go back: this is the only home' \
  && printf '%s\n' "$OUT" | sect summary | grep -qE '^  version: home-a, commit abcdef012 \(installed 12-12 [0-9]{2}:40\)$' \
  && printf '%s\n' "$OUT" | sect summary | grep -qx '  cannot go back: this is the only home' \
  && ok "1b.2 installed-from written (dirty yes) and only one home: abcdef012 (dirty), installed 12-12 ..:40; cannot go back: this is the only home" || no "1b.2 recorded" "$OUT"
mkdir -p "$V/persist"; OUT=$("$ST" --root "$V" 2>&1)
[ "$(printf '%s\n' "$OUT" | sect desks)" = "  (none: no $V/run/<kernel>/desks yet)" ] && [ "$(printf '%s\n' "$OUT" | sect connections)" = "  (none: no $V/persist/<kernel>/slots.jsonl yet)" ] \
  && ok "1b.3 persist there but empty: desks (none: no run/<kernel>/desks yet); connections (none: no .../<kernel>/slots.jsonl yet)" || no "1b.3 empty persist" "$OUT"
mkdir -p "$V/persist/main" && : > "$V/persist/main/slots.jsonl"; OUT=$("$ST" --root "$V" 2>&1)
[ "$(printf '%s\n' "$OUT" | sect connections)" = "  main: (none)" ] && ok "1b.4 an empty slots.jsonl: main: (none)" || no "1b.4 empty slots" "$OUT"
chmod 000 "$V/persist"; OUT=$("$ST" --root "$V" 2>&1); rc=$?; chmod 755 "$V/persist"
[ $rc = 0 ] && printf '%s\n' "$OUT" | sect desks | grep -q '^  note: the old place ROOT/persist could not be read (PermissionError' && printf '%s\n' "$OUT" | sect connections | grep -q '^  (unreadable: PermissionError' \
  && printf '%s\n' "$OUT" | sect summary | grep -q '^  version: home-a' && ok "1b.5 persist it may not read: connections (unreadable: PermissionError ...); desks (in run) a note that the old place could not be read; the rest printed, exit 0" || no "1b.5 unreadable" "rc=$rc: $OUT"

echo; echo "# 1c. other homes: older (a way back), newer (installed, not switched to yet), or other (cannot tell)"
G=$W/g; mkdir -p "$G/home-20261212b/doc" "$G/home-20261212/doc" && touch -d "2026-12-12 09:00" "$G/home-20261212b/doc" && ln -s home-20261212b "$G/home" || exit 2
printf 'commit 59b4442ef0123\ndirty no\ninstalled 2026-12-12T13:50:00+08:00\n' > "$G/home-20261212/doc/installed-from"
gsum() { "$ST" --root "$G" | sect summary | sed -n 4p; }
gver() { "$ST" --root "$G" | sect version | sed -n '3,$p'; }
gj() { "$ST" --root "$G" -j | python3 -c "import json, sys; d = json.load(sys.stdin); print($1)"; }
[ "$(gver)" = "  installed, not switched to yet: home-20261212 (commit 59b4442ef, installed 12-12 13:50)" ] \
  && [ "$(gsum)" = "  cannot go back: no older home; newer one installed, not switched to yet: home-20261212" ] \
  && [ "$(gj 'd["summary"]["can_go_back_to"], d["summary"]["newer_not_switched_to"], d["version"]["other_homes"][0]["by"]')" = "[] ['home-20261212'] folder time" ] \
  && ok "1c.1 only a newer one (the running home has no installed-from: by folder time; the name sorts after it): installed, not switched to yet; summary cannot go back: no older home ..." || no "1c.1 newer" "$(gver) | $(gsum)"
printf 'commit 1111111aaaa\ndirty no\ninstalled 2026-12-12T14:30:00+08:00\n' > "$G/home-20261212b/doc/installed-from"
[ "$(gver)" = "  can go back to: home-20261212 (commit 59b4442ef, installed 12-12 13:50)" ] && [ "$(gsum)" = "  can go back to: home-20261212" ] \
  && [ "$(gj 'd["summary"]["can_go_back_to"], d["version"]["other_homes"][0]["by"]')" = "['home-20261212'] installed-from" ] \
  && ok "1c.2 only an older one (both have installed-from: by those times, not by the folders): can go back to it" || no "1c.2 older" "$(gver) | $(gsum)"
mkdir -p "$G/home-z9/doc" && printf 'commit 2222222bbbb\ndirty yes\ninstalled 2026-12-12T15:00:00+08:00\n' > "$G/home-z9/doc/installed-from"
V2=$(gver)
printf '%s\n' "$V2" | grep -qx '  can go back to: home-20261212 (commit 59b4442ef, installed 12-12 13:50)' \
  && printf '%s\n' "$V2" | grep -qx '  installed, not switched to yet: home-z9 (commit 2222222bb, installed 12-12 15:00)' && [ "$(printf '%s\n' "$V2" | wc -l)" = 2 ] \
  && [ "$(gsum)" = "  can go back to: home-20261212" ] \
  && ok "1c.3 both: one line each in version (name, which kind, commit, installed); the summary says the way back" || no "1c.3 both" "$V2 | $(gsum)"
rm -rf "$G/home-z9" "$G/home-20261212b/doc/installed-from" "$G/home-20261212/doc/installed-from"
touch -d "2026-12-12 09:00" "$G/home-20261212b/doc" "$G/home-20261212/doc"
[ "$(gver)" = "  other home: home-20261212 (commit not recorded, folder time 12-12 09:00; cannot tell whether it is older or newer)" ] \
  && [ "$(gsum)" = "  cannot go back: no home known to be older; other home: home-20261212" ] && [ "$(gj 'd["summary"]["other_homes_unknown"]')" = "['home-20261212']" ] \
  && ok "1c.4 cannot tell (no installed-from, the same folder time): other home, no guess" || no "1c.4 unknown" "$(gver) | $(gsum)"
touch -d "2026-12-12 08:00" "$G/home-20261212/doc"
[ "$(gver)" = "  can go back to: home-20261212 (commit not recorded, folder time 12-12 08:00)" ] \
  && ok "1c.5 neither has installed-from: by the doc/ folder times, the older one is a way back" || no "1c.5 folder time" "$(gver)"

echo; echo "# 2. installed and running: version, tree, mail, desks, slots, cost, --json"
"$HERE/install" --commit 1234567abc "$A/home-t" > "$W/install.out" 2>&1 && ln -s home-t "$A/home" || { echo "install failed: $(tail -3 "$W/install.out")"; exit 2; }
mkdir -p "$A/home-old" && touch -d "2026-12-01 10:00" "$A/home-old" || exit 2
OUT=$(up 2>&1) || { echo "aos9-up failed: $OUT"; exit 2; }
AOS=$A/home/bin/aos; K=$RUN/main; X=$K/kernel/procs/eca-claude
printf 'JOBMARK\n' > "$W/job.txt"
OUT=$(hire new --kernel main --under "$K" --dept think --name rec --model haiku --job "$W/job.txt" --boss "$X" --go 2>&1) || { echo "hire rec failed: $OUT"; exit 2; }
OUT=$(hire new --kind fsm --llm fake --kernel main --under "$K" --dept ops --name help --job "$W/job.txt" --boss "$X" --go 2>&1) || { echo "hire help failed: $OUT"; exit 2; }
OUT=$("$AOS" req "$X" ext add kernel 2>&1) || { echo "ext add kernel failed: $OUT"; exit 2; }
OUT=$(hire new --kind fsm --llm fake --kernel main --under "$X" --dept sub --name one --job "$W/job.txt" --boss "$X" --go 2>&1) || { echo "hire sub-one failed: $OUT"; exit 2; }
# the person's mailbox: a kernel "user" with a human agent "main" (src/human, by a link named main)
mkdir -p "$RUN/user" "$A/conf/user" && ln -s "$A/home/src/human" "$A/conf/user/main" || exit 2
( cd / && exec setsid env PATH="$A/home/bin:$PATH" "$A/home/bin/kernel" "$RUN/user" </dev/null >/dev/null 2>&1 ) &
waitfor '[ -S "$RUN/user/.sock" ]' 100 && OUT=$("$AOS" req "$RUN/user" kernel exec "$A/conf/user/main" 2>&1) || { echo "the user kernel did not come up: $OUT"; exit 2; }
U=$RUN/user/kernel/procs/main
waitfor '[ -S "$U/agent/.sock" ]' 100
echo "SECRET-BODY-ONE" | "$AOS" req "$X" agent mail send --to "$U" --status REQUEST "first question" >/dev/null 2>&1
echo "SECRET-BODY-TWO" | "$AOS" req "$X" agent mail send --to "$U" --status DONE "second note" >/dev/null 2>&1
# the ledger: rows 1-3 plain, row 4 a long task in Chinese and cells as people write them, row 5 no % at the start
python3 -c 'import json, sys
r = [{"task": f"task-{i} " + "x" * 60, "start_pct": f"{i}0", "end_pct": f"{i}5", "asks": str(i), "note": "n"} for i in (1, 2, 3)]
r.append({"task": "調查整個 repo、提公司發展提案（alt/main）並且把十一欄的現況頁做出來", "start_pct": "週 37%", "end_pct": "沒量到：no screen open", "asks": "0", "note": ""})
r.append({"task": "fix the status page", "start_pct": "週(Fable…)", "end_pct": "5h 12% / 週 40%", "asks": "2", "note": ""})
json.dump({"contract": "wf-table/1", "columns": ["task", "start_pct", "end_pct", "asks", "note"], "rows": r}, open(sys.argv[1], "w"), ensure_ascii=False)' "$W/ledger.json" \
  && mkdir -p "$A/persist/main/repo-aos" && cp "$W/ledger.json" "$A/persist/main/repo-aos/ledger.json"
waitfor '[ "$("$AOS" req "$K/kernel/procs/think-rec" state 2>/dev/null)" = running ] && [ "$("$AOS" req "$X/kernel/procs/sub-one" state 2>/dev/null)" = running ]' 100
OUT=$(st 2>&1); rc=$?; printf '%s\n' "$OUT" > "$W/p1.txt"
v=$(printf '%s\n' "$OUT" | sect version)
[ $rc = 0 ] && printf '%s\n' "$v" | grep -qx '  home -> home-t' && printf '%s\n' "$v" | grep -qE '^  source commit: 1234567ab \(clean\), installed [0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}$' \
  && printf '%s\n' "$v" | grep -qx '  can go back to: home-old (commit not recorded, folder time 12-01 10:00)' && [ "$(printf '%s\n' "$v" | wc -l)" = 3 ] \
  && ok "2.1 version: home -> home-t, source commit 1234567ab (clean), installed <time>; can go back to home-old" || no "2.1 version" "rc=$rc: $v"
SM=$(printf '%s\n' "$OUT" | sect summary)
printf '%s\n' "$SM" | sed -n 1p | grep -qx '  running: 2 kernel(s), 5 agent(s) (0 screen(s) open); 0 stopped, 0 sleeping' \
  && printf '%s\n' "$SM" | sed -n 2p | grep -qE '^  waiting for you: 2 letter\(s\), the oldest for [0-9]+[sm]$' \
  && printf '%s\n' "$SM" | sed -n 3p | grep -qE '^  version: home-t, commit 1234567ab \(installed [0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}\)$' \
  && printf '%s\n' "$SM" | sed -n 4p | grep -qx '  can go back to: home-old' && printf '%s\n' "$SM" | sed -n 5p | grep -qx '  desks: 3; connections open: 3 (0 parked)' \
  && [ "$(printf '%s\n' "$SM" | wc -l)" = 5 ] \
  && ok "2.1b summary while running: 2 kernels, 5 agents; 2 letters waiting; version with commit; can go back; desks and connections" || no "2.1b summary" "$SM"
T=$(printf '%s\n' "$OUT" | sect tree)
printf '%s\n' "$T" > "$W/tree1.txt"
re() { printf '%s\n' "$T" | grep -qE "$1"; }
re '^  main +kernel +running$' && re '^    eca-claude +eca\+kernel +running +default +mail 0 +screen closed$' && re '^      sub-one +agent +running +alice-1 +mail 0$' \
  && re '^    think-rec +eca +running +haiku +mail 0 +screen closed$' && re '^    ops-help +agent +running +alice-1 +mail 0$' \
  && re '^  user +kernel +running$' && re '^    main +human +running +mail 2$' && [ "$(printf '%s\n' "$T" | wc -l)" = 7 ] \
  && ok "2.2 tree: the two kernels, their procs one level in, sub-one two levels in (under the eca that is a kernel); kinds, states; model haiku, default (no --model), blank for kernels and the human; mail 2 for the person" || no "2.2 tree" "$T"
M=$(printf '%s\n' "$OUT" | sect 'mail to')
printf '%s\n' "$M" | grep -qE '^  user/kernel/procs/main: 2 unread, the oldest waits [0-9]+[smh]$' && printf '%s\n' "$M" | grep -qE '^    #1 +kernel/procs/eca-claude +REQUEST +first question +[0-9]{2}-[0-9]{2} ' \
  && printf '%s\n' "$M" | grep -qE '^    #2 +kernel/procs/eca-claude +DONE +second note ' && ! grep -q SECRET-BODY "$W/p1.txt" \
  && ok "2.3 mail to the person: 2 unread, the oldest's wait, one line each (no., from cut to three parts, status, title, time); no letter text" || no "2.3 mail" "$M"
"$AOS" req "$U" agent mail show 1 >/dev/null 2>&1
OUT=$(st 2>&1); printf '%s\n' "$OUT" | sect tree | grep -qE '^    main +human +running +mail 1$' && printf '%s\n' "$OUT" | sect 'mail to' | grep -q '^  user/kernel/procs/main: 1 unread' \
  && ok "2.4 after the person reads one (mail show 1): mail 1 in the tree and 1 unread" || no "2.4 read one" "$OUT"
DK=$RUN/main/desks
head -c 3000 /dev/zero | tr '\0' 'n' >> "$DK/think/rec/notes.md"; echo "a matter" > "$DK/think/rec/cabinet/m.md"
echo "think/rec: reading the quotes, then idle" > "$DK/think/rec/status"; printf 'hello' > "$DK/think/shared/a.txt"
E=$(st -l | sect desks)
printf '%s\n' "$E" | grep -qE '^  main +think/rec +occupant haiku seated running +[0-9]+[sm] +notes [0-9]+B over 2KB +cabinet 1 +think/rec: reading the quotes, then idle$' \
  && printf '%s\n' "$E" | grep -qE '^  main +ops/help +occupant - seated running +[0-9]+[sm] +notes [0-9]+B +cabinet 0 +ops/help \(fsm, kernel main' \
  && printf '%s\n' "$E" | grep -qE '^  main +sub/one +occupant - seated running ' && ! printf '%s\n' "$E" | grep 'ops/help' | grep -q 'over 2KB' \
  && printf '%s\n' "$E" | grep -qx '  main  think/shared  files 1  5B' && printf '%s\n' "$E" | grep -qx '  main  ops/shared  files 0  0B' \
  && [ "$(printf '%s\n' "$E" | wc -l)" = 6 ] && ! printf '%s\n' "$E" | grep -q '^  note:' \
  && ok "2.5 desks: one line each (3): occupant (model, seated running), how long seated, notes (over 2 KB marked, only that one), cabinet files, status line; then each shared/ (files, bytes)" || no "2.5 desks" "$E"
# an eca's prompt cache (eca rule 13: X/eca/usage.jsonl, its last line; the proc root from occupant.json)
UF=$K/kernel/procs/think-rec/eca/usage.jsonl
uline() { python3 -c 'import json, sys, time
it = [{"input_tokens": 2, "cache_read_input_tokens": 47326, "cache_creation_input_tokens": 672}]
u = {"input_tokens": 10, "cache_read_input_tokens": 240326, "cache_creation_input_tokens": 2541, "output_tokens": 9, "iterations": it}
if sys.argv[2] == "noit": del u["iterations"]
print(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - int(sys.argv[1]))), "sec": 1.5, "kind": "round", "cli": {"usage": u, "total_cost_usd": 0.1}}))' "$@"; }
mkdir -p "${UF%/*}" && { uline 7200 it; uline 120 it; } > "$UF"
E=$(st -l | sect desks)
printf '%s\n' "$E" | grep -qE '^  main +think/rec +occupant haiku seated running +[0-9]+[sm] +notes [0-9]+B over 2KB +cabinet 1 +last call 2m ago +warm +ctx 48000 +cache 99% +think/rec: reading the quotes, then idle$' \
  && printf '%s\n' "$E" | grep -E '^  main +ops/help ' | grep -qvE 'last call|warm|cold|ctx' && [ "$(printf '%s\n' "$E" | wc -l)" = 6 ] \
  && ok "2.5b desks: an eca occupant with eca/usage.jsonl (its root from occupant.json): its last line -> last call 2m ago, warm (within 3600 s), ctx (the last round trip's prefix), cache read 99%; the others none of these" || no "2.5b usage" "$E"
uline 3700 noit > "$UF"
E=$(st -l | sect desks); J=$(st -j)
printf '%s\n' "$E" | grep -qE '^  main +think/rec .* +last call 1h ago +cold +ctx - +cache 99% +think/rec: ' \
  && printf '%s\n' "$J" | python3 -c 'import json, sys
d = json.load(sys.stdin)["desks"]
e = {(x["dept"], x["name"]): x for x in d["list"]}
u = e[("think", "rec")]["usage"]; o = e[("think", "rec")]["occupant"]
sh = {x["dept"]: (x["files"], x["bytes"]) for x in d["shared"]}
sys.exit(0 if u["cache"] == "cold" and u["ctx"] is None and u["cache_pct"] == 99 and 3650 < u["last_call_age_s"] < 3800 and u["last_call_at"].endswith("Z") and e[("ops", "help")]["usage"] is None
         and o["model"] == "haiku" and o["state"] == "seated" and o["proc_state"] == "running" and o["root"].endswith("/think-rec") and o["seated_s"] >= 0 and o["since"].endswith("Z")
         and sh == {"think": (1, 5), "ops": (0, 0), "sub": (0, 0)} and d["old_place"] == [] and e[("think", "rec")]["desk"].endswith("/desks/think/rec") else 1)' \
  && ok "2.5c over 3600 s since its last call: cold; no iterations: ctx -; -j desks: {list: [{..., occupant {root, model, state, proc_state, since, seated_s}, usage}], shared: [{files, bytes}], old_place}" || no "2.5c cold" "$E"
rm -f "$UF"
E=$(st -l | sect desks)
! printf '%s\n' "$E" | grep -qE 'last call|warm|cold' && ok "2.5d no usage.jsonl anywhere: no such cells at all" || no "2.5d none" "$E"
mkdir -p "$DK/qa/gone/cabinet" && printf '{"root": "%s", "kind": "eca", "model": "sonnet", "since": null, "state": "left", "left": "2026-12-12T01:00:00Z"}\n' "$K/kernel/procs/qa-gone" > "$DK/qa/gone/occupant.json"
mkdir -p "$A/persist/main/old/one" "$A/persist/main/old/moved" && echo "old/one: idle" > "$A/persist/main/old/one/status" && echo '{"state": "seated"}' > "$A/persist/main/old/one/occupant.json" && ln -s "$DK/qa/gone" "$A/persist/main/old/linked"
# not desks: a folder with notes.md only (persist/main/tasks/x), anything under archive/, a "kernel" RUN does not have (company), status only (old/moved)
mkdir -p "$A/persist/main/tasks/x" "$A/persist/main/archive/a" "$A/persist/company/tasks/x" "$A/persist/main/old/two" && echo n > "$A/persist/main/tasks/x/notes.md" \
  && echo n > "$A/persist/company/tasks/x/notes.md" && echo '{}' > "$A/persist/company/tasks/x/occupant.json" && echo '{}' > "$A/persist/main/archive/a/occupant.json" && echo "moved: idle" > "$A/persist/main/old/moved/status"
cp "$A/persist/main/slots.jsonl" "$W/slots.keep" && echo '{"root": "/nowhere/old-two", "dept": "old", "name": "two", "state": "closed"}' >> "$A/persist/main/slots.jsonl"
E=$(st -l | sect desks); J=$(st -j)
printf '%s\n' "$E" | sed -n 1p | grep -qx '  note: 2 desk(s) still at the old place (aos9-hire move-desk <kernel> <dept>/<name>): main/old/one, main/old/two' \
  && printf '%s\n' "$E" | grep -qE '^  main +qa/gone +occupant sonnet left +- +notes - +cabinet 0 +\(no status\)$' \
  && [ "$(printf '%s\n' "$J" | python3 -c 'import json, sys; d = json.load(sys.stdin)["desks"]; print(len(d["old_place"]), d["old_place"][0].endswith("/persist/main/old/one"))')" = "2 True" ] \
  && ok "2.5e a desk whose occupant left: occupant <model> left; desks still at the old place (persist/<a kernel RUN has>/<dept>/<name>, with occupant.json or named in its slots.jsonl): a note line first, -j old_place; not one: a link, status only, notes.md only (tasks/x), archive/, persist/company" || no "2.5e left, old place" "$E"
rm -rf "$DK/qa" "$A/persist/main/old" "$A/persist/main/tasks" "$A/persist/main/archive" "$A/persist/company"; cp "$W/slots.keep" "$A/persist/main/slots.jsonl"
S=$(st | sect connections); H=$(hire slots | head -1)
n=$(printf '%s\n' "$S" | sed -n 's/^  [a-z0-9_-]*: \([0-9]*\) open.*/\1/p' | awk '{ s += $1 } END { print s + 0 }')
[ "$H" = "$n open" ] && [ "$n" = 3 ] && printf '%s\n' "$S" | grep -qx '  main: 3 open (0 parked)' && printf '%s\n' "$S" | grep -qE '^    eca +think/rec +haiku +hired +[0-9]+[sm]$' \
  && ok "2.6 connections (slots): 3 open, the same as aos9-hire slots ($H); one line each (kind, dept/name, model, state, age)" || no "2.6 slots" "$H | $S"
C=$(st | sect cost)
L3=$(printf '%s\n' "$C" | grep 'task-3'); L4=$(printf '%s\n' "$C" | grep '調查'); L5=$(printf '%s\n' "$C" | grep 'fix the status page')
printf '%s\n' "$L3" | grep -qE '^  main +task-3 x+\.\.\. +quota start 30% +quota end 35% +asks 3$' \
  && printf '%s\n' "$L4" | grep -qE '\.\.\. +quota start 37% +quota end not measured +asks 0$' \
  && printf '%s\n' "$L5" | grep -qE '^  main +fix the status page +quota start not measured +quota end 12% +asks 2$' \
  && ! printf '%s\n' "$C" | grep -q 'task-2' && ! printf '%s\n' "$C" | grep -q '沒量到' && [ "$(printf '%s\n' "$C" | wc -l)" = 3 ] \
  && ok "2.7 cost: the last 3 rows, one line each: task, quota start/end as a number with % or 'not measured' (never the sentence), asks" || no "2.7 cost" "$C"
W3=$(printf '%s\n' "$L3" | colstart 'quota start'); W4=$(printf '%s\n' "$L4" | colstart 'quota start'); W5=$(printf '%s\n' "$L5" | colstart 'quota start')
T3=$(printf '%s\n' "$L3" | sed 's/^  main  //; s/ *quota start.*//' | colstart '...'); T4=$(printf '%s\n' "$L4" | sed 's/^  main  //; s/ *quota start.*//' | colstart '...')
[ -n "$W3" ] && [ "$W3" = "$W4" ] && [ "$W3" = "$W5" ] && [ "$T3" = 47 ] && [ "$T4" -le 47 ] && [ "$T4" -ge 45 ] \
  && ok "2.7b display width: the Chinese task is cut to 50 columns (CJK counts 2) and quota start begins at the same column on each row ($W3)" || no "2.7b width" "$W3 $W4 $W5 / $T3 $T4: $C"
OUT=$(st -j 2>&1)
printf '%s\n' "$OUT" | python3 -c '
import json, sys
d = json.load(sys.stdin)
ids = {(p["depth"], p.get("id")) for p in d["tree"]["procs"]}
em = {(e["dept"], e["name"]) for e in d["desks"]["list"]}
ok = {(0, "main"), (0, "user"), (1, "eca-claude"), (2, "sub-one"), (1, "think-rec"), (1, "ops-help")} <= ids and \
     em == {("think", "rec"), ("ops", "help"), ("sub", "one")} and d["slots"]["main"]["open"] == 3 and \
     d["mail_to_the_person"][0]["unread"] == 1 and d["version"]["link"] == "home-t" and len(d["cost"]["main"]["last"]) == 3 and \
     d["summary"]["running"]["kernels"] == 2 and d["summary"]["waiting"]["letters"] == 1 and d["summary"]["desks"] == 3 and \
     d["summary"]["connections_open"] == 3 and d["summary"]["can_go_back_to"] == ["home-old"] and len(d["summary"]["lines"]) == 5 and \
     d["version"]["source"]["commit"] == "1234567abc" and [x["quota_start"] for x in d["cost"]["main"]["last"]] == ["30%", "37%", None]
sys.exit(0 if ok else 1)' && ! printf '%s\n' "$OUT" | grep -q SECRET-BODY && ok "2.8 --json: one JSON object with the same summary, kernels, procs, desks, slots, mail, version (source), cost (quota_start); no letter text" || no "2.8 json" "$(printf '%s\n' "$OUT" | head -20)"
if [ -n "$GR" ]; then
  OUT=$(st --repo "$GR" 2>&1); R=$(printf '%s\n' "$OUT" | sect repo)
  printf '%s\n' "$R" | grep -q "^  HEAD $(git -C "$GR" rev-parse --short HEAD) " && [ "$(printf '%s\n' "$R" | grep -c '^    [0-9][0-9]-[0-9][0-9] ')" = 2 ] \
    && printf '%s\n' "$R" | grep -qE '^  ([0-9]+ file\(s\) changed and not committed|every change committed)(; [0-9]+ commit\(s\) not pushed)?$' \
    && [ "$(st --repo "$GR" -l | sect repo | grep -c '^    [0-9][0-9]-[0-9][0-9] ')" = 5 ] \
    && ok "2.9 --repo $GR: HEAD, the 2 commits before it (5 with --long), uncommitted count" || no "2.9 repo" "$R"
else ok "2.9 skipped: no git work tree at STATUS_TEST_REPO"; fi

echo; echo "# 2c. screens: asking tmux (has-session), a socket left behind, --no-tmux, no tmux on PATH"
TD=$W/tmux/tmux-$(id -u); mkdir -p "$TD" && chmod 700 "$TD"
N1=aos-eca-$(printf '%s' "$X" | sha1sum | cut -c1-10); N2=aos-eca-$(printf '%s' "$K/kernel/procs/think-rec" | sha1sum | cut -c1-10)
python3 -c 'import socket, sys; s = socket.socket(socket.AF_UNIX); s.bind(sys.argv[1]); s.close()' "$TD/$N1"    # a socket with no server behind it
L0=$(command ls -la "$TD"); OUT=$(st 2>&1)
printf '%s\n' "$OUT" | sect tree | grep -qE '^    eca-claude +eca\+kernel +running +default +mail 0 +screen closed$' && printf '%s\n' "$OUT" | sect summary | grep -q '^  running: 2 kernel(s), 5 agent(s) (0 screen(s) open); ' \
  && [ -S "$TD/$N1" ] && [ -z "$(pgrep -f -- "tmux -L $N1")" ] && [ "$(command ls -la "$TD")" = "$L0" ] \
  && ok "2c.1 a socket left with no server behind it: screen closed, 0 open in the summary; asking started no tmux server and made or removed nothing" || no "2c.1 stale socket" "$OUT"
tmux -L "$N2" new-session -d -s "$N2" sleep 600 || no "2c.2 tmux new-session"
OUT=$(st 2>&1)
printf '%s\n' "$OUT" | sect tree | grep -qE '^    think-rec +eca +running +haiku +mail 0 +screen open$' && printf '%s\n' "$OUT" | sect tree | grep -q 'eca-claude .*screen closed$' \
  && printf '%s\n' "$OUT" | sect summary | grep -q '^  running: 2 kernel(s), 5 agent(s) (1 screen(s) open); ' \
  && [ "$(st -j | python3 -c 'import json, sys; d = json.load(sys.stdin); s = {p["id"]: p["screen"] for p in d["tree"]["procs"] if p.get("screen")}; print(s["think-rec"], s["eca-claude"], d["summary"]["running"]["screens_open"], d["summary"]["running"]["screens_unknown"])')" = "open closed 1 0" ] \
  && ok "2c.2 a screen tmux has (session named as eca open names it, on its own server): screen open; summary 1 open; -j open/closed, screens_open 1" || no "2c.2 open" "$OUT"
OUT=$(st --no-tmux 2>&1)
printf '%s\n' "$OUT" | sect tree | grep -qE '^    think-rec +eca .*screen \?$' && printf '%s\n' "$OUT" | sect tree | grep -qE '^    eca-claude +eca\+kernel .*screen \?$' \
  && printf '%s\n' "$OUT" | sect summary | grep -q '^  running: 2 kernel(s), 5 agent(s) (0 screen(s) open, 2 unknown); ' \
  && [ "$(st --no-tmux -j | python3 -c 'import json, sys; d = json.load(sys.stdin); print(sorted(p["screen"] for p in d["tree"]["procs"] if p.get("screen")), d["summary"]["running"]["screens_unknown"])')" = "['unknown', 'unknown'] 2" ] \
  && ok "2c.3 --no-tmux: both screens with a socket file are ? (never open); summary 0 open, 2 unknown; -j unknown" || no "2c.3 no-tmux" "$OUT"
mkdir -p "$W/notmux" && ln -sf "$(command -v python3)" "$W/notmux/python3"
OUT=$(PATH=$W/notmux "$ST" --root "$A" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | sect tree | grep -qE '^    think-rec +eca .*screen \?$' && [ "$(printf '%s\n' "$OUT" | names)" = "$TITLES" ] \
  && printf '%s\n' "$OUT" | sect summary | grep -q '(0 screen(s) open, 2 unknown)' \
  && ok "2c.4 no tmux on PATH: screens with a socket are ?, the whole page printed, exit 0" || no "2c.4 no tmux" "rc=$rc: $OUT"
tmux -L "$N2" kill-server 2>/dev/null; rm -f "$TD/$N1"

echo; echo "# 3. states: kernel kill, a dead pid, the 60-line page"
"$AOS" req "$K" kernel kill ops-help >/dev/null 2>&1
st | sect tree | grep -qE '^    ops-help +agent +stopped +alice-1 ' && st -l | sect desks | grep -qE '^  main +ops/help +occupant - seated stopped ' && ok "3.1 kernel kill ops-help -> stopped in the tree; its desk: occupant - seated stopped" || no "3.1 stopped" "$(st | sect tree; st -l | sect desks)"
mkdir -p "$RUN/ghost/kernel/procs/p1" && echo running > "$RUN/ghost/state" \
  && printf '{"p1": {"kind": "exec", "target": "/nowhere", "cwd": null, "status": "running", "pid": 999999999}}\n' > "$RUN/ghost/kernel/registry.json"
T=$(st | sect tree)
printf '%s\n' "$T" | grep -qE '^  ghost +kernel +running\?$' && printf '%s\n' "$T" | grep -qE '^    p1 +\? +running\?$' \
  && ok "3.2 a kernel and a proc said running whose pids are gone: running? (kind ? when it cannot tell)" || no "3.2 running?" "$T"
rm -rf "$RUN/ghost"
# no pid file (12-13 evening): the kernel is found by its command line, <a home>/bin/kernel and the root exactly; a
# process that only has the root in its command line, or a kernel on a root whose name starts the same, is not it
mkdir -p "$RUN/ghost2/kernel" "$W/fk/bin" && echo running > "$RUN/ghost2/state" && echo '{}' > "$RUN/ghost2/kernel/registry.json" \
  && printf 'import time\ntime.sleep(60)\n' > "$W/fk/bin/kernel"
python3 -c "import time; time.sleep(60)" "$RUN/ghost2" & GP1=$!
python3 "$W/fk/bin/kernel" "$RUN/ghost2x" & GP2=$!
sleep 0.3
st | sect tree | grep -qE '^  ghost2 +kernel +running\?$' && ok "3.2b no pid file: a process with the root only in its command line, and <home>/bin/kernel on $RUN/ghost2x, are not its kernel: running?" || no "3.2b kernel by command line" "$(st | sect tree)"
kill "$GP1" "$GP2" 2>/dev/null; wait "$GP1" "$GP2" 2>/dev/null
python3 "$W/fk/bin/kernel" "$RUN/ghost2" & GP3=$!
sleep 0.3
st | sect tree | grep -qE '^  ghost2 +kernel +running$' && ok "3.2c ... <a home>/bin/kernel $RUN/ghost2 exactly: running" || no "3.2c kernel found" "$(st | sect tree)"
kill "$GP3" 2>/dev/null; wait "$GP3" 2>/dev/null
rm -rf "$RUN/ghost2" "$W/fk"
for i in $(seq -w 1 30); do mkdir -p "$RUN/k9/desks/bulk/e$i/cabinet" && echo "bulk/e$i: idle" > "$RUN/k9/desks/bulk/e$i/status"; done
OUT=$(st --repo "${GR:-$W}" 2>/dev/null); [ -n "$GR" ] || OUT=$(st)
L=$(st -l | sect desks | grep -c 'bulk/e[0-9]')
[ "$(printf '%s\n' "$OUT" | wc -l)" -le 60 ] && printf '%s\n' "$OUT" | sect desks | grep -qE '^  \.\.\. [0-9]+ more line\(s\): aos9-status --long$' && [ "$L" = 30 ] \
  && ok "3.3 33 desks: the page is $(printf '%s\n' "$OUT" | wc -l) lines (<= 60), desks cut with '... N more line(s)'; --long lists all 30" || no "3.3 60 lines" "$(printf '%s\n' "$OUT" | wc -l) lines, long $L"
rm -rf "$RUN/k9"

echo; echo "# 4. since last look"
OUT=$(st --mark 2>&1); rc=$?
[ $rc = 0 ] && [ -f "$A/persist/status-seen" ] && python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(0 if d["at"] > 0 and d["procs"] else 1)' "$A/persist/status-seen" \
  && ok "4.1 --mark -> 0; persist/status-seen written (the time and what it saw)" || no "4.1 mark" "rc=$rc: $OUT"
OUT=$(hire new --kernel main --under "$K" --dept ops --name two --job "$W/job.txt" 2>&1) || no "4.2 hire two" "$OUT"
echo "SECRET-BODY-THREE" | "$AOS" req "$X" agent mail send --to "$U" --status REQUEST "third one" >/dev/null 2>&1
"$AOS" req "$K" kernel start ops-help >/dev/null 2>&1
S=$(st | sect since)
printf '%s\n' "$S" | grep -qE '^  last marked [0-9-]+ [0-9:]+ \([0-9]+[sm] ago\)$' && printf '%s\n' "$S" | grep -qx '  new desks: ops/two' \
  && printf '%s\n' "$S" | grep -qx '  new homes: (none); new letters to the person: 1' && printf '%s\n' "$S" | grep -qx '  procs changed: procs/ops-help: stopped -> running' \
  && st -l | sect desks | grep -qE '^  main +ops/two +occupant - empty +- +notes ' \
  && ok "4.2 after a new employee (its desk: occupant - empty, not started), a letter to the person, ops-help started again: the section lists the three" || no "4.2 since" "$S"

echo; echo "# 5. aos9-down: sleeping; printed with nothing running; read only"
OUT=$(down 2>&1); rc=$?
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50
T=$(st | sect tree)
[ $rc = 0 ] && [ -z "$(pgrep -f -- "$W")" ] && printf '%s\n' "$T" | grep -qE '^  main +kernel +stopped$' && printf '%s\n' "$T" | grep -qE '^    eca-claude +eca\+kernel +sleeping ' \
  && printf '%s\n' "$T" | grep -qE '^      sub-one +agent +sleeping ' && printf '%s\n' "$T" | grep -qE '^    think-rec +eca +sleeping +haiku ' \
  && printf '%s\n' "$T" | grep -qE '^    main +human +sleeping +mail 2$' \
  && ok "5.1 after aos9-down (nothing of the scratch running): kernels stopped, their procs sleeping, the person's mail 2" || no "5.1 down" "rc=$rc: $T"
SM=$(st | sect summary | head -2)
[ "$SM" = "  nothing is running; 2 stopped, 5 sleeping
  waiting for you: 2 letter(s), the oldest for $(st -j | python3 -c 'import json, sys; d = json.load(sys.stdin); s = d["summary"]["waiting"]["oldest_wait_s"]; print(f"{s // 60}m" if s >= 60 else f"{s}s")')" ] \
  && ok "5.1b summary after aos9-down: nothing is running; 2 stopped, 5 sleeping; 2 letters still waiting" || no "5.1b summary down" "$SM"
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
S=$(printf '%s\n' "$OUT" | sect connections); T=$(printf '%s\n' "$OUT" | sect tree); C=$(printf '%s\n' "$OUT" | sect cost)
[ $rc = 0 ] && printf '%s\n' "$S" | grep -qx '  main: 4 open (0 parked); 1 unreadable line(s) skipped' \
  && printf '%s\n' "$T" | grep -qE "^      \(unreadable: .*registry.json: " && printf '%s\n' "$T" | grep -qE '^    think-rec +eca ' && ! printf '%s\n' "$T" | grep -q sub-one \
  && printf '%s\n' "$C" | grep -q '^  main: (unreadable: ' && [ "$(printf '%s\n' "$OUT" | names)" = "$TITLES" ] \
  && printf '%s\n' "$OUT" | sect desks | grep -q 'think/rec' && ! grep -q Traceback "$W/broken.txt" \
  && ok "6.1 a slots line not JSON (skipped, counted), a broken registry (one unreadable line where its procs were), a broken ledger: exit 0, every section printed" || no "6.1 broken" "rc=$rc: $OUT"
OUT=$(st -j 2>&1); printf '%s\n' "$OUT" | python3 -c 'import json, sys; json.load(sys.stdin)' && ok "6.2 --json on the broken root: still one JSON object" || no "6.2 json broken" "$(printf '%s\n' "$OUT" | tail -3)"
chmod 000 "$A/persist/main/slots.jsonl"; OUT=$(st 2>&1); rc=$?; chmod 644 "$A/persist/main/slots.jsonl"
[ $rc = 0 ] && printf '%s\n' "$OUT" | sect connections | grep -q '^  main: (unreadable: ' && printf '%s\n' "$OUT" | sect desks | grep -q 'think/rec' \
  && ok "6.3 a slots file it may not read: that line unreadable, the rest printed, exit 0" || no "6.3 permission" "rc=$rc: $(printf '%s\n' "$OUT" | sect connections)"
echo "garbage" > "$A/persist/status-seen"; OUT=$(st 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | sect since | grep -q '^  (unreadable: ' && ok "6.4 a status-seen it cannot read: (unreadable: ...), exit 0" || no "6.4 seen broken" "rc=$rc: $(printf '%s\n' "$OUT" | sect since)"

echo; echo "# 7. the end"
! grep -q Traceback "$K/log" "$RUN/user/log" && ok "7.1 no Traceback in the kernels' logs" || no "7.1 Traceback"
[ -z "$(pgrep -f -- "$W")" ] && ok "7.2 nothing left with the scratch folder in its command line" || no "7.2 left" "$(pgrep -af -- "$W")"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
