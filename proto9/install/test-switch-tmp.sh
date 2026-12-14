#!/bin/bash
# test-switch-tmp.sh: checks where aos9-switch keeps the switch scripts and their logs (TMP/aos9-switch, mode 700; user 12-14 paragraphs 659, 660) and that flip, back and migrate move those of ROOT/persist/company/switch there (names kept), take away that folder, persist/company and persist only when empty, leave the switch script running and its log, refuse a link at TMP/aos9-switch, put all back on a failure, and move across file systems -- on a scratch aos9 root (never ~/aos9, never the real /tmp/aos9-switch) with stand-in homes (no kernel, no model).
# usage: proto9/install/test-switch-tmp.sh > out.txt 2>&1     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/swt-<time>-XXXX/ (left in place)
# Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL"; exit 0 when nothing failed.
case $0 in */*) H0=$0;; *) H0=./$0;; esac
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test-switch-tmp.sh || exit 2   # no real claude, codex or pi on PATH
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 300 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
unset AOS9_ROOT AOS9_RUN AOS9_REPO AOS9_CWD AOS9_TMP AOS9_SWITCH_FAIL_AT TMUX
export LC_ALL=C
umask 022
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}
case $(realpath -m -- "$SCR")/ in "$(realpath -m "$HOME/aos9")"/*) echo "refused: the scratch folder $SCR is in the live ~/aos9"; exit 2;; esac
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/swt-$(date +%m%d-%H%M%S)-XXXX") || exit 2
echo "scratch: $W"
B=$W/b; RB=$B/run; T=$W/t; SD=$W/t/aos9-switch; OS=$B/persist/company/switch; CALLS=$W/calls; XT=
SW=$HERE/aos9-switch
D=$(date +%Y%m%d)
export AOS9_ROOT=$B AOS9_RUN=$RB AOS9_CWD=$W AOS9_TMP=$T
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
cleanup() { [ -n "$XT" ] && rm -rf -- "$XT"; }    # XT: our own folder on another file system (made below), if any
trap cleanup EXIT

# stub NAME DAY COMMIT: a stand-in home of this layout (conf); aos9-up, aos9-down leave a line in CALLS
stub() {
  rm -rf "${B:?}/$1"; mkdir -p "$B/$1/bin" "$B/$1/doc"
  printf 'commit %s\ndirty no\ninstalled %s-%s-%sT10:00:00+08:00\n' "$3" "${2:0:4}" "${2:4:2}" "${2:6:2}" > "$B/$1/doc/installed-from"
  printf '#!/bin/sh\n# layout: conf (stand-in)\nh=$(cd "$(dirname "$0")/.." && pwd -P); echo "up ${h##*/}" >> %s\n' "$CALLS" > "$B/$1/bin/aos9-up"
  printf '#!/bin/sh\nh=$(cd "$(dirname "$0")/.." && pwd -P); echo "down ${h##*/}" >> %s\n' "$CALLS" > "$B/$1/bin/aos9-down"
  printf '#!/bin/sh\nexit 0\n' > "$B/$1/bin/aos"; cp "$B/$1/bin/aos" "$B/$1/bin/kernel"; chmod 755 "$B/$1/bin/"*
}
# fresh: B on this layout, home -> home-20261201, a home-new; the old switch folder with the two files of 12-14
# (persist holds nothing else); TMP empty
fresh() {
  rm -rf "$B" "$T"; mkdir -p "$RB/main/kernel" "$B/conf" "$OS" "$T" && : > "$B/conf/main.env" && : > "$CALLS"
  stub home-20261201 20261201 c-old; ln -s home-20261201 "$B/home"; stub home-new "$D" c-new1
  echo 'old sh' > "$OS/switch-20261214-143459.sh"; echo 'old log' > "$OS/switch-20261214-143459.log"
}
sb() { "$SW" "$@"; }
swb() { S=$(sb "$@" --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log; [ -n "$S" ] && bash "$S" > "$L" 2>&1 < /dev/null; rc=$?; }
snapb() { find "$B" "$T" -printf '%p %y %s %l\n' | sort; }
oldok() { [ "$(cat "$SD/switch-20261214-143459.sh" 2>/dev/null)" = 'old sh' ] && [ "$(cat "$SD/switch-20261214-143459.log" 2>/dev/null)" = 'old log' ]; }

echo "# 1. where: TMP/aos9-switch (mode 700); the old ones of ROOT/persist/company/switch moved there, the empty folders taken away"
fresh; B0=$(snapb)
OUT=$(sb --dry-run flip new 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $OS/switch-20261214-143459.log -> $SD/switch-20261214-143459.log" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $OS/switch-20261214-143459.sh -> $SD/switch-20261214-143459.sh" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would take away the empty folder $OS" && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would take away the empty folder $B/persist/company" \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: would take away the empty folder $B/persist" && [ "$(snapb)" = "$B0" ] \
  && ok "1.1 --dry-run flip new -> 0: says each old file it would move to TMP/aos9-switch and the three empty folders it would take away; nothing changed" || no "1.1 dry-run" "rc=$rc: $OUT"
OUT=$(sb restart --write 2>&1); rc=$?; S=$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p')
[ $rc = 0 ] && case "$S" in "$SD/switch-$D-"[0-9][0-9][0-9][0-9][0-9][0-9].sh) true;; *) false;; esac && [ "$(stat -c %a "$SD")" = 700 ] \
  && printf '%s\n' "$OUT" | grep -qx "aos9-switch: start: setsid -f bash $S > ${S%.sh}.log 2>&1 < /dev/null" && printf '%s\n' "$OUT" | grep -qx "aos9-switch: back: $SW --root $B --run $RB --tmp $T back --go" \
  && grep -qF -- "--tmp $T flip new; rc=" "$S" && grep -q "AOS9_TMP=$T\$" "$S" && [ -f "$OS/switch-20261214-143459.log" ] \
  && ok "1.2 restart --write -> 0: the script in TMP/aos9-switch (made mode 700); the start and back lines printed; the script passes TMP on to flip; nothing moved yet" || no "1.2 write" "rc=$rc: $OUT"
