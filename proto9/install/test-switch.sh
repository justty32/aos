#!/bin/bash
# test-switch.sh: checks aos9-switch on a scratch aos9 root (never ~/aos9) -- install from git archive and the names after it, the commit each home says it came from (doc/installed-from), mark and templates (the changed places and the old copy kept, a template with no .from said, a template aos9-hire made remade from its .hire), --dry-run writes nothing, restart without --go stops nothing, --go really switches a kernel of the scratch root to a home of another commit and back (each home's commit checked after the switch), the switch script stops without switching when aos9-down does not stop everything (stand-in homes), the guard of the scratch folder (--check-scratch, never ~/aos9), all without a model CLI.
# usage: proto9/install/test-switch.sh > out.txt 2>&1     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/sw-<time>-XXXX/ (left in place)
# The repo it installs from is a scratch git repo made from this proto9 (git archive HEAD when this is a checkout, else
# a copy), so it runs from a git archive copy too. Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL"; exit 0 when
# nothing failed.
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test-switch.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }     # called through a link: the file it leads to (the only outside command before the guard)
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test-switch.sh || exit 2   # no real claude, codex or pi on PATH; first, before any outside command
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 300 "$H0" "$@"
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
  && echo UNCOMMITTED-MARK >> "$W/repo/proto9/install/README.md" || { echo "cannot make the scratch repo"; exit 2; }
C1=$(G rev-parse HEAD~1); C2=$(G rev-parse HEAD)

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

