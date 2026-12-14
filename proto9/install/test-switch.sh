#!/bin/bash
# test-switch.sh: checks aos9-switch on a scratch aos9 root (never ~/aos9) -- install into ROOT/home-new from git archive (a second one refused while it is there, a failed one taken away), the commit each home says it came from (doc/installed-from), mark and templates in ROOT/conf/<kernel>/ (the changed places, one old copy <template>.old-last, a copy the same as the one there changes nothing, a template with no .from said, a template aos9-hire made remade from its .hire, its job found in the home it is made from), --dry-run writes nothing, restart without --go stops nothing, --go really switches a kernel of the scratch root to home-new on the same day (the home running becomes home-backup, home-new becomes home-<day>; no pid file, no ROOT/var) and back goes back (the two trade places), the switch script stops without switching when aos9-down does not stop everything, and (stand-in homes, with registers and a save.json) each way between the layouts -- before 12-13 -> conf, 12-13 with the links run/src* -> conf, conf -> 12-13 (back), conf -> conf, before 12-13 -> 12-13, back to before 12-13 refused -- with the paths in the registers and save.json made the new place, a move that fails half way and a check after the moves that fails put back from ROOT/.switch-undo-<pid> (the registers too), other home-* listed and left (the version there was started again), a member not running after the switch (exit 1), the refusals (a link run/src* elsewhere, something no layout has), migrate on its own, the processes listed before --go, which then refuses (no flag to go on all the same), a kernel found by its command line exactly, aos9-up refusing a layout before; (real kernels) a root as ~/aos9 is on 12-13 evening switched to conf and back with a member one level down running each time; the guard of the scratch folder (--check-scratch, never ~/aos9), all without a model CLI.
# usage: proto9/install/test-switch.sh > out.txt 2>&1     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/sw-<time>-XXXX/ (left in place)
# The repo it installs from is a scratch git repo made from this proto9 (git archive HEAD when this is a checkout, else
# a copy), so it runs from a git archive copy too. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL"; exit 0 when
# nothing failed.
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test-switch.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }     # called through a link: the file it leads to (the only outside command before the guard)
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test-switch.sh || exit 2   # no real claude, codex or pi on PATH; first, before any outside command
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 900 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
unset AOS9_ROOT AOS9_RUN AOS9_REPO AOS9_CWD AOS9_TMP TMUX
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
W=$(mktemp -d "$SCR/sw-$(date +%m%d-%H%M%S)-XXXX") || exit 2
A=$W/a; RUN=$A/run       # the scratch aos9 root and its run folder
nocli_scratch install/test-switch.sh "$RUN" || exit 2
echo "scratch: $W"
mkdir -p "$RUN" "$W/tmp" "$W/tmux" "$W/repo" || exit 2
export AOS9_ROOT=$A AOS9_REPO=$W/repo AOS9_CWD=$W AOS9_TMP=$W/t9 TMPDIR=$W/tmp TMUX_TMPDIR=$W/tmux   # AOS9_TMP: never the real /tmp/aos9-switch
SW=$HERE/aos9-switch
D=$(date +%Y%m%d); MD=$(date +%m%d)
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
down() { [ -x "$A/home/bin/aos9-down" ] && AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-down"; }
cleanup() {
  [ -n "$(pgrep -f -- "$W")" ] && down >/dev/null 2>&1
  [ -n "$(pgrep -f -- "$W/c/")" ] && [ -x "$W/c/home/bin/aos9-down" ] && AOS_HOME=$W/c/home AOS9_RUN=$W/c/run "$W/c/home/bin/aos9-down" >/dev/null 2>&1
  for s in "$W"/tmux/tmux-*/*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done; wait 2>/dev/null
}
trap cleanup EXIT
snap() { find "$A" "$W/tmp" -printf '%P %y %m %s %T@ %l\n' | sort; }
G() { git -C "$W/repo" -c user.name=test -c user.email=test@invalid "$@"; }

# the scratch repo: two commits, then a change not committed (git archive must leave it out)
if git -C "$HERE" rev-parse --git-dir >/dev/null 2>&1; then git -C "$(git -C "$HERE" rev-parse --show-toplevel)" archive HEAD proto9 | tar -x -C "$W/repo"
else cp -a "$(cd "$HERE/.." && pwd)" "$W/repo/proto9"; fi
[ -x "$W/repo/proto9/install/install" ] || { echo "no proto9/install/install in the scratch repo"; exit 2; }
G init -q && G add -A && G commit -qm one && echo COMMITTED-MARK >> "$W/repo/proto9/install/README.md" && G commit -qam two \
  && G checkout -q -b broken && sed -i 's/^echo "installed: \$D"$/echo "broken on purpose"; exit 1/' "$W/repo/proto9/install/install" \
  && G commit -qam broken && G checkout -q - \
  && echo UNCOMMITTED-MARK >> "$W/repo/proto9/install/README.md" || { echo "cannot make the scratch repo"; exit 2; }
C1=$(G rev-parse HEAD~1); C2=$(G rev-parse HEAD); CB=$(G rev-parse broken)
G show broken:proto9/install/install | grep -q '^echo "broken on purpose"; exit 1$' || { echo "cannot make the broken commit"; exit 2; }

echo "# 0g. the guard of the scratch folder (--check-scratch DIR: the guard alone; on a stand-in home, never ~/aos9)"
FH=$W/fh; mkdir -p "$FH/aos9/home-x" "$FH/aos9/scratch" && ln -s home-x "$FH/aos9/home" && ln -s "$FH/aos9/run" "$W/to-run"
gs() { HOME=$FH "$HERE/test-switch.sh" --check-scratch "$1"; }
G0=$(find "$FH" "$W/to-run" | sort)
r=; for p in "$FH/aos9" "$FH/aos9/" "$FH/aos9/home" "$FH/aos9/home/t" "$FH/aos9/home-x/t" "$FH/aos9/run/t" "$FH/aos9/persist/t" "$FH/aos9/mnt" "$FH/aos9/scratch" "$FH/aos9/scratch/../run/t" "$W/to-run/t" ""; do o=$(gs "$p"); r="$r $?$o"; done
[ "$r" = "$(for _ in $(seq 12); do printf ' 2refused'; done)" ] && ok "0g.1 refused (2): ~/aos9 itself (with and without /), home (a link) and in it, home-x, run, persist, mnt, scratch itself, scratch/../run, a link elsewhere into run, empty" || no "0g.1 refused" "$r"
r=; for p in "$FH/aos9/scratch/t" "$W/elsewhere" "$FH/.aos/scratch/install"; do o=$(gs "$p"); r="$r $?$o"; done
[ "$r" = " 0ok 0ok 0ok" ] && ok "0g.2 ok (0): inside ~/aos9/scratch/, elsewhere, the default ~/.aos/scratch/install" || no "0g.2 ok" "$r"
OUT=$(HOME=$FH INSTALL_TEST_SCRATCH=$FH/aos9/run/x "$HERE/test-switch.sh" 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q '^refused: the scratch folder ' && ok "0g.3 a whole run with INSTALL_TEST_SCRATCH in run -> 2, refused before anything is made" || no "0g.3 refused run" "rc=$rc: $OUT"
[ "$(find "$FH" "$W/to-run" | sort)" = "$G0" ] && [ ! -e "$W/elsewhere" ] && ok "0g.4 ... nothing made by any of them (no run/, no scratch/t, no elsewhere)" || no "0g.4 made" "$(find "$FH" "$W/elsewhere" 2>&1)"

echo "# 1. install (into ROOT/home-new)"
H1=home-$D; HN=home-new; S0=$A/conf; SWL=$W/t9/aos9-switch
OUT=$("$SW" install 2>&1); rc=$?
[ $rc = 0 ] && [ -x "$A/$HN/bin/aos9-up" ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: installed $A/$HN from commit $C2 (it becomes $H1 when switched to)" \
  && ok "1.1 install -> 0: $HN, from HEAD of the repo, said with the full hash and the name it gets when switched to ($H1)" || no "1.1 install" "rc=$rc: $OUT"
# fromok HOME COMMIT DIRTY: HOME/doc/installed-from is the three lines commit, dirty, installed (an ISO time)
fromok() { [ "$(sed -n '1s/^commit //p;2s/^dirty //p' "$1/doc/installed-from" 2>/dev/null | tr '\n' ' ')" = "$2 $3 " ] \
  && sed -n 3p "$1/doc/installed-from" | grep -qE '^installed [0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}[-+][0-9:]{5}$' && [ "$(wc -l < "$1/doc/installed-from")" = 3 ]; }
fromok "$A/$HN" "$C2" no && ok "1.1b ... $HN/doc/installed-from: commit $C2 (full hash), dirty no, installed <time>" || no "1.1b installed-from" "$(cat "$A/$HN/doc/installed-from" 2>&1)"
grep -q COMMITTED-MARK "$A/$HN/doc/README.md" && ! grep -q UNCOMMITTED-MARK "$A/$HN/doc/README.md" \
  && ok "1.2 ... from git archive: the committed change is in, the one not committed is not" || no "1.2 git archive"
[ -z "$(ls -A "$W/tmp")" ] && ok "1.3 ... the temporary copy is gone" || no "1.3 temporary copy" "$(ls -A "$W/tmp")"
OUT=$("$SW" install --commit HEAD~1 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $A/$HN is there already (commit $C2, " && fromok "$A/$HN" "$C2" no \
  && [ "$(ls -d "$A"/home* | wc -l)" = 1 ] && ok "1.4 install again while $HN is there -> 1, an error line (what it holds, how to go on); $HN untouched, no other home made" || no "1.4 second install" "rc=$rc: $OUT"
# the first install of a root, by hand (README): the new home named by its day, home pointed at it
mv "$A/$HN" "$A/$H1" && ln -s "$H1" "$A/home" || exit 2
OUT=$("$SW" install --commit broken 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -qx 'broken on purpose' && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: install into $A/$HN failed (exit 1); what it made is taken away again" \
  && [ ! -e "$A/$HN" ] && [ -z "$(ls -A "$W/tmp")" ] && ok "1.4b an install that fails (commit broken) -> 1, its output shown; the half-made $HN taken away again" || no "1.4b failed install" "rc=$rc: $OUT"
OUT=$("$SW" --dry-run install --commit HEAD~1 --notes x/n.md 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: would install commit $C1 into $A/$HN .*install --notes x/n.md --commit $C1 $A/$HN)$" && [ ! -e "$A/$HN" ] \
  && ok "1.5 --dry-run install --commit HEAD~1: names $C1 and $HN; nothing made" || no "1.5 dry-run" "rc=$rc: $OUT"
OUT=$("$SW" install --commit HEAD~1 2>&1); rc=$?
[ $rc = 0 ] && fromok "$A/$HN" "$C1" no && ok "1.5b install --commit HEAD~1 -> $HN again; its doc/installed-from says $C1" || no "1.5b install C1" "rc=$rc: $OUT"
OUT=$("$SW" install --commit no-such-commit 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: no commit no-such-commit' && ok "1.6 install --commit <none> -> 2, an error line" || no "1.6 bad commit" "rc=$rc: $OUT"
OUT=$(AOS9_ROOT=$W/none "$SW" install 2>&1); rc=$?
[ $rc = 2 ] && ok "1.7 a root that is not there -> 2" || no "1.7 no root" "rc=$rc: $OUT"
OUT=$("$SW" --root rel/dir install 2>&1); rc=$?
[ $rc = 2 ] && ok "1.8 a relative --root -> 2" || no "1.8 relative root" "rc=$rc: $OUT"
# install run straight from a checkout with a change not committed in proto9, and from a copy that is no git checkout
OUT=$("$W/repo/proto9/install/install" "$W/direct" 2>&1); rc=$?
[ $rc = 0 ] && fromok "$W/direct" "$C2" yes && printf '%s\n' "$OUT" | grep -qx "from: commit $C2, dirty yes (written in doc/installed-from)" \
  && ok "1.9 install from the checkout itself (a change not committed in proto9): commit $C2, dirty yes, said" || no "1.9 direct dirty" "rc=$rc: $OUT | $(cat "$W/direct/doc/installed-from" 2>&1)"
mkdir -p "$W/plain" && G archive HEAD proto9 | tar -x -C "$W/plain" && OUT=$("$W/plain/proto9/install/install" "$W/direct2" 2>&1); rc=$?
[ $rc = 0 ] && fromok "$W/direct2" unknown unknown && ok "1.10 install from a copy that is no git checkout: commit unknown, dirty unknown" || no "1.10 no git" "rc=$rc: $OUT | $(cat "$W/direct2/doc/installed-from" 2>&1)"
OUT=$("$W/plain/proto9/install/install" --commit 'xyz;' "$W/direct3" 2>&1); rc=$?
[ $rc = 2 ] && [ ! -e "$W/direct3" ] && ok "1.11 install --commit <not hex> -> 2, nothing made" || no "1.11 bad --commit" "rc=$rc: $OUT"
grep -q '^# layout: conf' "$A/$H1/bin/aos9-up" && ok "1.12 the installed aos9-up says the layout it knows (# layout: conf)" || no "1.12 layout line"

echo; echo "# 2. mark and templates (ROOT/conf/<kernel>/<name>)"
OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = "aos9-switch: no template is marked ($S0/<kernel>/<name>.from); nothing copied (aos9-switch mark <template> <src> [<notes>])" ] \
  && ok "2.0 templates with nothing marked and no template there -> 0, says nothing is marked" || no "2.0 nothing marked" "rc=$rc: $OUT"
OUT=$("$SW" mark "$S0/main/main" eca-claude wf/ws/main/notes.md 2>&1) && "$SW" mark "$S0/user/main" human >/dev/null 2>&1 \
  && "$SW" mark "$S0/main/repo-aos" kernel >/dev/null 2>&1 && "$SW" mark "$S0/sub/main" eca-claude-sub >/dev/null 2>&1
[ $? = 0 ] && [ "$(cat "$S0/main/main.from")" = "from eca-claude
notes wf/ws/main/notes.md" ] && [ "$(cat "$S0/user/main.from")" = "from human" ] \
  && ok "2.1 mark -> <template>.from beside it: from <src>, notes <path>" || no "2.1 mark" "$OUT"
OUT=$("$SW" mark "$S0/main/x" no-such-src 2>&1); rc=$?; OUT2=$("$SW" mark "$W/elsewhere/x" human 2>&1); rc2=$?
OUT3=$("$SW" mark "$RUN/src/main" human 2>&1); rc3=$?; OUT4=$("$SW" mark "$S0/main.env" human 2>&1); rc4=$?
[ $rc = 2 ] && [ $rc2 = 2 ] && [ $rc3 = 2 ] && [ $rc4 = 2 ] && [ ! -e "$S0/main/x.from" ] && [ ! -e "$RUN/src" ] \
  && ok "2.2 mark: an unknown src, a folder outside ROOT/conf/<kernel>/<name>, RUN/src/<name> (the place before), ROOT/conf/<name> -> 2, nothing written" \
  || no "2.2 mark refusals" "$rc $rc2 $rc3 $rc4: $OUT | $OUT2 | $OUT3 | $OUT4"
OUT=$("$SW" templates 2>&1); rc=$?
T=$S0/main/main; E=$A/$H1/src/eca-claude
[ $rc = 0 ] && [ -d "$T" ] && [ -d "$S0/user/main" ] && [ -d "$S0/main/repo-aos" ] && [ -d "$S0/sub/main" ] \
  && printf '%s\n' "$OUT" | grep -q "^aos9-switch: made $T from $E (there was none)" && ok "2.3 templates -> 0: each marked template made (none was there)" || no "2.3 templates first" "rc=$rc: $OUT"
[ "$(cat "$T/notes_path")" = wf/ws/main/notes.md ] && grep -q '^Your notes: wf/ws/main/notes.md (from the folder you work in' "$T/agent/system.md" \
  && ! grep -q eca-aos "$T/agent/system.md" && ok "2.4 ... main: notes_path and the \"Your notes:\" line name wf/ws/main/notes.md" || no "2.4 notes" "$(cat "$T/notes_path")"
[ "$(cat "$T/agent/llm")" = "$A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions" ] \
  && [ "$(cat "$S0/user/main/agent/llm")" = "$A/home/lib/agent-1207/human-llm --mode ack" ] \
  && ok "2.5 ... agent/llm: the llm path absolute through ROOT/home, its flags kept (eca-claude, human)" || no "2.5 llm" "$(cat "$T/agent/llm")"
c=0; bad=
while IFS= read -r -d '' l; do c=$((c+1)); case "$(readlink "$l")" in "$A/home/"*) [ -e "$l" ] || bad="$bad $l";; *) bad="$bad $l";; esac; done \
  < <(find "$S0" -type l -print0)
[ $c -ge 25 ] && [ -z "$bad" ] && [ "$(readlink "$T/.exec")" = "$A/home/lib/agent-1207/agent-src" ] && [ "$(readlink "$S0/main/repo-aos/.exec")" = "$A/home/lib/agent-1207/kernel" ] \
  && ok "2.6 ... every link ($c) absolute through ROOT/home and resolving (.exec of main: agent-src; of repo-aos: kernel)" || no "2.6 links" "$c:$bad"
FILES=$(diff -rq --no-dereference "$E" "$T" | grep -v '^Symbolic links .* differ$' | sed "s|^Files $E/.* and $T/\(.*\) differ$|\1|" | sort | tr '\n' ' ')
[ "$FILES" = "agent/llm agent/system.md notes_path " ] \
  && ok "2.7 ... main differs from home/src/eca-claude only in its links, agent/llm, agent/system.md, notes_path (what 12-12's copies changed)" || no "2.7 diff" "$FILES"
[ ! -e "$S0/sub/main/notes_path" ] && ok "2.8 ... a template marked with no notes keeps the source's (eca-claude-sub: none)" || no "2.8 no notes"
[ -z "$(ls -A "$RUN" 2>/dev/null)" ] && ok "2.8b ... nothing of it in RUN" || no "2.8b run" "$(ls -A "$RUN")"
# 12-12's hand-made shape: a copy with a file of its own; copied again from the other home, links stay through ROOT/home
echo stale > "$T/STALE"
OUT=$("$SW" templates --from-home "$A/$HN" 2>&1); rc=$?
OLD=$T.old-last
[ $rc = 0 ] && [ -f "$OLD/STALE" ] && [ ! -e "$T/STALE" ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: copied $T again from $A/$HN/src/eca-claude; the copy it replaces is $OLD" \
  && ok "2.9 templates --from-home <other home> -> 0: the copy it replaces kept as <template>.old-last (with its own file), the new one without it" || no "2.9 again" "rc=$rc: $OUT"
printf '%s\n' "$OUT" | grep -q "^    Only in $OLD: STALE" && printf '%s\n' "$OUT" | grep -qx "aos9-switch: $S0/user/main: a new copy from $A/$HN/src/human is the same as the one there: left as it was" \
  && [ ! -e "$S0/user/main.old-last" ] && ok "2.10 ... says how a new copy differs from the old one (main: STALE); one the same as the one there is left as it was, no old copy made" || no "2.10 diff said" "$OUT"
[ "$(readlink "$T/.exec")" = "$A/home/lib/agent-1207/agent-src" ] && [ "$(cat "$T/notes_path")" = wf/ws/main/notes.md ] \
  && [ "$(head -n 1 "$T/agent/llm" | cut -d' ' -f1)" = "$A/home/lib/agent-1207/eca-llm" ] && grep -q '^Your notes: wf/ws/main/notes.md ' "$T/agent/system.md" \
  && ok "2.11 ... copied from $HN but its links and llm still go through ROOT/home (not $HN); the notes kept" || no "2.11 through home" "$(readlink "$T/.exec")"
[ "$(ls -d "$S0"/*/*.from | wc -l)" = 4 ] && [ "$(ls -d "$S0"/*/*.old-* | wc -l)" = 1 ] && [ -z "$(ls -d "$S0"/*/*.old-*.old-* 2>/dev/null)" ] \
  && ok "2.12 ... the four marks untouched; one old copy (main's), not taken for a template" || no "2.12 marks" "$(ls "$S0"/*)"
OUT=$("$SW" templates --from-home "$A/$HN" 2>&1); rc=$?
[ $rc = 0 ] && [ -f "$OLD/STALE" ] && [ "$(printf '%s\n' "$OUT" | grep -c ': left as it was$')" = 4 ] && [ "$(ls -d "$S0"/*/*.old-* | wc -l)" = 1 ] \
  && ok "2.12b the same again: all four the same as the ones there, left as they were; main's old copy (STALE) still the one before" || no "2.12b again" "rc=$rc: $OUT"
printf 'from eca-claude-sub\nnotes some/notes.md\n' > "$S0/sub/bad.from"
OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $S0/sub/bad: .*has no notes_path" && [ ! -e "$S0/sub/bad" ] \
  && [ -z "$(ls -d "$S0"/*/*.new-* 2>/dev/null)" ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: $T: a new copy from .* left as it was" \
  && ok "2.13 notes for a source with no notes_path -> 1, that one not made, the others still copied, no half-made copy left" || no "2.13 bad notes" "rc=$rc: $OUT"
rm "$S0/sub/bad.from"
# a template with no .from beside it (12-12's state: made by hand, never marked): said, not copied, exit 1; all stops
mkdir -p "$S0/alt" && cp -a "$T" "$S0/alt/main" && echo mine > "$S0/alt/main/MINE"
OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -qx "error: aos9-switch: $S0/alt/main has no $S0/alt/main.from: not copied again (it has .exec: a member template?); mark it once: aos9-switch mark $S0/alt/main <src> \\[<notes>\\]" \
  && [ "$(printf '%s\n' "$OUT" | grep -c '^error:')" = 1 ] && [ -f "$S0/alt/main/MINE" ] && [ -z "$(ls -d "$S0"/alt/main.old-* 2>/dev/null)" ] \
  && ! printf '%s\n' "$OUT" | grep -q "main.old-last has no" \
  && ok "2.14 a template with .exec but no .from -> 1, one error line naming it and how to mark it; it is left as it is (old copies not named)" || no "2.14 unmarked" "rc=$rc: $OUT"
mv "$A/$HN" "$W/hn.aside"; BEFORE=$(snap); OUT=$("$SW" --dry-run all 2>&1); rc=$?; AFTER=$(snap); mv "$W/hn.aside" "$A/$HN"
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $S0/alt/main has no " && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: templates failed; nothing restarted' \
  && ! printf '%s\n' "$OUT" | grep -q 'would write .*switch-' && [ "$BEFORE" = "$AFTER" ] \
  && ok "2.15 ... all (dry run) stops before restart: templates failed, nothing restarted" || no "2.15 all with unmarked" "rc=$rc: $OUT"
OUT=$("$SW" mark "$S0/alt/main" eca-claude wf/ws/alt/notes.md 2>&1) && OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q '^error:' && [ ! -e "$S0/alt/main/MINE" ] && [ -f "$S0/alt/main.old-last/MINE" ] \
  && [ "$(cat "$S0/alt/main/notes_path")" = wf/ws/alt/notes.md ] \
  && ok "2.16 ... marked once: templates -> 0, copied again (its own file kept in the old copy), notes wf/ws/alt/notes.md" || no "2.16 marked" "rc=$rc: $OUT"

# 12-12: a template aos9-hire made (thinking-recorder: .from to eca-claude and .hire) was copied again as the generic
# eca-claude (its system.md and llm lost); now templates has aos9-hire remake it from its .hire instead
[ -e "$A/persist" ] && P0=1 || P0=
printf 'JOBMARK: the job.\n' > "$W/job.txt"; mkdir -p "$W/k/kernel" && echo '{}' > "$W/k/kernel/registry.json"
OUT=$("$A/home/bin/aos9-hire" --root "$A" new --kernel main --under "$W/k" --dept thinking --name recorder --model haiku --tools Bash,Read,Write --job "$W/job.txt" 2>&1)
TR=$S0/main/thinking-recorder; LR="$A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions --strict-mcp-config --tools Bash,Read,Write --model haiku"
[ "$(cat "$TR/agent/llm" 2>/dev/null)" = "$LR" ] || echo "(2.17 setup: $OUT)"
echo stale > "$TR/STALE"
OUT=$("$SW" templates --from-home "$A/$HN" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: made $TR again from $TR.hire " && ! printf '%s\n' "$OUT" | grep -q "copied $TR again" \
  && grep -qx 'JOBMARK: the job.' "$TR/agent/system.md" && grep -qx '# Your memory' "$TR/agent/system.md" && [ "$(cat "$TR/agent/llm")" = "$LR" ] \
  && [ "$(readlink "$TR/.exec")" = "$A/home/lib/agent-1207/agent-src" ] && grep -qF "\"home\": \"$(realpath "$A/$HN")\"" "$TR.hire" \
  && [ -f "$TR.old-last/STALE" ] && [ ! -e "$TR/STALE" ] && grep -qx 'JOBMARK: the job.' "$TR.old-last/agent/system.md" && [ "$(cat "$TR.from")" = "from eca-claude
notes $RUN/main/desks/thinking/recorder/notes.md" ] \
  && ok "2.17 a template with .hire (aos9-hire's): templates --from-home <other home> makes it again by aos9-hire remake -- its system text (the job) and llm line (--tools, --model) as hired, links through ROOT/home, the copy it replaces kept as .old-last; not the generic eca-claude" || no "2.17 hired template" "rc=$rc: $OUT"
mv "$W/job.txt" "$W/job.gone"; M0=$(find "$TR" -type f -exec md5sum {} + | sort); N0=$(ls -d "$TR".old-* | wc -l)
OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: warning: $TR: aos9-hire remake failed (exit 1: .*job.*): left as it was" \
  && [ "$(find "$TR" -type f -exec md5sum {} + | sort)" = "$M0" ] && [ "$(ls -d "$TR".old-* | wc -l)" = "$N0" ] \
  && ok "2.18 ... its job file gone: remake fails -> left as it was (no generic copy), one warning line, exit 0" || no "2.18 remake fails" "rc=$rc: $OUT"
# a job file in a home of the root (aos9-hire --job ROOT/home/lib/aos9/hire/...): homes are renamed at a switch, so a
# path written down at hire time (12-12: ROOT/home-20261212e/...) is read from the home the template is made from
python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); d["job"] = sys.argv[2]; json.dump(d, open(sys.argv[1], "w"))' "$TR.hire" "$A/home-20991231x/lib/aos9/hire/job-recorder.md"
OUT=$("$SW" templates --from-home "$A/$HN" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: made $TR again from $TR.hire " && grep -qF "$(sed -n 1p "$A/$HN/lib/aos9/hire/job-recorder.md" | cut -c1-40)" "$TR/agent/system.md" \
  && ok "2.19 ... a .hire whose job is in a home that is not there now (ROOT/home-20991231x/lib/...): read from the home it is made from; remade" || no "2.19 job rebased" "rc=$rc: $OUT"
rm -rf "$TR" "$TR".* "$RUN/main" "$W/k" "$W/job.gone"; [ -n "$P0" ] || rm -rf "$A/persist"

echo; echo "# 3. --dry-run writes nothing"
BEFORE=$(snap)
OUT=$({ "$SW" --dry-run install; "$SW" --dry-run templates; "$SW" --dry-run mark "$S0/main/y" human; "$SW" --dry-run restart --go;
        "$SW" --dry-run flip new; "$SW" --dry-run migrate; "$SW" --dry-run all --go; echo "rc=$?"; "$SW" --dry-run back; echo "rc=$?"; } 2>&1)
AFTER=$(snap)
[ "$BEFORE" = "$AFTER" ] && ok "3.1 --dry-run install, templates, mark, restart --go, flip, migrate, all --go, back: the root and TMPDIR unchanged" \
  || no "3.1 dry-run wrote" "$(diff <(printf '%s\n' "$BEFORE") <(printf '%s\n' "$AFTER") | head -5)"
printf '%s\n' "$OUT" | grep -q "^aos9-switch: would copy $T again from " && printf '%s\n' "$OUT" | grep -q "^aos9-switch: would write $SWL/switch-[0-9]\{8\}-[0-9]\{6\}\.sh (from $H1 to $HN) and start it: setsid -f bash " \
  && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $A/$HN is there already" && printf '%s\n' "$OUT" | grep -qx "rc=1" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $A/$H1 -> $A/home-backup" && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $A/$HN -> $A/$H1" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would point $A/home at $H1 (now $H1)" && printf '%s\n' "$OUT" | grep -qx "aos9-switch: nothing to move in $A: it is in that layout already" \
  && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: no folder $A/home-backup (nothing to go back to)" && printf '%s\n' "$OUT" | grep -qx "rc=2" \
  && ok "3.2 ... each says what it would do (restart: the script in TMP/aos9-switch; flip: $H1 -> home-backup, $HN -> $H1 the same day; migrate: nothing; all: $HN there already -> 1; back: nothing to go back to -> 2)" || no "3.2 dry-run said" "$OUT"

echo; echo "# 4. restart: a kernel of the scratch root, a member from a template; print and --write stop nothing, --go switches (the same day)"
: > "$A/conf/main.env"   # no kernel without its env file, main neither (user 12-14)
OUT=$(AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-up" 2>&1); rc=$?
K=$RUN/main; AOS=$A/home/bin/aos
OUT2=$("$AOS" req "$K" kernel exec --cwd "$W" "$S0/main/repo-aos" 2>&1) && waitfor '[ -S "$K/kernel/procs/repo-aos/kernel/.sock" ] || [ -S "$K/kernel/procs/repo-aos/.sock" ]' 100 \
  && OUT2=$("$AOS" req "$K/kernel/procs/repo-aos" kernel exec --cwd "$W" "$S0/main/main" 2>&1)
M=$K/kernel/procs/repo-aos/kernel/procs/main
[ $rc = 0 ] && waitfor '[ "$("$AOS" req "$M" state 2>/dev/null)" = running ]' 100 && [ "$("$AOS" req "$M" src 2>&1)" = "$S0/main/main" ] \
  && ok "4.1 aos9-up on the scratch root; a kernel from template repo-aos, a member under it from template main (X src = the template)" || no "4.1 up" "rc=$rc: $OUT | $OUT2"
[ "$(ls -A "$RUN")" = main ] && [ ! -e "$A/var" ] && [ ! -e "$A/src" ] && ok "4.1a ... RUN has the kernel's root only; no ROOT/var, no ROOT/src (no pid file)" || no "4.1a layout" "$(ls -A "$RUN" "$A")"
OUT=$("$SW" --dry-run templates 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q '^error:' && ok "4.1b ... templates (dry run) with the kernel's folders in RUN: none taken for an unmarked template" || no "4.1b kernel folders" "rc=$rc: $OUT"
kp() { pgrep -fx -- "python3 $A/home/bin/kernel $K"; }     # the kernel of the scratch root, by its command line
PID=$(kp)
OUT=$("$SW" restart 2>&1); rc=$?
SH=$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: the switch script, not written .*: \(.*\)$/\1/p')
[ $rc = 0 ] && case "$SH" in "$SWL/switch-$D-"[0-9][0-9][0-9][0-9][0-9][0-9].sh) true;; *) false;; esac \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: start: setsid -f bash $SH > ${SH%.sh}.log 2>&1 < /dev/null" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: back: $SW --root $A --run $RUN --tmp $W/t9 back --go" && printf '%s\n' "$OUT" | grep -qF "$SW --root $A --run $RUN --tmp $W/t9 flip new; rc=" \
  && printf '%s\n' "$OUT" | grep -q "^aos9-switch: now: $A/home -> $H1 (commit $C2, dirty no, installed 20" && printf '%s\n' "$OUT" | grep -q "^aos9-switch: to:  $HN (commit $C1, dirty no, installed 20.*), named $H1 when switched to; $H1 becomes home-backup$" \
  && ok "4.2 restart -> 0: prints what each home came from ($H1: $C2, $HN: $C1; $HN will be named $H1), the script (TMP/aos9-switch/switch-<day>-<time>.sh, flip new), the start line (setsid, log) and the back line" || no "4.2 restart print" "rc=$rc: $OUT"
[ -z "$(ls "$SWL"/switch-* 2>/dev/null)" ] && ok "4.3 ... nothing written" || no "4.3 written" "$(ls "$SWL")"
OUT=$("$SW" restart home-new --write 2>&1); rc=$?; OUT2=$("$SW" restart --write 2>&1)
S1=$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); S2=$(printf '%s\n' "$OUT2" | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p')
[ $rc = 0 ] && [ -x "$S1" ] && [ -x "$S2" ] && [ "$S1" != "$S2" ] && bash -n "$S1" && [ "$(ls "$SWL" | wc -l)" = 2 ] && [ "$(stat -c %a "$SWL")" = 700 ] && [ ! -e "$A/persist" ] \
  && ok "4.4 restart --write -> 0: a switch script written in TMP/aos9-switch (mode 700; nothing in ROOT/persist; bash -n ok); again -> another name" || no "4.4 --write" "rc=$rc: $OUT | $OUT2"
sleep 4    # longer than the script's own wait: a script started by mistake would have stopped the kernel by now
[ "$(readlink "$A/home")" = "$H1" ] && [ "$(kp)" = "$PID" ] && kill -0 "$PID" && [ "$("$AOS" req "$K" state 2>&1)" = running ] \
  && [ "$("$AOS" req "$M" state 2>&1)" = running ] && [ -z "$(ls "$SWL"/*.log 2>/dev/null)" ] && [ -d "$A/$HN" ] \
  && ok "4.5 ... without --go nothing stopped: the same kernel pid running, the member running, home still -> $H1, $HN still there, no log" || no "4.5 something stopped" "$(readlink "$A/home") $PID"
OUT=$("$SW" flip new 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: kernels are up: main (it answers state: running).* -- flip only while they are all down" && [ -d "$A/$HN" ] \
  && ok "4.5b flip new while the kernel is up -> 1, refused; nothing moved" || no "4.5b flip while up" "rc=$rc: $OUT"
pgrep -f "$A/$H1/lib/agent-1207/timerproc" >/dev/null && ok "4.6 ... what runs is $H1's (timerproc)" || no "4.6 which home"
OUT=$("$SW" restart --go 2>&1); rc=$?
L=$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: started .*; its output: \(.*\)$/\1/p')
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: started $SWL/switch-.*\.sh detached (setsid)" && ok "4.7 restart --go -> 0 at once: the switch script started detached" || no "4.7 --go" "rc=$rc: $OUT"
waitfor 'grep -q "^== done" "$L" 2>/dev/null' 900
[ "$(readlink "$A/home")" = "$H1" ] && fromok "$A/home" "$C1" no && fromok "$A/home-backup" "$C2" no && [ ! -e "$A/$HN" ] && grep -qx "   commit $C1" "$L" \
  && grep -q '^aos9-down: kernel main stopped' "$L" && grep -q '^aos9-up: kernel main is up' "$L" && [ "$(grep -c '^rc=0$' "$L")" = 3 ] \
  && grep -qx "aos9-switch: moved $A/$H1 -> $A/home-backup" "$L" && grep -qx "aos9-switch: moved $A/$HN -> $A/$H1" "$L" \
  && ok "4.8 ... the same day: aos9-down, flip ($H1 -> home-backup: $C2; $HN -> $H1: $C1), home -> $H1 (commit $C1 in the log), aos9-up; three rc=0" || no "4.8 switch log" "$(cat "$L" 2>&1)"
[ -n "$(kp)" ] && [ "$(kp)" != "$PID" ] && ! kill -0 "$PID" 2>/dev/null && waitfor '[ "$("$AOS" req "$M" state 2>/dev/null)" = running ]' 150 \
  && grep -q "^main	running	$S0/main/main$" "$L" && ok "4.9 ... a new kernel; the member running again from its template, listed in the log under 'members'" || no "4.9 after" "$(tail -5 "$L")"
waitfor 'pgrep -f "$A/$H1/lib/agent-1207/timerproc" >/dev/null && ! pgrep -f "$A/home-backup/" >/dev/null' 100 && ok "4.10 ... what runs now is from $H1 (the new one), nothing from home-backup" || no "4.10 which home" "$(pgrep -af "$A/home")"
[ -z "$(find "$RUN" -xtype l 2>/dev/null)" ] && [ "$(readlink "$M/agent/mail/.exec")" = "$(realpath "$A/$H1")/lib/agent-1207/mail-exec" ] && ! grep -q '^warning: links under' "$L" \
  && ok "4.10b ... no link under RUN leads nowhere: what started again made its links into $H1 anew (agent/mail/.exec)" || no "4.10b links" "$(find "$RUN" -xtype l)"
OUT=$(bash -c "$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: back: //p')" 2>&1); rc=$?
L=$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: started .*; its output: \(.*\)$/\1/p')
[ $rc = 0 ] && waitfor 'grep -q "^== done" "$L" 2>/dev/null' 900 && [ "$(readlink "$A/home")" = "$H1" ] && [ "$(grep -c '^rc=0$' "$L")" = 3 ] \
  && fromok "$A/home" "$C2" no && fromok "$A/home-backup" "$C1" no && grep -qx "   commit $C2" "$L" && printf '%s\n' "$OUT" | grep -q "^aos9-switch: $T: a new copy from .*/home-backup/src/eca-claude is the same as the one there: left as it was" \
  && waitfor 'pgrep -f "$A/$H1/lib/agent-1207/timerproc" >/dev/null && ! pgrep -f "$A/home-backup/" >/dev/null' 100 \
  && waitfor '[ "$("$AOS" req "$M" state 2>/dev/null)" = running ]' 150 && ok "4.11 the back line it printed (templates from home-backup: the same, left; then flip back: the two trade places) -> home -> $H1 with commit $C2 again, home-backup $C1, the member running" || no "4.11 back" "rc=$rc: $OUT | $(cat "$L" 2>&1)"
! grep -q Traceback "$SWL"/switch-*.log "$K/log" && ok "4.12 no Traceback in the logs" || no "4.12 Traceback"
OUT=$(down 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && [ ! -e "$A/var" ] && ok "4.13 aos9-down -> 0, nothing left with the scratch folder in its command line; no ROOT/var made" || no "4.13 down" "rc=$rc: $OUT $(pgrep -af -- "$W")"
rm -f "$A/home"; OUT2=$("$SW" back 2>&1); rc2=$?; ln -s "$H1" "$A/home"
OUT3=$("$SW" restart home-nothere 2>&1); rc3=$?; OUT4=$("$SW" restart 2>&1); rc4=$?
[ $rc2 = 2 ] && [ $rc3 = 2 ] && [ $rc4 = 2 ] && printf '%s\n' "$OUT4" | grep -q "no folder $A/$HN (install first" \
  && ok "4.14 back with ROOT/home not a link, restart to another home, restart with no $HN -> 2" || no "4.14 refusals" "$rc2 $rc3 $rc4: $OUT2 | $OUT3 | $OUT4"
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && ok "4.15 nothing of the scratch root left running" || no "4.15 left" "$(pgrep -af -- "$W")"

# ----- stand-in homes on a root of their own (B): no kernel; each aos9-down, aos9-up leaves a line in B/calls -----
B=$W/b; RB=$B/run; SB=$W/tb/aos9-switch
sb() { AOS9_ROOT=$B AOS9_RUN=$RB AOS9_TMP=$W/tb "$SW" "$@"; }
# stub NAME conf|srcvar|old DAY [COMMIT]: a stand-in home knowing that layout (the line in its aos9-up; old: none);
# aos9-down exits with B/down-rc; aos9-up writes "up <the name its folder has now> <the env files it sees>"; aos answers
# "running" to state when B/up is there, and kernel ls -l with a member stopped when B/stopped is there; its
# src/eca-claude has a .exec (a member's target in a home)
stub() {
  mkdir -p "$B/$1/bin" "$B/$1/doc" "$B/$1/src/eca-claude"
  printf 'commit %s\ndirty no\ninstalled %s-%s-%sT10:00:00+08:00\n' "${4:-c-$1}" "${3:0:4}" "${3:4:2}" "${3:6:2}" > "$B/$1/doc/installed-from"
  { echo '#!/bin/sh'; case $2 in conf) echo '# layout: conf (stand-in)';; srcvar) echo '# layout: src-var (stand-in)';; esac
    echo "h=\$(cd \"\$(dirname \"\$0\")/..\" && pwd -P); echo \"up \${h##*/} \$(cd $B && ls -d run/*.env src/*.env conf/*.env 2>/dev/null | tr '\\n' ' ')\" >> $B/calls; echo 'aos9-up: (stand-in) up'"; } > "$B/$1/bin/aos9-up"
  printf '#!/bin/sh\nh=$(cd "$(dirname "$0")/.." && pwd -P); echo "down ${h##*/}" >> %s/calls; echo "aos9-down: (stand-in) still running: 999 x"; exit "$(cat %s/down-rc)"\n' "$B" "$B" > "$B/$1/bin/aos9-down"
  printf '#!/bin/sh\n[ "$1 $3" = "req state" ] && [ -e %s/up ] && echo running\n[ "$1 $3 $4" = "req kernel ls" ] && [ -e %s/stopped ] && printf "main\\tstopped\\tx\\n"\nexit 0\n' "$B" "$B" > "$B/$1/bin/aos"
  cp "$B/$1/bin/aos" "$B/$1/bin/kernel"; printf '#!/bin/sh\n' > "$B/$1/src/eca-claude/.exec"; chmod 755 "$B/$1/bin/"* "$B/$1/src/eca-claude/.exec"
}
# tmpl MAIN ALT USER: the template folders of kernels main, alt, user (each with .exec; dev-lead's tool and hook,
# repo-aos's kernel/ns)
tmpl() {
  local d
  for d in "$1/main" "$1/repo-aos" "$1/dev-lead" "$2/main" "$3/main"; do mkdir -p "$d" && printf '#!/bin/sh\n' > "$d/.exec" && chmod 755 "$d/.exec"; done
  mkdir -p "$1/repo-aos/kernel" "$1/dev-lead/agent/tools/now" "$1/dev-lead/agent/hooks" && : > "$1/repo-aos/kernel/ns" && : > "$1/dev-lead/agent/hooks/new_mail"
}
pyj() { python3 -c 'import json, sys; json.dump(json.loads(sys.argv[2]), open(sys.argv[1], "w"), indent=1)' "$@"; }
# regs MAIN ALT USER: the registers as the kernels left them (kernel.py: indent 1), the members' targets in the
# template folders given (as ~/aos9's on 12-13: run/src, run/src-alt, run/src-user; alt's repo-aos is main's, as
# there), and dev-lead's save.json (agent.py: one line, not ascii) with its tool and hook there; its history names the
# old place too and keeps it
regs() {
  local e='"kind": "exec", "status": "stopped", "pid": null'
  mkdir -p "$RB/main/kernel/procs/repo-aos/kernel/procs/dev-lead/agent" "$RB/alt/kernel/procs/repo-aos/kernel" "$RB/user/kernel" "$B/persist/main/dev/lead"
  pyj "$RB/main/kernel/registry.json" "{\"eca-claude\": {$e, \"target\": \"$B/home/src/eca-claude\", \"cwd\": \"$W\"}, \"repo-aos\": {$e, \"target\": \"$1/repo-aos\", \"cwd\": \"$W\", \"ns\": \"$1/repo-aos/kernel/ns\"}}"
  pyj "$RB/main/kernel/procs/repo-aos/kernel/registry.json" "{\"main\": {$e, \"target\": \"$1/main\", \"cwd\": \"$W\"}, \"dev-lead\": {$e, \"target\": \"$1/dev-lead\", \"cwd\": \"$B/persist/main/dev/lead\"}}"
  pyj "$RB/alt/kernel/registry.json" "{\"eca-claude\": {$e, \"target\": \"$B/home/src/eca-claude\", \"cwd\": \"$W\"}, \"repo-aos\": {$e, \"target\": \"$1/repo-aos\", \"cwd\": \"$W\"}}"
  pyj "$RB/alt/kernel/procs/repo-aos/kernel/registry.json" "{\"main\": {$e, \"target\": \"$2/main\", \"cwd\": \"$W\"}}"
  pyj "$RB/user/kernel/registry.json" "{\"main\": {$e, \"target\": \"$3/main\", \"cwd\": \"$W\"}}"
  python3 -c 'import json, sys; m = sys.argv[2]; open(sys.argv[1], "w", encoding="utf-8").write(json.dumps({"n": 3, "tools": [[m + "/dev-lead/agent/tools/now", "now"]], "hooks": {"new_mail": m + "/dev-lead/agent/hooks/new_mail"}, "history": [{"role": "user", "content": "läuft unter " + m + "/dev-lead"}]}, ensure_ascii=False))' \
    "$RB/main/kernel/procs/repo-aos/kernel/procs/dev-lead/agent/save.json" "$1"
}
DL=$RB/main/kernel/procs/repo-aos/kernel/procs/dev-lead/agent/save.json
# targets: each member of each register under RB, "register id target cwd ns" a line; want_t MAIN ALT USER: what it is
# when the template folders are those
targets() { python3 -c '
import json, os, sys
r = sys.argv[1]
for dp, _, fns in sorted(os.walk(r)):
    if os.path.basename(dp) == "kernel" and "registry.json" in fns:
        for i, e in sorted(json.load(open(os.path.join(dp, "registry.json"))).items()):
            print(os.path.relpath(dp, r), i, e.get("target"), e.get("cwd"), e.get("ns", "-"))' "$RB"; }
want_t() { printf '%s\n' "alt/kernel eca-claude $B/home/src/eca-claude $W -" "alt/kernel repo-aos $1/repo-aos $W -" "alt/kernel/procs/repo-aos/kernel main $2/main $W -" \
  "main/kernel eca-claude $B/home/src/eca-claude $W -" "main/kernel repo-aos $1/repo-aos $W $1/repo-aos/kernel/ns" \
  "main/kernel/procs/repo-aos/kernel dev-lead $1/dev-lead $B/persist/main/dev/lead -" "main/kernel/procs/repo-aos/kernel main $1/main $W -" "user/kernel main $3/main $W -"; }
# savej: dev-lead's tool, hook, the start of its history; want_s MAIN OLD: what it is with the template folder MAIN (the
# history still says OLD), the file one line and not ascii
savej() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1], encoding="utf-8")); print(d["tools"][0][0], d["hooks"]["new_mail"], d["history"][0]["content"])' "$DL"; }
want_s() { echo "$1/dev-lead/agent/tools/now $1/dev-lead/agent/hooks/new_mail läuft unter $2/dev-lead"; }
saveok() { [ "$(savej)" = "$(want_s "$@")" ] && [ "$(wc -l < "$DL")" = 0 ] && grep -q 'läuft' "$DL"; }
# live: B made as ~/aos9 was on 12-13 before the first switch (the layout before 12-13): home-20261212..e,
# run/{main,alt,user}, run/*.env, run/main.pid, run/src, run/src-alt, run/src-user (with .from, .hire, old copies),
# run/switch-1212*, the registers through run/src*; a home-new of this layout
live() {
  rm -rf "$B" "$SB"; mkdir -p "$B" "$SB" && echo 0 > "$B/down-rc" && : > "$B/calls"
  local h; for h in home-20261212 home-20261212b home-20261212c home-20261212d home-20261212e; do stub $h old 20261212; done
  ln -s home-20261212e "$B/home"; stub home-new conf "$D" c-new1
  mkdir -p "$RB"/main/kernel "$RB"/alt/kernel "$RB"/user/kernel "$RB"/src/main/agent "$RB"/src/main.old-20261212-142302 "$RB"/src-alt/main.old-20261212-151331
  tmpl "$RB/src" "$RB/src-alt" "$RB/src-user"
  echo X=alt > "$RB/alt.env"; : > "$RB/user.env"; echo 999999999 > "$RB/main.pid"
  echo 'system of main' > "$RB/src/main/agent/system.md"; ln -sfn "$B/home/lib/agent-1207/agent-src" "$RB/src/main/.exec"
  printf 'from eca-claude\nnotes wf/ws/main/notes.md\n' > "$RB/src/main.from"; echo 'from kernel' > "$RB/src/repo-aos.from"
  echo 'from eca-claude' > "$RB/src/dev-lead.from"; echo '{"job": "x"}' > "$RB/src/dev-lead.hire"
  echo 'from eca-claude' > "$RB/src-alt/main.from"; echo 'from human' > "$RB/src-user/main.from"
  for h in switch-1212 switch-1212b; do echo "$h" > "$RB/$h.sh"; echo "$h log" > "$RB/$h.log"; done
  regs "$RB/src" "$RB/src-alt" "$RB/src-user"
}
# live_sv: B made as ~/aos9 is on 12-13 evening: home -> home-20261213 (a home of 12-13), home-backup the last one of
# before 12-13, a home-new of this layout; ROOT/src (env files, templates, a README), ROOT/var (pid files, a switch
# log, old-homes), the links run/src, run/src-alt, run/src-user to ROOT/src/<k> put by hand, the registers through them
live_sv() {
  rm -rf "$B" "$SB"; mkdir -p "$B" "$SB" && echo 0 > "$B/down-rc" && : > "$B/calls"
  stub home-20261213 srcvar 20261213 c-sv; stub home-backup old 20261212 c-home-20261212e; ln -s home-20261213 "$B/home"; stub home-new conf "$D" c-new1
  tmpl "$B/src/main" "$B/src/alt" "$B/src/user"
  mkdir -p "$B/src/main/main.old-last" && echo 'from eca-claude' > "$B/src/main/main.from" && echo '{"job": "x"}' > "$B/src/main/dev-lead.hire"
  echo X=alt > "$B/src/alt.env"; : > "$B/src/user.env"; echo readme > "$B/src/README"
  mkdir -p "$B/var/log" "$B/var/old-homes" "$RB/main/kernel" "$RB/alt/kernel" "$RB/user/kernel"
  local k h; for k in main alt user; do echo 999999999 > "$B/var/$k.pid"; done
  echo sh > "$B/var/log/switch-20261213-183804.sh"; echo log > "$B/var/log/switch-20261213-183804.log"
  for h in home-20261212 home-20261212b home-20261212c home-20261212d; do mkdir -p "$B/var/old-homes/$h/bin"; done
  ln -s "$B/src/main" "$RB/src"; ln -s "$B/src/alt" "$RB/src-alt"; ln -s "$B/src/user" "$RB/src-user"
  regs "$RB/src" "$RB/src-alt" "$RB/src-user"
}
# snapb: B as it is (names, types, sizes, link targets; not the times, which moves change; the registers and save.json
# by their content), but the switch folder (where the switch scripts are written) and calls
snapb() { { find "$B" \( -path "$SB" -o -path "$B/calls" \) -prune -o -printf '%P %y %s %l\n'; find "$RB" \( -name registry.json -o -name save.json \) -exec md5sum {} +; } | sort; }
# tree TOP: the files under B/TOP with their content (what a move must keep)
tree() { (cd "$B/$1" 2>/dev/null && find . -type f -exec md5sum {} + | sort); }
lsb() { ls "$B/$1" 2>&1 | tr '\n' ' '; }
commit() { sed -n 's/^commit //p' "$B/$1/doc/installed-from"; }
was() { ls -A "$B" | grep '^\.switch-undo'; find "$RB" -name '*switch*' -o -name '*.new'; }     # what a flip leaves: nothing (no undo folder, no copy in RUN)
# swb STEP [ARGS]: write the switch script (restart/back --write ...) and run it here, not detached (sets S, L, rc)
swb() {
  S=$(sb "$@" --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log
  [ -n "$S" ] && bash "$S" > "$L" 2>&1 < /dev/null; rc=$?
}

echo; echo "# 5. the switch script when aos9-down does not stop everything: it stops there (user 12-12 paragraph 441)"
live; echo 1 > "$B/down-rc"; B0=$(snapb)
swb restart
[ "$rc" = 1 ] && grep -qx "error: aos9-down did not stop everything (rc=1; what is left is listed above): $B/home not switched, it still points at home-20261212e; nothing started again" "$L" \
  && grep -qx "    AOS_HOME=$B/home AOS9_RUN=$RB AOS9_CWD=$W $B/home/bin/aos9-up" "$L" && grep -qx "  or switch again: $SW --root $B --run $RB --tmp $W/tb restart --go" "$L" \
  && grep -qx '== stopped, not switched' "$L" && ok "5.1 aos9-down -> 1: the switch script exits 1, an error line (where home points, nothing started), how to clean up" || no "5.1 down failed" "rc=$rc: $(cat "$L" 2>&1)"
[ "$(readlink "$B/home")" = home-20261212e ] && [ "$(cat "$B/calls")" = "down home-20261212e" ] && ! grep -q '^== up' "$L" && [ "$(snapb)" = "$B0" ] \
  && ok "5.2 ... home still -> home-20261212e; nothing moved (the layout before as it was, the registers too), no aos9-up run (only aos9-down was)" || no "5.2 switched or started" "$(readlink "$B/home"): $(cat "$B/calls")"

echo; echo "# 6. from the layout before 12-13 to this one (conf): the switch script moves the layout and the paths in the registers"
echo 0 > "$B/down-rc"; : > "$B/calls"; TM=$(tree run/src); TA=$(tree run/src-alt)
swb restart
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(cat "$B/calls" | tr '\n' ';')" = "down home-20261212e;up home-$D conf/alt.env conf/user.env ;" ] \
  && ! grep -q '^error:' "$L" && [ "$(grep -c '^rc=0$' "$L")" = 3 ] && grep -q '^== done' "$L" \
  && ok "6.1 restart from the layout before -> 0: aos9-down of home-20261212e, flip, aos9-up of home-$D (it sees conf/alt.env, conf/user.env), three rc=0" || no "6.1 switch" "rc=$rc: $(cat "$B/calls") | $(cat "$L" 2>&1)"
[ "$(lsb run)" = "alt main user " ] && [ "$(lsb)" = "calls conf down-rc home home-20261212 home-20261212b home-20261212c home-20261212d home-$D home-backup persist run " ] && [ "$(lsb conf)" = "alt alt.env main user user.env " ] \
  && [ -f "$SB/switch-1212.sh" ] && [ -f "$SB/switch-1212b.log" ] && [ "$S" = "$SB/${S##*/}" ] \
  && ok "6.2 ... RUN has the kernels' roots only; ROOT: home, home-$D, home-backup, conf, persist, run (no src, no var); conf: <k>.env, main, alt, user; the switch logs in TMP/aos9-switch; the pid file deleted; home-20261212..d left (not deleted)" \
  || no "6.2 layout" "$(cd "$B" && find . -maxdepth 2 | sort | tr '\n' ' ')"
[ "$(tree conf/main)" = "$TM" ] && [ "$(tree conf/alt)" = "$TA" ] && [ "$(readlink "$B/conf/main/main/.exec")" = "$B/home/lib/agent-1207/agent-src" ] \
  && [ -d "$B/conf/main/main.old-20261212-142302" ] && [ "$(cat "$B/conf/main/dev-lead.hire")" = '{"job": "x"}' ] && [ "$(cat "$B/conf/alt.env")" = X=alt ] \
  && ok "6.3 ... what moved is as it was: the templates (files, .from, .hire, old copies, links), the env files" || no "6.3 content" "$(ls -la "$B/conf/main")"
[ "$(targets)" = "$(want_t "$B/conf/main" "$B/conf/alt" "$B/conf/user")" ] && saveok "$B/conf/main" "$RB/src" && [ -z "$(was)" ] \
  && grep -qx "aos9-switch: changed $RB/user/kernel/registry.json: main target: $RB/src-user/main -> $B/conf/user/main" "$L" && grep -q '^aos9-switch: checked after the moves: ' "$L" \
  && ok "6.4 ... each register (one level down too: target, ns; cwd and the home's eca left) and dev-lead's save.json (tools, hooks; its history not) now name ROOT/conf/<k>; each change said; no copy kept left; the check after the moves passed" \
  || no "6.4 registers" "$(diff <(targets) <(want_t "$B/conf/main" "$B/conf/alt" "$B/conf/user")) $(savej) $(was)"
[ "$(commit home)" = c-new1 ] && [ "$(commit home-backup)" = c-home-20261212e ] && grep -qxF "aos9-switch: left $B/home-20261212d there: a home-* that is not the one running, home-backup nor home-new (not deleted)" "$L" && [ -d "$B/home-20261212d" ] && grep -qx "aos9-switch: deleted $RB/main.pid" "$L" \
  && grep -q "^aos9-switch: flip new: $B/home -> home-20261212e now; home-new (installed $D) becomes home-$D" "$L" \
  && ok "6.5 ... home-new became home-$D (named by the day it was installed); home-20261212e became home-backup; each deleted thing said; each other home-* said and left" || no "6.5 homes" "$(cat "$L")"
N0=$(ls "$SB" | wc -l); OUT=$(sb back --no-templates --write 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $B/home-backup is a version of the layout before 12-13 .*switching to it is not done any more" \
  && [ "$(ls "$SB" | wc -l)" = "$N0" ] && [ "$(readlink "$B/home")" = "home-$D" ] \
  && ok "6.6 back to a home of the layout before 12-13 -> 2, refused before anything is written or stopped (not done any more)" || no "6.6 back to old" "rc=$rc: $OUT"

echo; echo "# 6a. from the layout of 12-13 with the links run/src* (as ~/aos9 is) to this one: the next switch cleans it"
live_sv; TM=$(tree src/main)
swb restart
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(commit home)" = c-new1 ] && [ "$(commit home-backup)" = c-sv ] \
  && [ "$(cat "$B/calls" | tr '\n' ';')" = "down home-20261213;up home-$D conf/alt.env conf/user.env ;" ] && ! grep -q '^error:' "$L" \
  && ok "6a.1 restart -> 0: home -> home-$D (this layout), home-backup the home of 12-13; the one before it deleted; aos9-up sees conf/*.env" || no "6a.1 switch" "rc=$rc: $(cat "$L")"
[ "$(lsb run)" = "alt main user " ] && [ "$(lsb)" = "calls conf down-rc home home-$D home-backup persist run " ] && [ "$(lsb conf)" = "README alt alt.env main user user.env " ] \
  && [ "$(tree conf/main)" = "$TM" ] && [ -f "$SB/switch-20261213-183804.log" ] && grep -qx "aos9-switch: took away the link $RB/src-alt -> $B/src/alt" "$L" \
  && grep -qx "aos9-switch: deleted $B/var/old-homes" "$L" && grep -qx "aos9-switch: deleted $B/var/alt.pid" "$L" && grep -qx "aos9-switch: deleted $B/home-backup" "$L" \
  && ok "6a.2 ... the three links taken away, ROOT/src moved into ROOT/conf (README too), the switch log into TMP/aos9-switch, the pid files and var/old-homes (whole) deleted (each said), no ROOT/src, no ROOT/var" \
  || no "6a.2 layout" "$(cd "$B" && find . -maxdepth 2 | sort | tr '\n' ' ') | $(cat "$L")"
[ "$(targets)" = "$(want_t "$B/conf/main" "$B/conf/alt" "$B/conf/user")" ] && saveok "$B/conf/main" "$RB/src" && [ -z "$(was)" ] \
  && ok "6a.3 ... the registers and save.json that went through the links now name ROOT/conf/<k>" || no "6a.3 registers" "$(diff <(targets) <(want_t "$B/conf/main" "$B/conf/alt" "$B/conf/user")) $(savej)"

echo; echo "# 6b. back from this layout to the home of 12-13 (conf -> src-var), forward again, a second switch the same day (conf -> conf)"
: > "$B/calls"; swb back --no-templates
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = home-20261213 ] && [ "$(commit home)" = c-sv ] && [ "$(commit home-backup)" = c-new1 ] \
  && [ "$(cat "$B/calls" | tr '\n' ';')" = "down home-$D;up home-20261213 src/alt.env src/user.env ;" ] && [ "$(lsb)" = "calls down-rc home home-20261213 home-backup persist run src " ] \
  && [ "$(lsb src)" = "README alt alt.env main user user.env " ] && [ "$(lsb run)" = "alt main user " ] && [ "$(tree src/main)" = "$TM" ] \
  && [ "$(targets)" = "$(want_t "$B/src/main" "$B/src/alt" "$B/src/user")" ] && saveok "$B/src/main" "$RB/src" && [ -z "$(was)" ] \
  && ok "6b.1 back -> 0: the two trade places (home -> home-20261213, home-backup the one of this layout); ROOT/conf moved into ROOT/src, the registers and save.json name ROOT/src/<k>; the links not made again, no ROOT/var (its aos9-up makes the pid files), the switch logs stay" \
  || no "6b.1 back to src-var" "rc=$rc: $(cat "$B/calls") | $(lsb) | $(diff <(targets) <(want_t "$B/src/main" "$B/src/alt" "$B/src/user")) | $(cat "$L")"
: > "$B/calls"; swb back --no-templates
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(commit home)" = c-new1 ] && [ "$(cat "$B/calls" | tr '\n' ';')" = "down home-20261213;up home-$D conf/alt.env conf/user.env ;" ] \
  && [ "$(lsb)" = "calls conf down-rc home home-$D home-backup persist run " ] && [ "$(targets)" = "$(want_t "$B/conf/main" "$B/conf/alt" "$B/conf/user")" ] && saveok "$B/conf/main" "$RB/src" \
  && ok "6b.2 back again goes forward again: home -> home-$D, ROOT/conf, the registers name it again" || no "6b.2 forward again" "rc=$rc: $(cat "$B/calls") | $(cat "$L")"
stub home-new conf "$D" c-new2; : > "$B/calls"; T0=$(targets)
swb restart
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(commit home)" = c-new2 ] && [ "$(commit home-backup)" = c-new1 ] && [ ! -e "$B/home-new" ] \
  && [ "$(lsb)" = "calls conf down-rc home home-$D home-backup persist run " ] && grep -qx "aos9-switch: deleted $B/home-backup" "$L" && [ -z "$(ls -A "$B" | grep '^\.switch-undo')" ] \
  && [ "$(targets)" = "$T0" ] && ! grep -q '^aos9-switch: changed ' "$L" && [ -z "$(was)" ] \
  && ok "6b.3 a second switch the same day (conf -> conf): home-$D (c-new1) -> home-backup, the home-backup before (c-sv) deleted, home-new (c-new2) -> home-$D; no register changed" || no "6b.3 same day twice" "rc=$rc: $(lsb) | $(cat "$L")"
: > "$B/calls"; swb back --no-templates
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(commit home)" = c-new1 ] && [ "$(commit home-backup)" = c-new2 ] && [ -z "$(ls -A "$B" | grep '^\.home-swap')" ] \
  && ok "6b.4 back when both were installed the same day: the two trade the names home-$D and home-backup (by a name of its own in between)" || no "6b.4 back same day" "rc=$rc: $(cat "$L")"
touch "$B/stopped"; stub home-new conf "$D" c-new3; swb restart; rm -f "$B/stopped"
[ "$rc" = 1 ] && [ "$(commit home)" = c-new3 ] && grep -qx "error: NOT RUNNING after the switch, under $RB/user:" "$L" && grep -q '^error: the switch is done, but not every member is running' "$L" \
  && ok "6b.5 a member not running after aos9-up (kernel ls -l says stopped): an error line NOT RUNNING under each kernel, the switch script exits 1 (switched all the same)" || no "6b.5 not running" "rc=$rc: $(cat "$L")"

echo; echo "# 6c. from the layout before 12-13 to the one of 12-13 (what the switch of 12-13 did, members stopped after it)"
live; stub home-new srcvar "$D" c-new1; swb restart
[ "$rc" = 0 ] && [ "$(lsb)" = "calls down-rc home home-20261212 home-20261212b home-20261212c home-20261212d home-$D home-backup persist run src var " ] && [ "$(lsb var)" = "main.pid " ] && [ "$(lsb run)" = "alt main user " ] \
  && [ "$(targets)" = "$(want_t "$B/src/main" "$B/src/alt" "$B/src/user")" ] && saveok "$B/src/main" "$RB/src" \
  && ok "6c.1 restart to a home of 12-13 -> 0: ROOT/src, the pid file in ROOT/var; the registers and save.json name ROOT/src/<k> (12-13 left them at run/src*: the members did not start)" \
  || no "6c.1 old -> src-var" "rc=$rc: $(lsb) | $(diff <(targets) <(want_t "$B/src/main" "$B/src/alt" "$B/src/user")) | $(savej)"

echo; echo "# 6d. a flip that fails half way, or whose check after the moves fails: everything put back, the version there was started again"
live_sv; B0=$(snapb)
for n in 3 15; do
  : > "$B/calls"; S=$(sb restart --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log
  AOS9_SWITCH_FAIL_AT=$n bash "$S" > "$L" 2>&1 < /dev/null; rc=$?
  [ "$rc" = 1 ] && grep -q "^error: aos9-switch: mv .* failed (made to fail: AOS9_SWITCH_FAIL_AT=$n)" "$L" && grep -q '^error: aos9-switch: flip new failed; everything is back as it was' "$L" \
    && { [ $n = 3 ] || grep -q "^error: aos9-switch: mv $B/home-new $B/home-$D failed" "$L"; } \
    && grep -qx "error: not switched (all put back as it was); starting again the version there was: home-20261213" "$L" \
    && [ "$(cat "$B/calls" | tr '\n' ';')" = "down home-20261213;up home-20261213 src/alt.env src/user.env ;" ] && [ "$(snapb)" = "$B0" ] \
    && ok "6d.$n the $n-th move fails ($([ $n = 3 ] && echo 'a template folder, after the links and the env files' || echo 'renaming home-new, the last: after the registers were changed')): flip -> 1, each step put back (the links, the registers, B as before), the script starts home-20261213 again, exits 1" \
    || no "6d.$n fail at $n" "rc=$rc: $(cat "$B/calls") | $(diff <(printf '%s\n' "$B0") <(snapb) | head -5) | $(cat "$L")"
done
chmod 555 "$B"; OUT=$(sb flip new 2>&1); rc=$?; chmod 755 "$B"
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: flip new failed; everything is back as it was' && printf '%s\n' "$OUT" | grep -qx "aos9-switch: made the link $RB/src -> $B/src/main again" && [ "$(snapb)" = "$B0" ] \
  && ok "6d.4 a real failure (the root not writable: ROOT/conf cannot be made, after the links were taken away) -> 1, the links made again, nothing left changed" || no "6d.4 real failure" "rc=$rc: $OUT"
pyj "$RB/user/kernel/registry.json" "{\"main\": {\"kind\": \"exec\", \"status\": \"stopped\", \"pid\": null, \"target\": \"$RB/src-user/main\", \"cwd\": \"$W\"}, \"ghost\": {\"kind\": \"exec\", \"status\": \"stopped\", \"pid\": null, \"target\": \"$RB/src-user/ghost\", \"cwd\": \"$W\"}}"
B0=$(snapb); OUT=$(sb flip new 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -qx "error: aos9-switch: check after the moves: $RB/user/kernel/registry.json: ghost: its target $RB/src-user/ghost goes through something in $RB that is no kernel root" \
  && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: flip new failed; everything is back as it was' && [ "$(snapb)" = "$B0" ] && [ "$(readlink "$B/home")" = home-20261213 ] \
  && ok "6d.5 a member whose template is not there (its target left through run/src-user): the check after the moves fails -> 1, all put back (links, registers, homes)" || no "6d.5 check fails" "rc=$rc: $OUT"

echo; echo "# 6e. refused before anything stops: a link run/src* that leads elsewhere, something in RUN or ROOT/var no layout has"
live_sv; ln -sfn "$W/elsewhere" "$RB/src-alt"; N0=$(ls "$SB" | wc -l)
OUT=$(sb restart --write 2>&1); rc=$?; OUT2=$(sb migrate 2>&1); rc2=$?
[ $rc = 2 ] && [ $rc2 = 2 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $RB/src-alt: a link to $W/elsewhere, not to the template folder $B/conf/alt or $B/src/alt -- take it away or make it the right link first" \
  && [ "$(ls "$SB" | wc -l)" = "$N0" ] && [ -z "$(cat "$B/calls")" ] && ok "6e.1 run/src-alt a link elsewhere: restart and migrate -> 2, nothing written, stopped or moved" || no "6e.1 bad link" "$rc $rc2: $OUT | $OUT2"
live_sv; echo note > "$RB/README"; mkdir "$B/var/mine"; B0=$(snapb)
OUT=$(sb restart --write 2>&1); rc=$?; OUT2=$(sb migrate 2>&1); rc2=$?
[ $rc = 2 ] && [ $rc2 = 2 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $RB/README; $B/var/mine: would be left where the layout of home-new has nothing" && [ "$(snapb)" = "$B0" ] \
  && ok "6e.2 RUN/README, ROOT/var/mine: restart and migrate -> 2, nothing moved" || no "6e.2 stray" "$rc $rc2: $OUT | $OUT2"

echo; echo "# 6f. migrate on its own (into the layout of the home running); its refusals"
live
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $B/home -> home-20261212e, a version of the layout before 12-13: its aos9-up would find no <kernel>.env" && [ -f "$RB/alt.env" ] \
  && ok "6f.1 migrate while home runs a version of the layout before -> 2 (its aos9-up would start main only): switch instead; nothing moved" || no "6f.1 migrate old home" "rc=$rc: $OUT"
live_sv; touch "$B/up"; python3 -c 'import socket, sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])' "$RB/main/.sock"
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: kernels are up: main (it answers state: running) -- migrate only while they are all down' && [ -L "$RB/src" ] \
  && ok "6f.2 migrate while a kernel answers state running -> 1, nothing moved" || no "6f.2 migrate while up" "rc=$rc: $OUT"
rm -f "$B/up" "$RB/main/.sock"; B1=$(snapb)
OUT=$(sb --dry-run migrate 2>&1); rc=$?
[ $rc = 0 ] && [ "$(snapb)" = "$B1" ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would take away the link $RB/src -> $B/src/main (the registers are made to lead to the template folder itself)" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would change $RB/user/kernel/registry.json: main target: $RB/src-user/main -> $B/src/user/main" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would delete $B/var/old-homes (the homes kept from the layout before 12-13: home-20261212 home-20261212b home-20261212c home-20261212d)" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $B/var/log/switch-20261213-183804.log -> $SB/switch-20261213-183804.log" \
  && ok "6f.3 --dry-run migrate (home of 12-13): says each step (the links, each register change, the old homes, the logs), changes nothing" || no "6f.3 dry migrate" "rc=$rc: $OUT"
OUT=$(AOS9_SWITCH_FAIL_AT=2 sb migrate 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: migrate failed; what it had done is back as it was' && [ "$(snapb)" = "$B1" ] \
  && ok "6f.4 migrate with its 2nd move failing -> 1, the links and the first move put back" || no "6f.4 migrate fails" "rc=$rc: $OUT"
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 0 ] && [ "$(lsb run)" = "alt main user " ] && [ "$(lsb var)" = "alt.pid main.pid user.pid " ] && [ "$(lsb)" = "calls down-rc home home-20261213 home-backup home-new persist run src var " ] \
  && [ "$(targets)" = "$(want_t "$B/src/main" "$B/src/alt" "$B/src/user")" ] && saveok "$B/src/main" "$RB/src" && [ -f "$SB/switch-20261213-183804.sh" ] \
  && ok "6f.5 migrate -> 0 (home of 12-13, all down): the links taken away, the registers and save.json name ROOT/src/<k>, var/old-homes deleted, the switch log moved; the pid files stay (that layout's)" \
  || no "6f.5 migrate" "rc=$rc: $OUT | $(lsb) $(lsb var)"
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: nothing to move in $B: it is in that layout already" && ok "6f.6 migrate again -> 0, nothing to move" || no "6f.6 again" "rc=$rc: $OUT"
ln -sfn home-backup "$B/home"; OUT=$(sb restart 2>&1); rc=$?; ln -sfn home-20261213 "$B/home"
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q "point it at a home-<date> first" && ok "6f.7 restart while home -> home-backup -> 2 (point it at a home-<date> first)" || no "6f.7 home at backup" "rc=$rc: $OUT"

echo; echo "# 6g. before restart --write/--go: processes of a kernel's root that are no kernel are listed, --go refuses them; a kernel is found by its command line, exactly"
live_sv; N0=$(ls "$SB" | wc -l)
python3 -c 'import time; time.sleep(120)' "$RB/main/x" & GP=$!
waitfor 'grep -q "$RB/main/x" /proc/$GP/cmdline 2>/dev/null' 50
OUT=$(sb restart --go 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q '^aos9-switch: warning: these are no kernel, and have a kernel.s root under ' && printf '%s\n' "$OUT" | grep -q "^aos9-switch:   pid $GP: python3 -c import time; time.sleep(120) " \
  && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: restart --go refused: stop the processes above first' && [ "$(ls "$SB" | wc -l)" = "$N0" ] && [ -z "$(cat "$B/calls")" ] && kill -0 "$GP" \
  && ok "6g.1 a process with run/main/... in its command line: restart --go -> 1, it is listed (pid, command line), nothing written, nothing stopped (it still runs)" || no "6g.1 leftovers --go" "rc=$rc: $OUT"
OUT=$(sb restart --write 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch:   pid $GP: python3 -c import time; time.sleep(120) " && printf '%s\n' "$OUT" | grep -q '^aos9-switch: wrote ' \
  && ok "6g.2 ... restart --write -> 0: listed all the same, written (nothing started)" || no "6g.2 leftovers --write" "rc=$rc: $OUT"
OUT=$(sb restart --go --ignore-leftovers 2>&1); rc=$?; OUT2=$(sb flip new 2>&1); rc2=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: restart: unknown argument --ignore-leftovers' && [ $rc2 = 1 ] \
  && printf '%s\n' "$OUT2" | grep -q "^error: aos9-switch: processes of the kernel roots still run (pid $GP) -- flip only while they are all down" \
  && [ -L "$RB/src" ] && [ -d "$B/src/main" ] && [ "$(readlink "$B/home")" = home-20261213 ] && [ "$(ls "$SB" | wc -l)" = "$((N0 + 1))" ] \
  && ok "6g.3 ... no flag to go on all the same (--ignore-leftovers: unknown argument, 2); flip itself (after aos9-down) refuses while that process runs: nothing moved" || no "6g.3 no --ignore-leftovers" "$rc $rc2: $OUT | $OUT2"
kill "$GP" 2>/dev/null; wait "$GP" 2>/dev/null
OUT=$(sb restart --write 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q 'warning: these are no kernel' && ok "6g.4 ... once it is gone: no warning" || no "6g.4 none" "rc=$rc: $OUT"
mkdir -p "$W/fk/bin" && printf 'import time\ntime.sleep(60)\n' > "$W/fk/bin/kernel"
python3 "$W/fk/bin/kernel" "$RB/main2" & F1=$!
python3 -c 'import time; time.sleep(60)' "$RB/mainx" & F2=$!
waitfor 'grep -q "$RB/mainx" /proc/$F2/cmdline 2>/dev/null && grep -q "$RB/main2" /proc/$F1/cmdline 2>/dev/null' 50
OUT=$(sb --dry-run migrate 2>&1); rc=$?; OUT2=$(sb restart --write 2>&1)
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q 'would be refused now' && ! printf '%s\n' "$OUT2" | grep -q 'warning: these are no kernel' \
  && ok "6g.5 <home>/bin/kernel on $RB/main2 and a process with $RB/mainx: neither is kernel main nor of its root (not a part of a name)" || no "6g.5 near names" "$OUT | $OUT2"
python3 "$W/fk/bin/kernel" "$RB/main" & F3=$!
waitfor 'grep -q "$RB/main" /proc/$F3/cmdline 2>/dev/null' 50
OUT=$(sb --dry-run migrate 2>&1); rc=$?; OUT2=$(sb restart --write 2>&1)
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: would be refused now: kernels are up: main (its kernel runs: pid $F3)" && ! printf '%s\n' "$OUT2" | grep -q 'warning: these are no kernel' \
  && ok "6g.6 <a home>/bin/kernel $RB/main exactly: kernel main is up (no pid file needed); a kernel is not listed as left over" || no "6g.6 kernel found" "$OUT | $OUT2"
kill "$F1" "$F2" "$F3" 2>/dev/null; wait "$F1" "$F2" "$F3" 2>/dev/null

echo; echo "# 6h. aos9-up refuses a root of a layout before (it would start main only, or read no env)"
mkdir -p "$W/u/home/bin" "$W/u/run" && ln -s "$A/home/bin/kernel" "$W/u/home/bin/kernel" && echo X=1 > "$W/u/run/alt.env"
OUT=$(AOS9_ROOT=$W/u AOS_HOME=$W/u/home "$A/home/bin/aos9-up" 2>&1); rc=$?
rm "$W/u/run/alt.env"; mkdir "$W/u/src"; OUT2=$(AOS9_ROOT=$W/u AOS_HOME=$W/u/home "$A/home/bin/aos9-up" 2>&1); rc2=$?
rmdir "$W/u/src"; ln -s "$W/u/conf" "$W/u/run/src"; OUT3=$(AOS9_ROOT=$W/u AOS_HOME=$W/u/home "$A/home/bin/aos9-up" 2>&1); rc3=$?; rm "$W/u/run/src"
[ $rc = 2 ] && [ $rc2 = 2 ] && [ $rc3 = 2 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-up: $W/u is in a layout before this one ($W/u/run/alt.env ...): move it first" \
  && printf '%s\n' "$OUT2" | grep -q "($W/u/src ...)" && printf '%s\n' "$OUT3" | grep -q "($W/u/run/src ...)" && [ ! -e "$W/u/var" ] \
  && ok "6h.1 aos9-up with RUN/alt.env, with ROOT/src, with a link RUN/src -> 2 each, says to migrate; nothing started" || no "6h.1 up old layout" "$rc $rc2 $rc3: $OUT | $OUT2 | $OUT3"
OUT=$(AOS9_ROOT=$W/u AOS_HOME=$W/u/home "$A/home/bin/aos9-up" 2>&1); rc=$?; mkdir -p "$W/u/run/main/kernel"
OUT2=$(AOS9_ROOT=$W/u AOS_HOME=$W/u/home "$A/home/bin/aos9-up" 2>&1); rc2=$?; rm -r "$W/u/run/main"
[ $rc = 2 ] && [ $rc2 = 2 ] && printf '%s\n' "$OUT" | grep -qx "error: aos9-up: no kernel to start: put one file $W/u/conf/<name>.env for each (empty is fine), e.g. : > $W/u/conf/root.env" \
  && printf '%s\n' "$OUT2" | grep -qx "aos9-up: note: $W/u/run/main has run as a kernel but there is no $W/u/conf/main.env: not started (to start it again: : > $W/u/conf/main.env)" \
  && [ -z "$(pgrep -f -- "$W/u/")" ] && ok "6h.2 aos9-up with no ROOT/conf/*.env -> 2, starts no kernel (main neither, user 12-14); a RUN/main without main.env said in a note" || no "6h.2 no env" "$rc $rc2: $OUT | $OUT2"

echo; echo "# 7. real kernels: a root as ~/aos9 is on 12-13 evening (a home of 12-13, templates in ROOT/src, the link run/src, a member one level down started through it) switched to this layout and back"
C=$W/c; RC=$C/run
sc() { AOS9_ROOT=$C AOS9_RUN=$RC AOS9_CWD=$W AOS9_TMP=$W/tc "$SW" "$@"; }
mkdir -p "$C"
# the home of 12-13: an install of this commit whose aos9-up reads ROOT/src/<k>.env and refuses no layout (as 12-13's)
OUT=$(sc install 2>&1) && mv "$C/home-new" "$C/home-$D" && ln -s "home-$D" "$C/home" && chmod u+w "$C/home-$D/bin" "$C/home-$D/bin/aos9-up" \
  && sed -i -e '/^old=; for f in/,/^\[ -z "\$old" \]/d' -e 's|^CONF=\$ROOT/conf$|CONF=$ROOT/src|' -e 's|^# layout: conf|# layout: src-var|' "$C/home-$D/bin/aos9-up" \
  && OUT=$(sc install 2>&1) && OUT=$(sc mark "$C/src/main/repo-aos" kernel 2>&1) && OUT=$(sc mark "$C/src/main/main" eca-claude 2>&1) && OUT=$(sc templates 2>&1) \
  && mkdir -p "$RC" && ln -s "$C/src/main" "$RC/src" && : > "$C/src/main.env" || echo "(7 setup: $OUT)"
AC=$C/home/bin/aos; KC=$RC/main; RA=$KC/kernel/procs/repo-aos; MC=$RA/kernel/procs/main
OUT=$(AOS_HOME=$C/home AOS9_ROOT=$C AOS9_RUN=$RC AOS9_CWD=$W "$C/home/bin/aos9-up" 2>&1); rc=$?
OUT2=$("$AC" req "$KC" kernel exec --cwd "$W" "$RC/src/repo-aos" 2>&1) && waitfor '[ -S "$RA/kernel/.sock" ] || [ -S "$RA/.sock" ]' 100 \
  && OUT2=$("$AC" req "$RA" kernel exec --cwd "$W" "$RC/src/main" 2>&1)
[ $rc = 0 ] && grep -q '^# layout: src-var' "$C/home/bin/aos9-up" && waitfor '[ "$("$AC" req "$MC" state 2>/dev/null)" = running ]' 100 && [ "$("$AC" req "$MC" src 2>&1)" = "$RC/src/main" ] \
  && ok "7.1 a home of 12-13 up on C; a kernel from the template repo-aos, a member main under it, both started through the link run/src" || no "7.1 up" "rc=$rc: $OUT | $OUT2"
S=$(sc restart --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log
[ -n "$S" ] && bash "$S" > "$L" 2>&1 < /dev/null; rc=$?
[ "$rc" = 0 ] && grep -q '^# layout: conf' "$C/home/bin/aos9-up" && [ ! -e "$C/src" ] && [ ! -L "$RC/src" ] && [ "$(ls -A "$RC")" = main ] && [ -d "$C/conf/main/main" ] \
  && grep -qx "aos9-switch: took away the link $RC/src -> $C/src/main" "$L" && ! grep -q 'NOT RUNNING' "$L" && grep -q '^aos9-switch: checked after the moves: ' "$L" \
  && ok "7.2 restart (the switch script, here) -> 0: home of this layout, ROOT/src moved into ROOT/conf, the link taken away, the check after the moves passed, every member running" || no "7.2 switch" "rc=$rc: $(cat "$L" 2>&1)"
waitfor '[ "$("$AC" req "$MC" state 2>/dev/null)" = running ]' 150 && grep -qF "\"target\": \"$C/conf/main/repo-aos\"" "$KC/kernel/registry.json" && [ "$("$AC" req "$RA" state 2>&1)" = running ] && [ "$("$AC" req "$MC" src 2>&1)" = "$C/conf/main/main" ] \
  && ! grep -qF "$RC/src" "$KC/kernel/registry.json" "$RA/kernel/registry.json" "$MC/agent/save.json" && grep -qF "$C/conf/main/main" "$MC/agent/save.json" \
  && ok "7.3 ... the kernel one level down (its register: ROOT/conf/main/repo-aos) and its member running again from ROOT/conf/main (X src); no register nor its save.json names run/src" || no "7.3 member" "$("$AC" req "$MC" state 2>&1) | $("$AC" req "$RA" state 2>&1) | $("$AC" req "$MC" src 2>&1) | $(grep -oF "$C/conf/main/main" "$MC/agent/save.json" | wc -l) | $(grep -F "$RC/src" "$KC/kernel/registry.json" "$RA/kernel/registry.json" "$MC/agent/save.json" | cut -c1-300)"
S=$(sc back --no-templates --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log
[ -n "$S" ] && bash "$S" > "$L" 2>&1 < /dev/null; rc=$?
[ "$rc" = 0 ] && grep -q '^# layout: src-var' "$C/home/bin/aos9-up" && [ ! -e "$C/conf" ] && [ -d "$C/src/main/main" ] && [ ! -e "$RC/src" ] && [ ! -L "$RC/src" ] && ! grep -q 'NOT RUNNING' "$L" \
  && waitfor '[ "$("$AC" req "$MC" state 2>/dev/null)" = running ]' 150 && [ "$("$AC" req "$MC" src 2>&1)" = "$C/src/main/main" ] \
  && ! grep -qF "$C/conf" "$KC/kernel/registry.json" "$RA/kernel/registry.json" "$MC/agent/save.json" \
  && ok "7.4 back (conf -> src-var) -> 0: the home of 12-13 again, ROOT/conf moved into ROOT/src (no link made again), the member running from ROOT/src/main; nothing names ROOT/conf" || no "7.4 back" "rc=$rc: $(cat "$L" 2>&1)"
! grep -q Traceback "$W"/tc/aos9-switch/*.log "$KC/log" "$RA/log" && ok "7.5 no Traceback in the logs" || no "7.5 Traceback"
OUT=$(AOS_HOME=$C/home AOS9_RUN=$RC "$C/home/bin/aos9-down" 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ -z "$(pgrep -f -- "$C/")" ]' 100 && ok "7.6 aos9-down -> 0, nothing of C left running" || no "7.6 down" "rc=$rc: $OUT $(pgrep -af -- "$C/")"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