L=${S%.sh}.log; bash "$S" > "$L" 2>&1 < /dev/null; rc=$?
[ $rc = 0 ] && [ "$(readlink "$B/home")" = "home-$D" ] && oldok && [ ! -e "$B/persist" ] && grep -qx "aos9-switch: took away the empty folder $B/persist" "$L" \
  && grep -qx "aos9-switch: moved $OS/switch-20261214-143459.log -> $SD/switch-20261214-143459.log" "$L" && [ "$(ls "$SD" | wc -l)" = 4 ] \
  && ok "1.3 the switch -> 0: the two old files in TMP/aos9-switch, names and content kept; persist/company/switch, persist/company, persist taken away (each said)" || no "1.3 switch" "rc=$rc: $(cat "$L")"

echo; echo "# 2. only empty folders go (rmdir); what else is there stays as it was"
fresh; mkdir -p "$B/persist/company/handbook" "$B/persist/main/dev" && echo hb > "$B/persist/company/handbook/README.md"
swb restart
[ "$rc" = 0 ] && oldok && [ ! -e "$OS" ] && [ "$(cat "$B/persist/company/handbook/README.md")" = hb ] && [ -d "$B/persist/main/dev" ] && ! grep -q "empty folder $B/persist/company\$" "$L" \
  && ok "2.1 persist/company/handbook, persist/main there: the old files moved, persist/company/switch taken away, persist/company and persist left (the handbook as it was)" || no "2.1 not empty" "rc=$rc: $(cat "$L")"
fresh; mkdir -p "$OS/keep" && echo k > "$OS/keep/x"; ln -s nowhere "$OS/a-link"
swb restart
[ "$rc" = 0 ] && oldok && [ "$(cat "$OS/keep/x")" = k ] && [ -L "$OS/a-link" ] && [ -d "$B/persist/company" ] && ! grep -q 'took away the empty folder' "$L" \
  && ok "2.2 a folder and a link in persist/company/switch: the files moved, the folder and link left, no folder taken away" || no "2.2 left" "rc=$rc: $(ls -A "$OS") | $(cat "$L")"

echo; echo "# 3. the switch script running now, in the old folder (written by an older aos9-switch): itself and its log left there"
fresh; ME=$OS/switch-20261214-150000.sh
printf '#!/bin/bash\n%q --root %q --run %q flip new\n' "$SW" "$B" "$RB" > "$ME"
bash "$ME" > "${ME%.sh}.log" 2>&1 < /dev/null; rc=$?
[ $rc = 0 ] && oldok && [ -f "$ME" ] && [ -f "${ME%.sh}.log" ] && grep -qx "aos9-switch: left $ME there: the switch script running now (or its log)" "${ME%.sh}.log" \
  && grep -qx "aos9-switch: left ${ME%.sh}.log there: the switch script running now (or its log)" "${ME%.sh}.log" && grep -q '^aos9-switch: flip new done' "${ME%.sh}.log" \
  && [ ! -e "$SD/${ME##*/}" ] && [ -d "$OS" ] && ok "3.1 flip run by a script in persist/company/switch -> 0: the other two moved; the script and its .log (being written) left, so the folder stays" || no "3.1 self" "rc=$rc: $(cat "${ME%.sh}.log")"
OUT=$(bash -c "\"$SW\" --dry-run migrate" 2>&1)
printf '%s\n' "$OUT" | grep -qx "aos9-switch: would move $ME -> $SD/${ME##*/}" && ok "3.2 ... run from anything else (migrate here): those two are old files like the rest (would move)" || no "3.2 not self" "$OUT"

