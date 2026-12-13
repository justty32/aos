#!/bin/bash
# test-switch.sh: checks aos9-switch on a scratch aos9 root (never ~/aos9) -- install into ROOT/home-new from git archive (a second one refused while it is there, a failed one taken away), the commit each home says it came from (doc/installed-from), mark and templates in ROOT/src/<kernel>/ (the changed places, one old copy <template>.old-last, a copy the same as the one there changes nothing, a template with no .from said, a template aos9-hire made remade from its .hire, its job found in the home it is made from), --dry-run writes nothing, restart without --go stops nothing, --go really switches a kernel of the scratch root to home-new on the same day (the home running becomes home-backup, home-new becomes home-<day>) and back goes back (the two trade places), the switch script stops without switching when aos9-down does not stop everything, and (stand-in homes) the layout before 12-13 moved into ROOT/src and ROOT/var by the switch script and back again when going back to such a home, a second switch the same day, a move that fails half way put back (the version there was started again), migrate on its own, --delete-old-homes, the guard of the scratch folder (--check-scratch, never ~/aos9), all without a model CLI.
# usage: proto9/install/test-switch.sh > out.txt 2>&1     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/sw-<time>-XXXX/ (left in place)
# The repo it installs from is a scratch git repo made from this proto9 (git archive HEAD when this is a checkout, else
# a copy), so it runs from a git archive copy too. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL"; exit 0 when
# nothing failed.
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test-switch.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }     # called through a link: the file it leads to (the only outside command before the guard)
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test-switch.sh || exit 2   # no real claude, codex or pi on PATH; first, before any outside command
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 600 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
unset AOS9_ROOT AOS9_RUN AOS9_REPO AOS9_CWD TMUX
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
export AOS9_ROOT=$A AOS9_REPO=$W/repo AOS9_CWD=$W TMPDIR=$W/tmp TMUX_TMPDIR=$W/tmux
SW=$HERE/aos9-switch
D=$(date +%Y%m%d); MD=$(date +%m%d)
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
down() { [ -x "$A/home/bin/aos9-down" ] && AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-down"; }
cleanup() {
  [ -n "$(pgrep -f -- "$W")" ] && down >/dev/null 2>&1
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
H1=home-$D; HN=home-new; S0=$A/src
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
grep -q '^# layout: src-var' "$A/$H1/bin/aos9-up" && ok "1.12 the installed aos9-up says the layout it knows (# layout: src-var)" || no "1.12 layout line"

echo; echo "# 2. mark and templates (ROOT/src/<kernel>/<name>)"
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
  && ok "2.2 mark: an unknown src, a folder outside ROOT/src/<kernel>/<name>, RUN/src/<name> (the place before), ROOT/src/<name> -> 2, nothing written" \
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
printf '%s\n' "$OUT" | grep -q "^aos9-switch: would copy $T again from " && printf '%s\n' "$OUT" | grep -q "^aos9-switch: would write $A/var/log/switch-[0-9]\{8\}-[0-9]\{6\}\.sh (from $H1 to $HN) and start it: setsid -f bash " \
  && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $A/$HN is there already" && printf '%s\n' "$OUT" | grep -qx "rc=1" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $A/$H1 -> $A/home-backup" && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $A/$HN -> $A/$H1" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would point $A/home at $H1 (now $H1)" && printf '%s\n' "$OUT" | grep -qx "aos9-switch: nothing of the layout before in $A: nothing to move" \
  && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: no folder $A/home-backup (nothing to go back to)" && printf '%s\n' "$OUT" | grep -qx "rc=2" \
  && ok "3.2 ... each says what it would do (restart: the script in ROOT/var/log; flip: $H1 -> home-backup, $HN -> $H1 the same day; migrate: nothing; all: $HN there already -> 1; back: nothing to go back to -> 2)" || no "3.2 dry-run said" "$OUT"

echo; echo "# 4. restart: a kernel of the scratch root, a member from a template; print and --write stop nothing, --go switches (the same day)"
OUT=$(AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-up" 2>&1); rc=$?
K=$RUN/main; AOS=$A/home/bin/aos
OUT2=$("$AOS" req "$K" kernel exec --cwd "$W" "$S0/main/repo-aos" 2>&1) && waitfor '[ -S "$K/kernel/procs/repo-aos/kernel/.sock" ] || [ -S "$K/kernel/procs/repo-aos/.sock" ]' 100 \
  && OUT2=$("$AOS" req "$K/kernel/procs/repo-aos" kernel exec --cwd "$W" "$S0/main/main" 2>&1)
M=$K/kernel/procs/repo-aos/kernel/procs/main
[ $rc = 0 ] && waitfor '[ "$("$AOS" req "$M" state 2>/dev/null)" = running ]' 100 && [ "$("$AOS" req "$M" src 2>&1)" = "$S0/main/main" ] \
  && ok "4.1 aos9-up on the scratch root; a kernel from template repo-aos, a member under it from template main (X src = the template)" || no "4.1 up" "rc=$rc: $OUT | $OUT2"
[ "$(ls -A "$RUN")" = main ] && [ -f "$A/var/main.pid" ] && ok "4.1a ... RUN has the kernel's root only; its pid in ROOT/var/main.pid" || no "4.1a layout" "$(ls -A "$RUN" "$A/var")"
OUT=$("$SW" --dry-run templates 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q '^error:' && ok "4.1b ... templates (dry run) with the kernel's folders in RUN: none taken for an unmarked template" || no "4.1b kernel folders" "rc=$rc: $OUT"
PID=$(cat "$A/var/main.pid")
OUT=$("$SW" restart 2>&1); rc=$?
SH=$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: the switch script, not written .*: \(.*\)$/\1/p')
[ $rc = 0 ] && case "$SH" in "$A/var/log/switch-$D-"[0-9][0-9][0-9][0-9][0-9][0-9].sh) true;; *) false;; esac \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: start: setsid -f bash $SH > ${SH%.sh}.log 2>&1 < /dev/null" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: back: $SW --root $A --run $RUN back --go" && printf '%s\n' "$OUT" | grep -qF "$SW --root $A --run $RUN flip new; rc=" \
  && printf '%s\n' "$OUT" | grep -q "^aos9-switch: now: $A/home -> $H1 (commit $C2, dirty no, installed 20" && printf '%s\n' "$OUT" | grep -q "^aos9-switch: to:  $HN (commit $C1, dirty no, installed 20.*), named $H1 when switched to; $H1 becomes home-backup$" \
  && ok "4.2 restart -> 0: prints what each home came from ($H1: $C2, $HN: $C1; $HN will be named $H1), the script (ROOT/var/log/switch-<day>-<time>.sh, flip new), the start line (setsid, log) and the back line" || no "4.2 restart print" "rc=$rc: $OUT"
[ -z "$(ls "$A"/var/log/switch-* 2>/dev/null)" ] && ok "4.3 ... nothing written" || no "4.3 written" "$(ls "$A/var/log")"
OUT=$("$SW" restart home-new --write 2>&1); rc=$?; OUT2=$("$SW" restart --write 2>&1)
S1=$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); S2=$(printf '%s\n' "$OUT2" | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p')
[ $rc = 0 ] && [ -x "$S1" ] && [ -x "$S2" ] && [ "$S1" != "$S2" ] && bash -n "$S1" && [ "$(ls "$A/var/log" | wc -l)" = 2 ] \
  && ok "4.4 restart --write -> 0: a switch script written in ROOT/var/log (bash -n ok); again -> another name" || no "4.4 --write" "rc=$rc: $OUT | $OUT2"
sleep 4    # longer than the script's own wait: a script started by mistake would have stopped the kernel by now
[ "$(readlink "$A/home")" = "$H1" ] && [ "$(cat "$A/var/main.pid")" = "$PID" ] && kill -0 "$PID" && [ "$("$AOS" req "$K" state 2>&1)" = running ] \
  && [ "$("$AOS" req "$M" state 2>&1)" = running ] && [ -z "$(ls "$A"/var/log/*.log 2>/dev/null)" ] && [ -d "$A/$HN" ] \
  && ok "4.5 ... without --go nothing stopped: the same kernel pid running, the member running, home still -> $H1, $HN still there, no log" || no "4.5 something stopped" "$(readlink "$A/home") $PID"
OUT=$("$SW" flip new 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: kernels are up: main (it answers state: running) -- flip only while they are all down" && [ -d "$A/$HN" ] \
  && ok "4.5b flip new while the kernel is up -> 1, refused; nothing moved" || no "4.5b flip while up" "rc=$rc: $OUT"
pgrep -f "$A/$H1/lib/agent-1207/timerproc" >/dev/null && ok "4.6 ... what runs is $H1's (timerproc)" || no "4.6 which home"
OUT=$("$SW" restart --go 2>&1); rc=$?
L=$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: started .*; its output: \(.*\)$/\1/p')
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: started $A/var/log/switch-.*\.sh detached (setsid)" && ok "4.7 restart --go -> 0 at once: the switch script started detached" || no "4.7 --go" "rc=$rc: $OUT"
waitfor 'grep -q "^== done" "$L" 2>/dev/null' 900
[ "$(readlink "$A/home")" = "$H1" ] && fromok "$A/home" "$C1" no && fromok "$A/home-backup" "$C2" no && [ ! -e "$A/$HN" ] && grep -qx "   commit $C1" "$L" \
  && grep -q '^aos9-down: kernel main stopped' "$L" && grep -q '^aos9-up: kernel main is up' "$L" && [ "$(grep -c '^rc=0$' "$L")" = 3 ] \
  && grep -qx "aos9-switch: moved $A/$H1 -> $A/home-backup" "$L" && grep -qx "aos9-switch: moved $A/$HN -> $A/$H1" "$L" \
  && ok "4.8 ... the same day: aos9-down, flip ($H1 -> home-backup: $C2; $HN -> $H1: $C1), home -> $H1 (commit $C1 in the log), aos9-up; three rc=0" || no "4.8 switch log" "$(cat "$L" 2>&1)"
[ "$(cat "$A/var/main.pid")" != "$PID" ] && ! kill -0 "$PID" 2>/dev/null && waitfor '[ "$("$AOS" req "$M" state 2>/dev/null)" = running ]' 150 \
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
! grep -q Traceback "$A"/var/log/switch-*.log "$K/log" && ok "4.12 no Traceback in the logs" || no "4.12 Traceback"
OUT=$(down 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && [ ! -e "$A/var/main.pid" ] && ok "4.13 aos9-down -> 0, nothing left with the scratch folder in its command line; ROOT/var/main.pid taken away" || no "4.13 down" "rc=$rc: $OUT $(pgrep -af -- "$W")"
rm -f "$A/home"; OUT2=$("$SW" back 2>&1); rc2=$?; ln -s "$H1" "$A/home"
OUT3=$("$SW" restart home-nothere 2>&1); rc3=$?; OUT4=$("$SW" restart 2>&1); rc4=$?
[ $rc2 = 2 ] && [ $rc3 = 2 ] && [ $rc4 = 2 ] && printf '%s\n' "$OUT4" | grep -q "no folder $A/$HN (install first" \
  && ok "4.14 back with ROOT/home not a link, restart to another home, restart with no $HN -> 2" || no "4.14 refusals" "$rc2 $rc3 $rc4: $OUT2 | $OUT3 | $OUT4"
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && ok "4.15 nothing of the scratch root left running" || no "4.15 left" "$(pgrep -af -- "$W")"

# ----- stand-in homes on a root of their own (B): no kernel; each aos9-down, aos9-up leaves a line in B/calls -----
B=$W/b; RB=$B/run
sb() { AOS9_ROOT=$B AOS9_RUN=$RB "$SW" "$@"; }
# stub NAME new|old DAY [COMMIT]: a stand-in home; new = its aos9-up has the layout line; aos9-down exits with B/down-rc;
# aos9-up writes "up <the name its folder has now> <the env files it sees>"; aos answers "running" to state when B/up is there
stub() {
  mkdir -p "$B/$1/bin" "$B/$1/doc"
  printf 'commit %s\ndirty no\ninstalled %s-%s-%sT10:00:00+08:00\n' "${4:-c-$1}" "${3:0:4}" "${3:4:2}" "${3:6:2}" > "$B/$1/doc/installed-from"
  { echo '#!/bin/sh'; [ "$2" = new ] && echo '# layout: src-var (stand-in)'
    echo "h=\$(cd \"\$(dirname \"\$0\")/..\" && pwd -P); echo \"up \${h##*/} \$(cd $B && ls -d run/*.env src/*.env 2>/dev/null | tr '\\n' ' ')\" >> $B/calls; echo 'aos9-up: (stand-in) up'"; } > "$B/$1/bin/aos9-up"
  printf '#!/bin/sh\nh=$(cd "$(dirname "$0")/.." && pwd -P); echo "down ${h##*/}" >> %s/calls; echo "aos9-down: (stand-in) still running: 999 x"; exit "$(cat %s/down-rc)"\n' "$B" "$B" > "$B/$1/bin/aos9-down"
  printf '#!/bin/sh\n[ "$1 $3" = "req state" ] && [ -e %s/up ] && echo running\nexit 0\n' "$B" > "$B/$1/bin/aos"
  cp "$B/$1/bin/aos" "$B/$1/bin/kernel"; chmod 755 "$B/$1/bin/"*
}
# live ROOT: B made as ~/aos9 was on 12-13 (the layout before): home-20261212..e, run/{main,alt,user}, run/*.env,
# run/*.pid, run/src, run/src-alt, run/src-user (with .from, .hire, old copies), run/switch-1212*; and a home-new of today
live() {
  rm -rf "$B"; mkdir -p "$B" && echo 0 > "$B/down-rc" && : > "$B/calls"
  local h; for h in home-20261212 home-20261212b home-20261212c home-20261212d home-20261212e; do stub $h old 20261212; done
  ln -s home-20261212e "$B/home"; stub home-new new "$D" c-new1
  mkdir -p "$RB"/main/kernel "$RB"/alt/kernel "$RB"/user/kernel "$RB"/src/main/agent "$RB"/src/main.old-20261212-142302 \
    "$RB"/src/repo-aos "$RB"/src/dev-lead "$RB"/src-alt/main "$RB"/src-alt/main.old-20261212-151331 "$RB"/src-user/main
  echo X=alt > "$RB/alt.env"; : > "$RB/user.env"; echo 999999999 > "$RB/main.pid"
  echo 'system of main' > "$RB/src/main/agent/system.md"; ln -s "$B/home/lib/agent-1207/agent-src" "$RB/src/main/.exec"
  printf 'from eca-claude\nnotes wf/ws/main/notes.md\n' > "$RB/src/main.from"; echo 'from kernel' > "$RB/src/repo-aos.from"
  echo 'from eca-claude' > "$RB/src/dev-lead.from"; echo '{"job": "x"}' > "$RB/src/dev-lead.hire"
  echo 'from eca-claude' > "$RB/src-alt/main.from"; echo 'from human' > "$RB/src-user/main.from"
  for h in switch-1212 switch-1212b; do echo "$h" > "$RB/$h.sh"; echo "$h log" > "$RB/$h.log"; done
}
# snapb: B as it is (names, types, sizes, link targets; not the times, which moves change), but var/log (where the
# switch scripts are written), var itself and calls
snapb() { find "$B" \( -path "$B/var/log" -o -path "$B/calls" \) -prune -o -printf '%P %y %s %l\n' | grep -v '^var d ' | sort; }
# tree TOP: the files under B/TOP with their content (what a move must keep)
tree() { (cd "$B/$1" 2>/dev/null && find . -type f -exec md5sum {} + | sort); }
# swb STEP [ARGS]: write the switch script (restart/back --write ...) and run it here, not detached (sets S, L, rc)
swb() {
  S=$(sb "$@" --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log
  [ -n "$S" ] && bash "$S" > "$L" 2>&1 < /dev/null; rc=$?
}

echo; echo "# 5. the switch script when aos9-down does not stop everything: it stops there (user 12-12 paragraph 441)"
live; echo 1 > "$B/down-rc"; B0=$(snapb)
swb restart
[ "$rc" = 1 ] && grep -qx "error: aos9-down did not stop everything (rc=1; what is left is listed above): $B/home not switched, it still points at home-20261212e; nothing started again" "$L" \
  && grep -qx "    AOS_HOME=$B/home AOS9_RUN=$RB AOS9_CWD=$W $B/home/bin/aos9-up" "$L" && grep -qx "  or switch again: $SW --root $B --run $RB restart --go" "$L" \
  && grep -qx '== stopped, not switched' "$L" && ok "5.1 aos9-down -> 1: the switch script exits 1, an error line (where home points, nothing started), how to clean up" || no "5.1 down failed" "rc=$rc: $(cat "$L" 2>&1)"
[ "$(readlink "$B/home")" = home-20261212e ] && [ "$(cat "$B/calls")" = "down home-20261212e" ] && ! grep -q '^== up' "$L" && [ "$(snapb)" = "$B0" ] \
  && ok "5.2 ... home still -> home-20261212e; nothing moved (the layout before as it was), no aos9-up run (only aos9-down was)" || no "5.2 switched or started" "$(readlink "$B/home"): $(cat "$B/calls")"

echo; echo "# 6. the layout of 12-13: the switch script moves the layout before (stand-in homes; B made as ~/aos9 was)"
echo 0 > "$B/down-rc"; : > "$B/calls"; TM=$(tree run/src); TA=$(tree run/src-alt)
swb restart
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(cat "$B/calls" | tr '\n' ';')" = "down home-20261212e;up home-$D src/alt.env src/user.env ;" ] \
  && ! grep -q '^error:' "$L" && [ "$(grep -c '^rc=0$' "$L")" = 3 ] && grep -q '^== done' "$L" \
  && ok "6.1 restart from the layout before -> 0: aos9-down of home-20261212e, flip, aos9-up of home-$D (it sees src/alt.env, src/user.env), three rc=0" || no "6.1 switch" "rc=$rc: $(cat "$B/calls") | $(cat "$L" 2>&1)"
[ "$(ls "$RB" | tr '\n' ' ')" = "alt main user " ] && [ "$(ls "$B" | tr '\n' ' ')" = "calls down-rc home home-$D home-backup run src var " ] \
  && [ "$(ls "$B/src" | tr '\n' ' ')" = "alt alt.env main user user.env " ] && [ "$(ls "$B/var" | tr '\n' ' ')" = "log main.pid old-homes " ] \
  && [ "$(ls "$B/var/old-homes" | tr '\n' ' ')" = "home-20261212 home-20261212b home-20261212c home-20261212d " ] \
  && [ -f "$B/var/log/switch-1212b.sh" ] && [ -f "$B/var/log/switch-1212.log" ] && [ "$S" = "$B/var/log/${S##*/}" ] \
  && ok "6.2 ... RUN has the kernels' roots only; ROOT: home, home-$D, home-backup, run, src, var; src: <k>.env, main, alt, user; var: main.pid, log (switch-1212*, this script), old-homes (home-20261212, b, c, d)" \
  || no "6.2 layout" "$(cd "$B" && find . -maxdepth 2 | sort | tr '\n' ' ')"
[ "$(tree src/main)" = "$TM" ] && [ "$(tree src/alt)" = "$TA" ] && [ "$(readlink "$B/src/main/main/.exec")" = "$B/home/lib/agent-1207/agent-src" ] \
  && [ -d "$B/src/main/main.old-20261212-142302" ] && [ "$(cat "$B/src/main/dev-lead.hire")" = '{"job": "x"}' ] && [ "$(cat "$B/src/alt.env")" = X=alt ] \
  && ok "6.3 ... what moved is as it was: the templates (files, .from, .hire, old copies, links), the env files" || no "6.3 content" "$(ls -la "$B/src/main")"
[ "$(sed -n 's/^commit //p' "$B/home/doc/installed-from")" = c-new1 ] && [ "$(sed -n 's/^commit //p' "$B/home-backup/doc/installed-from")" = c-home-20261212e ] \
  && grep -q "^aos9-switch: flip new: $B/home -> home-20261212e now; home-new (installed $D) becomes home-$D" "$L" \
  && ok "6.4 ... home-new became home-$D (named by the day it was installed); home-20261212e became home-backup" || no "6.4 homes" "$(cat "$L")"
: > "$B/calls"; swb back --no-templates
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = home-20261212 ] && [ "$(sed -n 's/^commit //p' "$B/home/doc/installed-from")" = c-home-20261212e ] \
  && [ "$(sed -n 's/^commit //p' "$B/home-backup/doc/installed-from")" = c-new1 ] && [ "$(cat "$B/calls" | tr '\n' ';')" = "down home-$D;up home-20261212 run/alt.env run/user.env ;" ] \
  && [ ! -e "$B/src" ] && [ "$(ls "$RB" | tr '\n' ' ')" = "alt alt.env main main.pid src src-alt src-user user user.env " ] && [ "$(tree run/src)" = "$TM" ] \
  && [ ! -e "$B/home-$D" ] && ok "6.5 back to a home of the layout before: the two trade places (home -> home-20261212, the day it was installed; home-backup the new one), the layout moved back (run/<k>.env, run/src, src-alt, src-user, run/main.pid), its aos9-up sees run/*.env" \
  || no "6.5 back to the layout before" "rc=$rc: $(cat "$B/calls") | $(ls "$B" "$RB") | $(cat "$L")"
[ -d "$B/var/old-homes/home-20261212b" ] && [ -f "$B/var/log/switch-1212.sh" ] && ok "6.5b ... the logs and the old homes stay in var" || no "6.5b var" "$(ls -R "$B/var" | head)"
: > "$B/calls"; swb back --no-templates
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(sed -n 's/^commit //p' "$B/home/doc/installed-from")" = c-new1 ] \
  && [ "$(cat "$B/calls" | tr '\n' ';')" = "down home-20261212;up home-$D src/alt.env src/user.env ;" ] && [ "$(ls "$RB" | tr '\n' ' ')" = "alt main user " ] \
  && [ "$(ls "$B" | tr '\n' ' ')" = "calls down-rc home home-$D home-backup run src var " ] \
  && ok "6.6 back again goes forward again: home -> home-$D, the layout of 12-13 again" || no "6.6 forward again" "rc=$rc: $(cat "$B/calls") | $(cat "$L")"
# a second switch the same day: home-$D (running) becomes home-backup, the home-backup before goes, home-new -> home-$D
stub home-new new "$D" c-new2; : > "$B/calls"
swb restart
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(sed -n 's/^commit //p' "$B/home/doc/installed-from")" = c-new2 ] \
  && [ "$(sed -n 's/^commit //p' "$B/home-backup/doc/installed-from")" = c-new1 ] && [ ! -e "$B/home-new" ] && [ -z "$(ls -d "$B"/var/home-backup.drop-* 2>/dev/null)" ] \
  && [ "$(ls "$B" | tr '\n' ' ')" = "calls down-rc home home-$D home-backup run src var " ] && grep -q '^aos9-switch: deleted the home-backup before (it was two versions back)' "$L" \
  && ok "6.7 a second switch the same day: home-$D (c-new1) -> home-backup, the home-backup before (home-20261212e) deleted, home-new (c-new2) -> home-$D" || no "6.7 same day twice" "rc=$rc: $(ls "$B") | $(cat "$L")"
: > "$B/calls"; swb back --no-templates
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(sed -n 's/^commit //p' "$B/home/doc/installed-from")" = c-new1 ] \
  && [ "$(sed -n 's/^commit //p' "$B/home-backup/doc/installed-from")" = c-new2 ] && [ -z "$(ls -A "$B" | grep '^\.home-swap')" ] \
  && ok "6.8 back when both were installed the same day: the two trade the names home-$D and home-backup (by a name of its own in between)" || no "6.8 back same day" "rc=$rc: $(cat "$L")"

echo; echo "# 6b. a move that fails half way: everything put back, the version there was started again"
live; B0=$(snapb)
for n in 3 16; do
  : > "$B/calls"; S=$(sb restart --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log
  AOS9_SWITCH_FAIL_AT=$n bash "$S" > "$L" 2>&1 < /dev/null; rc=$?
  [ "$rc" = 1 ] && grep -q "^error: aos9-switch: mv .* failed (made to fail: AOS9_SWITCH_FAIL_AT=$n)" "$L" && grep -q '^error: aos9-switch: flip new failed; everything is back as it was' "$L" \
    && grep -qx "error: not switched (all put back as it was); starting again the version there was: home-20261212e" "$L" \
    && [ "$(cat "$B/calls" | tr '\n' ';')" = "down home-20261212e;up home-20261212e run/alt.env run/user.env ;" ] && [ "$(snapb)" = "$B0" ] \
    && ok "6b.$n the $n-th move fails ($([ $n = 3 ] && echo 'moving the layout' || echo 'renaming home-new, after the layout and home-backup')): flip -> 1, each move put back (B as before, but var/log), the script starts home-20261212e again in the layout before, exits 1" \
    || no "6b.$n fail at $n" "rc=$rc: $(cat "$B/calls") | $(diff <(printf '%s\n' "$B0") <(snapb) | head -5) | $(cat "$L")"
done
mkdir "$B/home-20261212x"; chmod 555 "$B"; OUT=$(sb flip new 2>&1); rc=$?; chmod 755 "$B"; rmdir "$B/home-20261212x"
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: flip new failed; everything is back as it was' && [ "$(snapb)" = "$B0" ] \
  && ok "6b.3 a real failure (the root not writable: ROOT/src cannot be made for the first move) -> 1, nothing left changed" || no "6b.3 real failure" "rc=$rc: $OUT"

echo; echo "# 6c. migrate on its own; refusals; --delete-old-homes"
live
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $B/home -> home-20261212e, a version of the layout before: its aos9-up would find no <kernel>.env" && [ -f "$RB/alt.env" ] \
  && ok "6c.1 migrate while home runs a version of the layout before -> 2 (its aos9-up would start main only): switch instead; nothing moved" || no "6c.1 migrate old home" "rc=$rc: $OUT"
swb restart >/dev/null; mkdir -p "$RB/src-x/t" "$B/home-20261201"; echo Y=1 > "$RB/x.env"; echo note > "$RB/README"; touch "$B/up"
python3 -c 'import socket, sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])' "$RB/main/.sock"
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: kernels are up: main (it answers state: running) -- migrate only while they are all down' && [ -f "$RB/x.env" ] \
  && ok "6c.2 migrate while a kernel answers state running -> 1, nothing moved" || no "6c.2 migrate while up" "rc=$rc: $OUT"
rm -f "$B/up" "$RB/main/.sock"; B1=$(snapb)
OUT=$(sb --dry-run migrate 2>&1); rc=$?
[ $rc = 0 ] && [ "$(snapb)" = "$B1" ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $RB/x.env -> $B/src/x.env" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $B/home-20261201 -> $B/var/old-homes/home-20261201" && ok "6c.3 --dry-run migrate: says each move, moves nothing" || no "6c.3 dry migrate" "rc=$rc: $OUT"
OUT=$(AOS9_SWITCH_FAIL_AT=2 sb migrate 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: migrate failed; what it had moved is back where it was' && [ "$(snapb)" = "$B1" ] \
  && ok "6c.4 migrate with its 2nd move failing -> 1, the first put back" || no "6c.4 migrate fails" "rc=$rc: $OUT"
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 0 ] && [ -f "$B/src/x.env" ] && [ -d "$B/src/x/t" ] && [ -d "$B/var/old-homes/home-20261201" ] && [ "$(ls "$RB" | tr '\n' ' ')" = "README alt main user " ] \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: warning: $RB/README is in $RB and is no kernel root: left there (move it yourself)" \
  && ok "6c.5 migrate -> 0 (home runs a version of this layout, all down): x.env, src-x moved into src, home-20261201 into var/old-homes; RUN/README said and left" || no "6c.5 migrate" "rc=$rc: $OUT"
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: nothing of the layout before in $B: nothing to move" && ok "6c.6 migrate again -> 0, nothing to move" || no "6c.6 again" "rc=$rc: $OUT"
OUT=$(sb migrate --delete-old-homes 2>&1); rc=$?
[ $rc = 0 ] && [ ! -e "$B/var/old-homes" ] && [ -d "$B/home-backup" ] && [ -d "$B/home-$D" ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: deleted $B/var/old-homes/home-20261212b" \
  && ok "6c.7 migrate --delete-old-homes -> 0: what is in var/old-homes deleted (home, home-backup kept)" || no "6c.7 delete" "rc=$rc: $OUT"
live; swb restart --delete-old-homes
[ "$rc" = 0 ] && [ ! -e "$B/var/old-homes" ] && [ "$(ls "$B" | tr '\n' ' ')" = "calls down-rc home home-$D home-backup run src var " ] && grep -qx "aos9-switch: deleted $B/var/old-homes/home-20261212d" "$L" \
  && ok "6c.8 restart --delete-old-homes from the layout before: the old homes deleted once the switch is done (home-20261212e kept as home-backup)" || no "6c.8 restart delete" "rc=$rc: $(cat "$L")"
mkdir -p "$B/home-20261212"; N0=$(ls "$B/var/log" | wc -l); OUT=$(sb back --no-templates --write 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $B/home-backup would become home-20261212, but $B/home-20261212 is there already" && [ "$(ls "$B/var/log" | wc -l)" = "$N0" ] \
  && ok "6c.9 back when the name it would give is taken by another folder -> 2 before anything is written or stopped" || no "6c.9 name taken" "rc=$rc: $OUT"
rmdir "$B/home-20261212"; ln -sfn home-backup "$B/home"; OUT=$(sb restart 2>&1); rc=$?; ln -sfn "home-$D" "$B/home"
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q "point it at a home-<date> first" && ok "6c.10 restart while home -> home-backup -> 2 (point it at a home-<date> first)" || no "6c.10 home at backup" "rc=$rc: $OUT"

echo; echo "# 6d. aos9-up refuses a run folder of the layout before (it would start main only)"
mkdir -p "$W/u/home/bin" "$W/u/run" && ln -s "$A/home/bin/kernel" "$W/u/home/bin/kernel" && echo X=1 > "$W/u/run/alt.env"
OUT=$(AOS9_ROOT=$W/u AOS_HOME=$W/u/home "$A/home/bin/aos9-up" 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-up: $W/u/run is in the layout before 12-13 ($W/u/run/alt.env ...): move it first" && [ ! -e "$W/u/var" ] \
  && ok "6d.1 aos9-up with RUN/alt.env -> 2, says to migrate; nothing started" || no "6d.1 up old layout" "rc=$rc: $OUT"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