echo "# 1. install"
OUT=$("$SW" install 2>&1); rc=$?
H1=home-$D; H2=home-${D}b
[ $rc = 0 ] && [ -x "$A/$H1/bin/aos9-up" ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: installed $A/$H1 from commit $C2" \
  && ok "1.1 install -> 0: $H1 (today's date), from HEAD of the repo, said with the full hash" || no "1.1 install" "rc=$rc: $OUT"
# fromok HOME COMMIT DIRTY: HOME/doc/installed-from is the three lines commit, dirty, installed (an ISO time)
fromok() { [ "$(sed -n '1s/^commit //p;2s/^dirty //p' "$1/doc/installed-from" 2>/dev/null | tr '\n' ' ')" = "$2 $3 " ] \
  && sed -n 3p "$1/doc/installed-from" | grep -qE '^installed [0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}[-+][0-9:]{5}$' && [ "$(wc -l < "$1/doc/installed-from")" = 3 ]; }
fromok "$A/$H1" "$C2" no && ok "1.1b ... $H1/doc/installed-from: commit $C2 (full hash), dirty no, installed <time>" || no "1.1b installed-from" "$(cat "$A/$H1/doc/installed-from" 2>&1)"
grep -q COMMITTED-MARK "$A/$H1/doc/README.md" && ! grep -q UNCOMMITTED-MARK "$A/$H1/doc/README.md" \
  && ok "1.2 ... from git archive: the committed change is in, the one not committed is not" || no "1.2 git archive"
[ -z "$(ls -A "$W/tmp")" ] && ok "1.3 ... the temporary copy is gone" || no "1.3 temporary copy" "$(ls -A "$W/tmp")"
OUT=$("$SW" install --commit HEAD~1 2>&1); rc=$?
[ $rc = 0 ] && [ -x "$A/$H2/bin/aos9-up" ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: installed $A/$H2 from commit $C1" && fromok "$A/$H2" "$C1" no \
  && ok "1.4 install --commit HEAD~1 again the same day -> $H2; its doc/installed-from says $C1" || no "1.4 second install" "rc=$rc: $OUT | $(cat "$A/$H2/doc/installed-from" 2>&1)"
mkdir "$A/home-${D}c"; ln -s nowhere "$A/home-${D}d"
OUT=$("$SW" --dry-run install --commit HEAD~1 --notes x/n.md 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: would install commit $C1 into $A/home-${D}e .*install --notes x/n.md --commit $C1 $A/home-${D}e)$" \
  && ok "1.5 --dry-run install --commit HEAD~1: names $C1 and home-${D}e (c taken by a folder, d by a link)" || no "1.5 dry-run names" "rc=$rc: $OUT"
OUT=$("$SW" install --commit no-such-commit 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: no commit no-such-commit' && ok "1.6 install --commit <none> -> 2, an error line" || no "1.6 bad commit" "rc=$rc: $OUT"
rmdir "$A/home-${D}c"; rm "$A/home-${D}d"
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

echo; echo "# 2. mark and templates"
ln -s "$H1" "$A/home"
OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 0 ] && [ "$OUT" = "aos9-switch: no template is marked ($RUN/*/<name>.from); nothing copied (aos9-switch mark <template> <src> [<notes>])" ] \
  && ok "2.0 templates with nothing marked and no template there -> 0, says nothing is marked" || no "2.0 nothing marked" "rc=$rc: $OUT"
OUT=$("$SW" mark "$RUN/src/main" eca-claude wf/ws/main/notes.md 2>&1) && "$SW" mark "$RUN/src-user/main" human >/dev/null 2>&1 \
  && "$SW" mark "$RUN/src/repo-aos" kernel >/dev/null 2>&1 && "$SW" mark "$RUN/src-sub/main" eca-claude-sub >/dev/null 2>&1
[ $? = 0 ] && [ "$(cat "$RUN/src/main.from")" = "from eca-claude
notes wf/ws/main/notes.md" ] && [ "$(cat "$RUN/src-user/main.from")" = "from human" ] \
  && ok "2.1 mark -> <template>.from beside it: from <src>, notes <path>" || no "2.1 mark" "$OUT"
OUT=$("$SW" mark "$RUN/src/x" no-such-src 2>&1); rc=$?; OUT2=$("$SW" mark "$W/elsewhere/x" human 2>&1); rc2=$?
OUT3=$("$SW" mark "$RUN/main" human 2>&1); rc3=$?
[ $rc = 2 ] && [ $rc2 = 2 ] && [ $rc3 = 2 ] && [ ! -e "$RUN/src/x.from" ] && ok "2.2 mark: an unknown src, a folder outside RUN/<dir>/<name>, RUN/<name> -> 2, nothing written" \
  || no "2.2 mark refusals" "$rc $rc2 $rc3: $OUT | $OUT2 | $OUT3"
OUT=$("$SW" templates 2>&1); rc=$?
T=$RUN/src/main; E=$A/$H1/src/eca-claude
[ $rc = 0 ] && [ -d "$T" ] && [ -d "$RUN/src-user/main" ] && [ -d "$RUN/src/repo-aos" ] && [ -d "$RUN/src-sub/main" ] \
  && printf '%s\n' "$OUT" | grep -q "^aos9-switch: made $T from $E (there was none)" && ok "2.3 templates -> 0: each marked template made (none was there)" || no "2.3 templates first" "rc=$rc: $OUT"
[ "$(cat "$T/notes_path")" = wf/ws/main/notes.md ] && grep -q '^Your notes: wf/ws/main/notes.md (from the folder you work in' "$T/agent/system.md" \
  && ! grep -q eca-aos "$T/agent/system.md" && ok "2.4 ... main: notes_path and the \"Your notes:\" line name wf/ws/main/notes.md" || no "2.4 notes" "$(cat "$T/notes_path")"
[ "$(cat "$T/agent/llm")" = "$A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions" ] \
  && [ "$(cat "$RUN/src-user/main/agent/llm")" = "$A/home/lib/agent-1207/human-llm --mode ack" ] \
  && ok "2.5 ... agent/llm: the llm path absolute through ROOT/home, its flags kept (eca-claude, human)" || no "2.5 llm" "$(cat "$T/agent/llm")"
c=0; bad=
while IFS= read -r -d '' l; do c=$((c+1)); case "$(readlink "$l")" in "$A/home/"*) [ -e "$l" ] || bad="$bad $l";; *) bad="$bad $l";; esac; done \
  < <(find "$RUN/src" "$RUN/src-user" "$RUN/src-sub" -type l -print0)
[ $c -ge 25 ] && [ -z "$bad" ] && [ "$(readlink "$T/.exec")" = "$A/home/lib/agent-1207/agent-src" ] && [ "$(readlink "$RUN/src/repo-aos/.exec")" = "$A/home/lib/agent-1207/kernel" ] \
  && ok "2.6 ... every link ($c) absolute through ROOT/home and resolving (.exec of main: agent-src; of repo-aos: kernel)" || no "2.6 links" "$c:$bad"
FILES=$(diff -rq --no-dereference "$E" "$T" | grep -v '^Symbolic links .* differ$' | sed "s|^Files $E/.* and $T/\(.*\) differ$|\1|" | sort | tr '\n' ' ')
[ "$FILES" = "agent/llm agent/system.md notes_path " ] \
  && ok "2.7 ... main differs from home/src/eca-claude only in its links, agent/llm, agent/system.md, notes_path (what 12-12's copies changed)" || no "2.7 diff" "$FILES"
[ ! -e "$RUN/src-sub/main/notes_path" ] && ok "2.8 ... a template marked with no notes keeps the source's (eca-claude-sub: none)" || no "2.8 no notes"
# 12-12's hand-made shape: an old copy with a file of its own; copied again from the other home, links stay through ROOT/home
echo stale > "$T/STALE"; echo '{"x": 1}' > "$RUN/src/main.from.bak"
OUT=$("$SW" templates --from-home "$A/$H2" 2>&1); rc=$?
OLD=$(ls -d "$T".old-* 2>/dev/null | head -n 1)
[ $rc = 0 ] && [ -n "$OLD" ] && [ -f "$OLD/STALE" ] && [ ! -e "$T/STALE" ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: copied $T again from $A/$H2/src/eca-claude; the old copy is $OLD" \
  && ok "2.9 templates --from-home <other home> -> 0: the old copy kept as <template>.old-<time> (with its own file), the new one without it" || no "2.9 again" "rc=$rc: $OUT"
printf '%s\n' "$OUT" | grep -q "^    Only in $OLD: STALE" && printf '%s\n' "$OUT" | grep -q "^aos9-switch:   the same as the old copy" \
  && ok "2.10 ... says how each new copy differs from the old one (main: STALE; the others: the same)" || no "2.10 diff said" "$OUT"
[ "$(readlink "$T/.exec")" = "$A/home/lib/agent-1207/agent-src" ] && [ "$(cat "$T/notes_path")" = wf/ws/main/notes.md ] \
  && [ "$(head -n 1 "$T/agent/llm" | cut -d' ' -f1)" = "$A/home/lib/agent-1207/eca-llm" ] && grep -q '^Your notes: wf/ws/main/notes.md ' "$T/agent/system.md" \
  && ok "2.11 ... copied from $H2 but its links and llm still go through ROOT/home (not $H2); the notes kept" || no "2.11 through home" "$(readlink "$T/.exec")"
[ "$(ls -d "$RUN"/*/*.from | wc -l)" = 4 ] && [ -z "$(ls -d "$RUN"/*/*.old-*.old-* 2>/dev/null)" ] && [ "$(ls -d "$RUN"/src*/*.old-* | wc -l)" = 4 ] \
  && ok "2.12 ... the four marks untouched; the old copies are not taken for templates (one old copy each, none of an old copy)" || no "2.12 marks" "$(ls "$RUN"/*)"
printf 'from eca-claude-sub\nnotes some/notes.md\n' > "$RUN/src-sub/bad.from"
OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $RUN/src-sub/bad: .*has no notes_path" && [ ! -e "$RUN/src-sub/bad" ] \
  && [ -z "$(ls -d "$RUN"/*/*.new-* 2>/dev/null)" ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: copied $T again" \
  && ok "2.13 notes for a source with no notes_path -> 1, that one not made, the others still copied, no half-made copy left" || no "2.13 bad notes" "rc=$rc: $OUT"
rm "$RUN/src-sub/bad.from"
# a template with no .from beside it (12-12's state: made by hand, never marked): said, not copied, exit 1; all stops
mkdir -p "$RUN/src-alt" && cp -a "$T" "$RUN/src-alt/main" && echo mine > "$RUN/src-alt/main/MINE"
OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -qx "error: aos9-switch: $RUN/src-alt/main has no $RUN/src-alt/main.from: not copied again (it has .exec: a member template?); mark it once: aos9-switch mark $RUN/src-alt/main <src> \\[<notes>\\]" \
  && [ "$(printf '%s\n' "$OUT" | grep -c '^error:')" = 1 ] && [ -f "$RUN/src-alt/main/MINE" ] && [ -z "$(ls -d "$RUN"/src-alt/main.old-* 2>/dev/null)" ] \
  && printf '%s\n' "$OUT" | grep -q "^aos9-switch: copied $T again" \
  && ok "2.14 a template with .exec but no .from -> 1, one error line naming it and how to mark it; it is left as it is, the marked ones still copied (old copies not named)" || no "2.14 unmarked" "rc=$rc: $OUT"
BEFORE=$(snap); OUT=$("$SW" --dry-run all 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^error: aos9-switch: $RUN/src-alt/main has no " && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: templates failed; nothing restarted' \
  && ! printf '%s\n' "$OUT" | grep -q 'would write .*switch-' && [ "$BEFORE" = "$(snap)" ] \
  && ok "2.15 ... all (dry run) stops before restart: templates failed, nothing restarted" || no "2.15 all with unmarked" "rc=$rc: $OUT"
OUT=$("$SW" mark "$RUN/src-alt/main" eca-claude wf/ws/alt/notes.md 2>&1) && OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q '^error:' && [ ! -e "$RUN/src-alt/main/MINE" ] && [ -f "$(ls -d "$RUN"/src-alt/main.old-* | head -n 1)/MINE" ] \
  && [ "$(cat "$RUN/src-alt/main/notes_path")" = wf/ws/alt/notes.md ] \
  && ok "2.16 ... marked once: templates -> 0, copied again (its own file kept in the old copy), notes wf/ws/alt/notes.md" || no "2.16 marked" "rc=$rc: $OUT"

# 12-12: a template aos9-hire made (thinking-recorder: .from to eca-claude and .hire) was copied again as the generic
# eca-claude (its system.md and llm lost); now templates has aos9-hire remake it from its .hire instead
[ -e "$A/persist" ] && P0=1 || P0=
printf 'JOBMARK: the job.\n' > "$W/job.txt"; mkdir -p "$W/k/kernel" && echo '{}' > "$W/k/kernel/registry.json"
OUT=$("$A/home/bin/aos9-hire" --root "$A" new --kernel main --under "$W/k" --dept thinking --name recorder --model haiku --tools Bash,Read,Write --job "$W/job.txt" 2>&1)
TR=$RUN/src/thinking-recorder; LR="$A/home/lib/agent-1207/eca-llm claude --dangerously-skip-permissions --strict-mcp-config --tools Bash,Read,Write --model haiku"
[ "$(cat "$TR/agent/llm" 2>/dev/null)" = "$LR" ] || echo "(2.17 setup: $OUT)"
OUT=$("$SW" templates --from-home "$A/$H2" 2>&1); rc=$?
OLDR=$(ls -d "$TR".old-* 2>/dev/null | head -n 1)
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: made $TR again from $TR.hire " && ! printf '%s\n' "$OUT" | grep -q "copied $TR again" \
  && grep -qx 'JOBMARK: the job.' "$TR/agent/system.md" && grep -qx '# Your memory' "$TR/agent/system.md" && [ "$(cat "$TR/agent/llm")" = "$LR" ] \
  && [ "$(readlink "$TR/.exec")" = "$A/home/lib/agent-1207/agent-src" ] && grep -qF "\"home\": \"$(realpath "$A/$H2")\"" "$TR.hire" \
  && [ -n "$OLDR" ] && grep -qx 'JOBMARK: the job.' "$OLDR/agent/system.md" && [ "$(cat "$TR.from")" = "from eca-claude
notes $RUN/main/desks/thinking/recorder/notes.md" ] \
  && ok "2.17 a template with .hire (aos9-hire's): templates --from-home <other home> makes it again by aos9-hire remake -- its system text (the job) and llm line (--tools, --model) as hired, links through ROOT/home, the old copy kept; not the generic eca-claude" || no "2.17 hired template" "rc=$rc: $OUT"
mv "$W/job.txt" "$W/job.gone"; M0=$(find "$TR" -type f -exec md5sum {} + | sort); N0=$(ls -d "$TR".old-* | wc -l)
OUT=$("$SW" templates 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: warning: $TR: aos9-hire remake failed (exit 1: .*job.*): left as it was" \
  && [ "$(find "$TR" -type f -exec md5sum {} + | sort)" = "$M0" ] && [ "$(ls -d "$TR".old-* | wc -l)" = "$N0" ] \
  && ok "2.18 ... its job file gone: remake fails -> left as it was (no generic copy), one warning line, exit 0" || no "2.18 remake fails" "rc=$rc: $OUT"
rm -rf "$TR" "$TR".* "$RUN/main" "$W/k" "$W/job.gone"; [ -n "$P0" ] || rm -rf "$A/persist"

echo; echo "# 3. --dry-run writes nothing"
BEFORE=$(snap)
OUT=$({ "$SW" --dry-run install; "$SW" --dry-run templates; "$SW" --dry-run mark "$RUN/src/y" human; "$SW" --dry-run restart "$H2" --go;
        "$SW" --dry-run all --go; echo "rc=$?"; } 2>&1)
AFTER=$(snap)
[ "$BEFORE" = "$AFTER" ] && ok "3.1 --dry-run install, templates, mark, restart --go, all --go: the root and TMPDIR unchanged" \
  || no "3.1 dry-run wrote" "$(diff <(printf '%s\n' "$BEFORE") <(printf '%s\n' "$AFTER") | head -5)"
printf '%s\n' "$OUT" | grep -q "^aos9-switch: would copy $T again from " && printf '%s\n' "$OUT" | grep -q "^aos9-switch: would write $RUN/switch-$MD.sh (from $H1 to $H2) and start it: setsid -f bash " \
  && printf '%s\n' "$OUT" | grep -q "^aos9-switch: would install commit $C2 into $A/home-${D}c " && printf '%s\n' "$OUT" | grep -q "^aos9-switch: would copy $T again from $A/home-${D}c/src/eca-claude" \
  && printf '%s\n' "$OUT" | grep -q "^aos9-switch: would write $RUN/switch-$MD.sh (from $H1 to home-${D}c) and start it" && printf '%s\n' "$OUT" | grep -qx "rc=0" \
  && ok "3.2 ... each says what it would do (all: install home-${D}c, templates from it, restart onto it)" || no "3.2 dry-run said" "$OUT"

echo; echo "# 4. restart: a kernel of the scratch root, a member from a template; print and --write stop nothing, --go switches"
OUT=$(AOS_HOME=$A/home AOS9_RUN=$RUN "$A/home/bin/aos9-up" 2>&1); rc=$?
K=$RUN/main; AOS=$A/home/bin/aos
OUT2=$("$AOS" req "$K" kernel exec --cwd "$W" "$RUN/src/repo-aos" 2>&1) && waitfor '[ -S "$K/kernel/procs/repo-aos/kernel/.sock" ] || [ -S "$K/kernel/procs/repo-aos/.sock" ]' 100 \
  && OUT2=$("$AOS" req "$K/kernel/procs/repo-aos" kernel exec --cwd "$W" "$RUN/src/main" 2>&1)
M=$K/kernel/procs/repo-aos/kernel/procs/main
[ $rc = 0 ] && waitfor '[ "$("$AOS" req "$M" state 2>/dev/null)" = running ]' 100 && [ "$("$AOS" req "$M" src 2>&1)" = "$RUN/src/main" ] \
  && ok "4.1 aos9-up on the scratch root; a kernel from template repo-aos, a member under it from template main (X src = the template)" || no "4.1 up" "rc=$rc: $OUT | $OUT2"
OUT=$("$SW" --dry-run templates 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q '^error:' && ok "4.1b ... templates (dry run) with the kernel's folders in RUN: none taken for an unmarked template" || no "4.1b kernel folders" "rc=$rc: $OUT"
PID=$(cat "$RUN/main.pid")
OUT=$("$SW" restart "$H2" 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: the switch script, not written .*: $RUN/switch-$MD.sh$" && printf '%s\n' "$OUT" | grep -qx "aos9-switch: start: setsid -f bash $RUN/switch-$MD.sh > $RUN/switch-$MD.log 2>&1 < /dev/null" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: back: $SW --root $A --run $RUN restart $H1 --go" && printf '%s\n' "$OUT" | grep -qF "ln -sfn $H2 " \
  && printf '%s\n' "$OUT" | grep -q "^aos9-switch: now: $A/home -> $H1 (commit $C2, dirty no, installed 20" && printf '%s\n' "$OUT" | grep -q "^aos9-switch: to:  $H2 (commit $C1, dirty no, installed 20" \
  && ok "4.2 restart $H2 -> 0: prints what each home came from ($H1: $C2, $H2: $C1), the script, the start line (setsid, log) and the back line" || no "4.2 restart print" "rc=$rc: $OUT"
[ -z "$(ls "$RUN"/switch-* 2>/dev/null)" ] && ok "4.3 ... nothing written" || no "4.3 written" "$(ls "$RUN")"
OUT=$("$SW" restart "$H2" --write 2>&1); rc=$?; OUT2=$("$SW" restart "$H2" --write 2>&1)
[ $rc = 0 ] && [ -x "$RUN/switch-$MD.sh" ] && [ -x "$RUN/switch-${MD}b.sh" ] && bash -n "$RUN/switch-$MD.sh" && printf '%s\n' "$OUT2" | grep -q "^aos9-switch: start: setsid -f bash $RUN/switch-${MD}b.sh " \
  && ok "4.4 restart --write -> 0: switch-$MD.sh written (bash -n ok); again -> switch-${MD}b.sh" || no "4.4 --write" "rc=$rc: $OUT"
sleep 4    # longer than the script's own wait: a script started by mistake would have stopped the kernel by now
[ "$(readlink "$A/home")" = "$H1" ] && [ "$(cat "$RUN/main.pid")" = "$PID" ] && kill -0 "$PID" && [ "$("$AOS" req "$K" state 2>&1)" = running ] \
  && [ "$("$AOS" req "$M" state 2>&1)" = running ] && [ -z "$(ls "$RUN"/*.log 2>/dev/null)" ] \
  && ok "4.5 ... without --go nothing stopped: the same kernel pid running, the member running, home still -> $H1, no log" || no "4.5 something stopped" "$(readlink "$A/home") $PID"
pgrep -f "$A/$H1/lib/agent-1207/timerproc" >/dev/null && ! pgrep -f "$A/$H2/lib/" >/dev/null && ok "4.6 ... what runs is $H1's (timerproc)" || no "4.6 which home"
OUT=$("$SW" restart "$H2" --go 2>&1); rc=$?
L=$RUN/switch-${MD}c.log
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch: started $RUN/switch-${MD}c.sh detached (setsid)" && ok "4.7 restart --go -> 0 at once: switch-${MD}c.sh started detached" || no "4.7 --go" "rc=$rc: $OUT"
waitfor 'grep -q "^== done" "$L" 2>/dev/null' 900
[ "$(readlink "$A/home")" = "$H2" ] && fromok "$A/home" "$C1" no && grep -qx "   commit $C1" "$L" && grep -q '^aos9-down: kernel main stopped' "$L" && grep -q '^aos9-up: kernel main is up' "$L" && [ "$(grep -c '^rc=0$' "$L")" = 2 ] \
  && ok "4.8 ... its log: aos9-down stopped kernel main, home -> $H2 (its doc/installed-from in the log: commit $C1), aos9-up brought it up, both rc=0" || no "4.8 switch log" "$(cat "$L" 2>&1)"
[ "$(cat "$RUN/main.pid")" != "$PID" ] && ! kill -0 "$PID" 2>/dev/null && waitfor '[ "$("$AOS" req "$M" state 2>/dev/null)" = running ]' 150 \
  && grep -q "^main	running	$RUN/src/main$" "$L" && ok "4.9 ... a new kernel; the member running again from its template, listed in the log under 'members'" || no "4.9 after" "$(tail -5 "$L")"
waitfor 'pgrep -f "$A/$H2/lib/agent-1207/timerproc" >/dev/null && ! pgrep -f "$A/$H1/lib/" >/dev/null' 100 && ok "4.10 ... what runs now is $H2's" || no "4.10 which home" "$(pgrep -af "$A/home-")"
OUT=$(bash -c "$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: back: //p')" 2>&1); rc=$?
L=$RUN/switch-${MD}d.log
[ $rc = 0 ] && waitfor 'grep -q "^== done" "$L" 2>/dev/null' 900 && [ "$(readlink "$A/home")" = "$H1" ] && [ "$(grep -c '^rc=0$' "$L")" = 2 ] \
  && fromok "$A/home" "$C2" no && grep -qx "   commit $C2" "$L" \
  && waitfor 'pgrep -f "$A/$H1/lib/agent-1207/timerproc" >/dev/null && ! pgrep -f "$A/$H2/lib/" >/dev/null' 100 \
  && waitfor '[ "$("$AOS" req "$M" state 2>/dev/null)" = running ]' 150 && ok "4.11 the back line it printed -> home -> $H1 again (commit $C2 again in home/doc/installed-from and the log), $H1's running, the member too" || no "4.11 back" "rc=$rc: $OUT | $(cat "$L" 2>&1)"
! grep -q Traceback "$RUN"/switch-*.log "$K/log" && ok "4.12 no Traceback in the logs" || no "4.12 Traceback"
OUT=$(down 2>&1); rc=$?
[ $rc = 0 ] && waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && ok "4.13 aos9-down -> 0, nothing left with the scratch folder in its command line" || no "4.13 down" "rc=$rc: $OUT $(pgrep -af -- "$W")"
rm -f "$A/home"; OUT2=$("$SW" restart "$H2" 2>&1); rc2=$?; ln -s "$H1" "$A/home"
OUT3=$("$SW" restart home-nothere 2>&1); rc3=$?
[ $rc2 = 2 ] && [ $rc3 = 2 ] && ok "4.14 restart with ROOT/home not a link, or to a home that is not there -> 2" || no "4.14 refusals" "$rc2 $rc3: $OUT2 | $OUT3"
waitfor '[ -z "$(pgrep -f -- "$W")" ]' 50 && ok "4.15 nothing of the scratch root left running" || no "4.15 left" "$(pgrep -af -- "$W")"

echo; echo "# 5. the switch script when aos9-down does not stop everything: it stops there (user 12-12 paragraph 441)"
# stand-in homes: bin/aos9-down exits with what $A/down-rc says, aos9-up and aos only leave a line in $A/calls
stub() {
  mkdir -p "$A/$1/bin"
  printf '#!/bin/sh\necho "down %s" >> "%s/calls"; echo "aos9-down: (stand-in) still running: 999 x"; exit "$(cat "%s/down-rc")"\n' "$1" "$A" "$A" > "$A/$1/bin/aos9-down"
  printf '#!/bin/sh\necho "up %s" >> "%s/calls"; echo "aos9-up: (stand-in) kernel main is up"\n' "$1" "$A" > "$A/$1/bin/aos9-up"
  printf '#!/bin/sh\necho "aos %s" >> "%s/calls"\n' "$1" "$A" > "$A/$1/bin/aos"
  chmod 755 "$A/$1/bin/aos9-down" "$A/$1/bin/aos9-up" "$A/$1/bin/aos"
}
# swrun: write the switch script onto home-s2 and run it here, not detached (sets S, L, rc)
swrun() {
  S=$("$SW" restart home-s2 --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log
  [ -n "$S" ] && bash "$S" > "$L" 2>&1 < /dev/null; rc=$?
}
stub home-s1; stub home-s2; ln -sfn home-s1 "$A/home"; : > "$A/calls"; echo 1 > "$A/down-rc"
swrun
[ "$rc" = 1 ] && grep -qx "error: aos9-down did not stop everything (rc=1; what is left is listed above): $A/home not switched, it still points at home-s1; nothing started again" "$L" \
  && grep -qx "    AOS_HOME=$A/home AOS9_RUN=$RUN AOS9_CWD=$W $A/home/bin/aos9-up" "$L" && grep -qx "  or switch again: $SW --root $A --run $RUN restart home-s2 --go" "$L" \
  && grep -qx '== stopped, not switched' "$L" && ok "5.1 aos9-down -> 1: the switch script exits 1, an error line (where home points, nothing started), how to clean up" || no "5.1 down failed" "rc=$rc: $(cat "$L" 2>&1)"
[ "$(readlink "$A/home")" = home-s1 ] && [ "$(cat "$A/calls")" = "down home-s1" ] && ! grep -q '^== up' "$L" \
  && ok "5.2 ... home still -> home-s1; no aos9-up run, neither the old one nor the new one (only aos9-down was)" || no "5.2 switched or started" "$(readlink "$A/home"): $(cat "$A/calls")"
: > "$A/calls"; echo 0 > "$A/down-rc"
swrun
[ "$rc" = 0 ] && [ "$(readlink "$A/home")" = home-s2 ] && [ "$(grep -v '^aos ' "$A/calls" | tr '\n' ';')" = "down home-s1;up home-s2;" ] \
  && ! grep -q '^error:' "$L" && [ "$(grep -c '^rc=0$' "$L")" = 2 ] && grep -q '^== done' "$L" \
  && ok "5.3 aos9-down -> 0: as before: home -> home-s2, then its aos9-up, both rc=0, exit 0" || no "5.3 down ok" "rc=$rc: $(cat "$A/calls") | $(cat "$L" 2>&1)"
ln -sfn "$H1" "$A/home"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