echo; echo "# 4. back, migrate do the same"
fresh; swb restart; mkdir -p "$OS" && echo 'old2' > "$OS/switch-20261213-202742.log"
swb back --no-templates
[ "$rc" = 0 ] && [ "$(readlink "$B/home")" = home-20261201 ] && [ "$(cat "$SD/switch-20261213-202742.log")" = old2 ] && [ ! -e "$B/persist" ] && [ -f "$L" ] && case "$L" in "$SD"/*) true;; *) false;; esac \
  && ok "4.1 back -> 0: its log in TMP/aos9-switch; an old log in persist/company/switch moved there, the empty folders taken away" || no "4.1 back" "rc=$rc: $(cat "$L")"
mkdir -p "$OS" && echo 'old3' > "$OS/switch-20261213-182944.log"
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 0 ] && [ "$(cat "$SD/switch-20261213-182944.log")" = old3 ] && [ ! -e "$B/persist" ] && printf '%s\n' "$OUT" | grep -q '^aos9-switch: now in the layout ' \
  && ok "4.2 migrate (nothing else to move) -> 0: the old log moved, the empty folders taken away" || no "4.2 migrate" "rc=$rc: $OUT"
OUT=$(sb migrate 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qx "aos9-switch: nothing to move in $B: it is in that layout already" && ok "4.3 migrate again -> 0, nothing to move" || no "4.3 again" "rc=$rc: $OUT"

echo; echo "# 5. TMP/aos9-switch a link, a failure half way: refused or all put back"
fresh; mkdir -p "$W/elsewhere"; ln -s "$W/elsewhere" "$SD"; B0=$(snapb)
OUT=$(sb restart --write 2>&1); rc=$?; OUT2=$(sb flip new 2>&1); rc2=$?
[ $rc = 1 ] && [ $rc2 = 1 ] && printf '%s\n' "$OUT" | grep -qx "error: aos9-switch: $SD is a link or not a folder: not used" && printf '%s\n' "$OUT2" | grep -q '^error: aos9-switch: flip new failed; everything is back as it was' \
  && [ -z "$(ls -A "$W/elsewhere")" ] && [ "$(snapb)" = "$B0" ] && ok "5.1 TMP/aos9-switch a link: restart --write -> 1, flip -> 1 (all put back); nothing written through the link" || no "5.1 link" "$rc $rc2: $OUT | $OUT2"
fresh; B0=$(snapb)
OUT=$(AOS9_SWITCH_FAIL_AT=2 sb flip new 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: flip new failed; everything is back as it was' && [ "$(snapb | grep -v "^$SD ")" = "$(printf '%s\n' "$B0")" ] \
  && [ "$(cat "$OS/switch-20261214-143459.log")" = 'old log' ] && ok "5.2 the 2nd move fails: flip -> 1, the old file moved first put back, persist/company/switch as it was" || no "5.2 put back" "rc=$rc: $OUT"
fresh; chmod 755 "$T"; mkdir -m 755 "$SD"; sb restart --write > /dev/null 2>&1
[ "$(stat -c %a "$SD")" = 700 ] && ok "5.3 a TMP/aos9-switch there with mode 755: made 700" || no "5.3 mode" "$(stat -c %a "$SD")"
OUT=$(sb --tmp rel restart 2>&1); rc=$?
[ $rc = 2 ] && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: rel: the root, run, repo, cwd and tmp must be absolute paths' && ok "5.4 --tmp rel -> 2 (absolute paths only)" || no "5.4 relative" "rc=$rc: $OUT"

echo; echo "# 6. across file systems (TMP on another one than the root, as /tmp on tmpfs and ~/aos9 on disk)"
for c in /dev/shm "${XDG_RUNTIME_DIR:-}"; do
  [ -n "$c" ] && [ -d "$c" ] && [ -w "$c" ] && [ "$(stat -c %d "$c")" != "$(stat -c %d "$W")" ] || continue
  XT=$(mktemp -d "$c/aos9test-swt-XXXX") && break
done
if [ -n "$XT" ]; then
  fresh; AOS9_TMP=$XT; export AOS9_TMP; SD=$XT/aos9-switch; swb restart
  [ "$rc" = 0 ] && oldok && [ ! -e "$B/persist" ] && [ "$(stat -c %d "$SD")" != "$(stat -c %d "$B")" ] && ok "6.1 TMP on another file system ($XT): the switch -> 0, the old files moved there whole, the empty folders taken away" || no "6.1 across" "rc=$rc: $(cat "$L")"
  fresh; rm -rf -- "$SD"; B0=$(snapb | grep -v "^$T"); OUT=$(AOS9_SWITCH_FAIL_AT=2 sb flip new 2>&1); rc=$?
  [ $rc = 1 ] && [ "$(cat "$OS/switch-20261214-143459.log")" = 'old log' ] && [ "$(snapb | grep -v "^$T")" = "$B0" ] && ok "6.2 ... a failure half way: the one moved across put back" || no "6.2 across back" "rc=$rc: $OUT"
else no "6.1 across" "no writable folder on another file system than $W (tried /dev/shm, XDG_RUNTIME_DIR): not tested"; fi

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
