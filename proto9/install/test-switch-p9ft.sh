#!/bin/bash
# test-switch-p9ft.sh: checks that aos9-switch (restart, back) takes the p9ft mounts of a kernel's root away before aos9-down and mounts them again once the kernels are up -- on a scratch aos9 root (never ~/aos9) with stand-in homes and a stand-in p9ft / p9ft.sh (two processes a mount, up / down made to fail at will; no FUSE, no kernel, no model): said before --go (not refused), --dry-run does nothing, other leftovers still refused, a mount that cannot be taken away (nothing stopped, the others mounted again), aos9-down failing (the line to mount it later), flip failing (mounted again on the old version), a mount that cannot be put back (exit 1, switched all the same), its env never shown.
# usage: proto9/install/test-switch-p9ft.sh > out.txt 2>&1     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/swp-<time>-XXXX/ (left in place)
# Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL"; exit 0 when nothing failed.
case $0 in */*) H0=$0;; *) H0=./$0;; esac
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test-switch-p9ft.sh || exit 2   # no real claude, codex or pi on PATH
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 600 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
unset AOS9_ROOT AOS9_RUN AOS9_REPO AOS9_CWD AOS9_TMP AOS9_SWITCH_FAIL_AT P9FT_MNT TMUX
export LC_ALL=C
umask 022
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}
case $(realpath -m -- "$SCR")/ in "$(realpath -m "$HOME/aos9")"/*) echo "refused: the scratch folder $SCR is in the live ~/aos9"; exit 2;; esac
mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/swp-$(date +%m%d-%H%M%S)-XXXX") || exit 2
echo "scratch: $W"
B=$W/b; RB=$B/run; SB=$W/tb/aos9-switch; FP=$W/p9; M=$W/mnt; CALLS=$W/calls
mkdir -p "$RB/main/kernel/procs/x" "$RB/alt/kernel" "$B/conf" "$SB" "$FP" "$M" "$W/elsewhere" "$W/lone" || exit 2
: > "$B/conf/main.env"; echo 0 > "$B/down-rc"; : > "$CALLS"
export AOS9_ROOT=$B AOS9_RUN=$RB AOS9_CWD=$W AOS9_TMP=$W/tb
SW=$HERE/aos9-switch
D=$(date +%Y%m%d)
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
waitfor() { local i=0; while [ $i -lt "$2" ]; do eval "$1" && return 0; sleep 0.1; i=$((i+1)); done; return 1; }
cleanup() { local p; for p in $(pgrep -f -- "$W/"); do kill "$p" 2>/dev/null; done; wait 2>/dev/null; }
trap cleanup EXIT

# stub NAME DAY COMMIT: a stand-in home of this layout; its aos9-down exits with B/down-rc; aos9-up, aos9-down leave a
# line in CALLS; its aos answers nothing (no member listed: none NOT RUNNING)
stub() {
  rm -rf "${B:?}/$1"; mkdir -p "$B/$1/bin" "$B/$1/doc"
  printf 'commit %s\ndirty no\ninstalled %s-%s-%sT10:00:00+08:00\n' "$3" "${2:0:4}" "${2:4:2}" "${2:6:2}" > "$B/$1/doc/installed-from"
  printf '#!/bin/sh\n# layout: conf (stand-in)\nh=$(cd "$(dirname "$0")/.." && pwd -P); echo "up ${h##*/}" >> %s\n' "$CALLS" > "$B/$1/bin/aos9-up"
  printf '#!/bin/sh\nh=$(cd "$(dirname "$0")/.." && pwd -P); echo "down ${h##*/}" >> %s; exit "$(cat %s/down-rc)"\n' "$CALLS" "$B" > "$B/$1/bin/aos9-down"
  printf '#!/bin/sh\nexit 0\n' > "$B/$1/bin/aos"; cp "$B/$1/bin/aos" "$B/$1/bin/kernel"; chmod 755 "$B/$1/bin/"*
}
stub home-20261201 20261201 c-old; ln -s home-20261201 "$B/home"; stub home-new "$D" c-new1
commit() { sed -n 's/^commit //p' "$B/home/doc/installed-from"; }

# the stand-in p9ft: two processes (it and a watchdog that ends with it), until SIGTERM; its p9ft.sh: up starts it in
# the background (pid in MNT.pid) or fails when FP/up-rc-<name of the mount point> says 1, down ends it or fails
# likewise (FP/down-rc-<name>); each up and down leaves a line in CALLS
cat > "$FP/p9ft" <<'EOF'
#!/usr/bin/env python3
import os, signal, time
signal.signal(signal.SIGTERM, lambda *_: os._exit(0))
p0 = os.getpid()
if os.fork() == 0:
    while os.getppid() == p0:
        time.sleep(0.05)
    os._exit(0)
while True:
    time.sleep(60)
EOF
cat > "$FP/p9ft.sh" <<EOF
#!/bin/bash
D=\$(cd "\$(dirname "\$0")" && pwd); MNT=\${P9FT_MNT:?}; n=\${MNT##*/}
rcof() { cat "\$D/\$1-rc-\$n" 2>/dev/null || echo 0; }
case \$1 in
up) shift; echo "p9ft-up \$MNT \$*" >> $CALLS
  [ "\$(rcof up)" = 0 ] || { echo "error: did not mount: (stand-in) made to fail"; exit 1; }
  nohup "\$D/p9ft" "\$@" "\$MNT" > /dev/null 2>&1 < /dev/null & echo \$! > "\$MNT.pid"; echo "mounted on \$MNT (pid \$!; stand-in)";;
down) echo "p9ft-down \$MNT" >> $CALLS
  [ "\$(rcof down)" = 0 ] || { echo "error: \$MNT is still mounted; run: fusermount3 -u -z \$MNT"; exit 1; }
  p=\$(cat "\$MNT.pid" 2>/dev/null) && kill "\$p" 2>/dev/null; rm -f "\$MNT.pid"; echo "unmounted \$MNT";;
esac
EOF
chmod 755 "$FP/p9ft" "$FP/p9ft.sh"; cp "$FP/p9ft" "$W/lone/p9ft"
# mnt NAME ROOT: mount (stand-in) NAME on M/NAME with --root ROOT --view tree; waits for its two processes
mnt() { P9FT_MNT=$M/$1 "$FP/p9ft.sh" up --root "$2" --view tree > /dev/null; waitfor "[ \"\$(pids $1 | wc -w)\" = 2 ]" 50; }
pids() { pgrep -f -- " $M/$1\$" | sort -n | tr '\n' ' '; }    # the processes of the stand-in mount M/NAME
cmd() { tr '\0' ' ' < "/proc/$(pids "$1" | cut -d' ' -f1)/cmdline"; }
sb() { "$SW" "$@"; }
# swb STEP ARGS: write the switch script and run it here, not detached (sets S, L, rc)
swb() { S=$(sb "$@" --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log; [ -n "$S" ] && bash "$S" > "$L" 2>&1 < /dev/null; rc=$?; }
calls() { tr '\n' ';' < "$CALLS"; }
UP="--root $RB/main --view tree"; UPD="--root $RB/main/kernel/procs/x --view tree"
again() { echo "P9FT_MNT=$M/$1 $FP/p9ft.sh up --root $2 --view tree"; }

echo "# 1. said before the switch, not refused; --dry-run does nothing"
SECRET_P9_TEST=s3cr3t-value-1214 mnt agents "$RB/main"; mnt deep "$RB/main/kernel/procs/x"; mnt other "$W/elsewhere"
PA=$(pids agents); PD=$(pids deep); PO=$(pids other); CA=$(cmd agents); CD=$(cmd deep)
[ "$CA" = "python3 $FP/p9ft --root $RB/main --view tree $M/agents " ] && [ "$(echo $PA | wc -w)" = 2 ] && ok "1.0 the stand-in looks like the real one: python3 <dir>/p9ft --root K --view tree <mount point>, two processes" || no "1.0 stand-in" "$CA | $PA"
: > "$CALLS"; OUT=$(sb restart --write 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qxF "aos9-switch: p9ft mount $M/agents (pid ${PA% }; --root $RB/main): the switch script unmounts it before aos9-down and mounts it again once the kernels are up, with: $(again agents "$RB/main")" \
  && printf '%s\n' "$OUT" | grep -qF "aos9-switch: p9ft mount $M/deep (pid ${PD% }; --root $RB/main/kernel/procs/x)" && ! printf '%s\n' "$OUT" | grep -q "$M/other" \
  && ok "1.1 restart --write -> 0: a line each for the mounts of run/main and of a proc under it (pids, --root, the line that mounts it again); one of a root elsewhere not said" || no "1.1 said" "rc=$rc: $OUT"
! printf '%s\n' "$OUT" | grep -q 'warning: these are no kernel' && ok "1.2 ... not in the list of what aos9-down would leave running" || no "1.2 listed" "$OUT"
rm -f "$SB"/*; OUT=$(sb --dry-run restart --go 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qF "aos9-switch: p9ft mount $M/agents (pid" && printf '%s\n' "$OUT" | grep -qF "with: $(again deep "$RB/main/kernel/procs/x")" && [ -z "$(cat "$CALLS")" ] \
  && [ "$(pids agents)" = "$PA" ] && [ "$(pids deep)" = "$PD" ] && [ -z "$(ls -A "$SB")" ] && ok "1.3 --dry-run restart --go -> 0: says which it would unmount and the lines to mount them again; nothing written, nothing unmounted" || no "1.3 dry-run" "rc=$rc: $(calls) | $OUT"
OUT=$(sb restart 2>&1); rc=$?
[ $rc = 0 ] && printf '%s\n' "$OUT" | grep -qF "aos9-switch: p9ft mount $M/agents (pid" && printf '%s\n' "$OUT" | grep -q '^P9=$("$P9H" down "$AOS9_RUN" ' && printf '%s\n' "$OUT" | grep -qx "P9H=$HERE/aos9-switch-p9ft .*" && [ -z "$(cat "$CALLS")" ] && [ -z "$(ls -A "$SB")" ] \
  && ok "1.4 restart (print only) -> 0: said; the script printed calls aos9-switch-p9ft down before aos9-down; nothing done" || no "1.4 print" "rc=$rc: $OUT"
python3 "$W/lone/p9ft" --root "$RB/alt" --view tree "$M/lone" & LP=$!
waitfor '[ -n "$(pids lone)" ]' 50
OUT=$(sb restart --go 2>&1); rc=$?
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^aos9-switch:   pid $LP: python3 $W/lone/p9ft " && printf '%s\n' "$OUT" | grep -q '^error: aos9-switch: restart --go refused: stop the processes above first' \
  && printf '%s\n' "$OUT" | grep -qF "aos9-switch: p9ft mount $M/agents (pid" && ! printf '%s\n' "$OUT" | grep -q "^aos9-switch:   pid ${PA%% *}:" && [ -z "$(cat "$CALLS")" ] && [ "$(pids agents)" = "$PA" ] \
  && ok "1.5 a p9ft with no p9ft.sh beside it (and any other leftover) is still refused (--go -> 1, listed); the mounts said, not listed; nothing stopped" || no "1.5 lone" "rc=$rc: $OUT"
kill "$LP" 2>/dev/null; wait "$LP" 2>/dev/null; waitfor '[ -z "$(pids lone)" ]' 50

echo; echo "# 2. restart --go: unmounted before aos9-down, mounted again as they were once the kernels are up"
: > "$CALLS"; OUT=$(sb restart --go 2>&1); rc=$?
L=$(printf '%s\n' "$OUT" | sed -n 's/^aos9-switch: started .*; its output: //p')
waitfor '[ -n "$L" ] && grep -q "^== done" "$L"' 300
[ $rc = 0 ] && grep -q '^== done' "$L" && [ "$(readlink "$B/home")" = "home-$D" ] && [ "$(commit)" = c-new1 ] && ! grep -q '^error' "$L" \
  && [ "$(calls)" = "p9ft-down $M/agents;p9ft-down $M/deep;down home-20261201;up home-$D;p9ft-up $M/agents $UP;p9ft-up $M/deep $UPD;" ] \
  && ok "2.1 restart --go -> 0 (not refused): p9ft.sh down of each, aos9-down, flip, aos9-up, then p9ft.sh up of each with its options; switched, no error" || no "2.1 go" "rc=$rc: $(calls) | $OUT | $(cat "$L" 2>&1)"
waitfor '[ "$(pids agents | wc -w)" = 2 ] && [ "$(pids deep | wc -w)" = 2 ]' 50
[ "$(cmd agents)" = "$CA" ] && [ "$(cmd deep)" = "$CD" ] && [ "$(pids agents)" != "$PA" ] && [ "$(pids other)" = "$PO" ] && ! kill -0 ${PA%% *} 2>/dev/null \
  && ok "2.2 ... each mounted again with the same command line (the same folder's p9ft), new pids; the old ones ended; the one of a root elsewhere left alone" || no "2.2 again" "$(cmd agents) | $(pids agents) | $(pids other)"
grep -qxF "aos9-switch: unmounted the p9ft mount $M/agents (it was pid ${PA% }); mounted again once the kernels are up with: $(again agents "$RB/main")" "$L" \
  && grep -q "^aos9-switch: mounted the p9ft mount $M/deep again (mounted on $M/deep (pid" "$L" && ok "2.3 ... the log says each unmounted (with the line to mount it again) and each mounted again" || no "2.3 log" "$(cat "$L")"
! grep -rq s3cr3t-value "$SB" && ! printf '%s\n' "$OUT" | grep -q s3cr3t-value && ok "2.4 the env of a mounted p9ft is never written (the switch scripts, their logs, what aos9-switch said)" || no "2.4 env" "$(grep -rl s3cr3t-value "$SB")"

echo; echo "# 3. a mount that cannot be taken away: nothing stopped, the ones taken away mounted again"
stub home-new "$D" c-new2; echo 1 > "$FP/down-rc-deep"; : > "$CALLS"; PD=$(pids deep)
swb restart
[ "$rc" = 1 ] && grep -qxF "error: aos9-switch: cannot unmount the p9ft mount $M/deep (p9ft.sh down exit 1: error: $M/deep is still mounted; run: fusermount3 -u -z $M/deep): nothing stopped, nothing switched; unmount it yourself (P9FT_MNT=$M/deep $FP/p9ft.sh down, or fusermount3 -u -z $M/deep), then run the switch again: $SW --root $B --run $RB --tmp $W/tb restart --go" "$L" \
  && grep -qx '== stopped before aos9-down: nothing stopped, not switched' "$L" && ok "3.1 p9ft.sh down fails -> the script exits 1: one error line (which, how to unmount it yourself, the line to switch again)" || no "3.1 down fails" "rc=$rc: $(cat "$L")"
[ "$(calls)" = "p9ft-down $M/agents;p9ft-down $M/deep;p9ft-up $M/agents $UP;" ] && [ "$(commit)" = c-new1 ] && [ -d "$B/home-new" ] && grep -q "^aos9-switch: the switch stopped before aos9-down: mounted the p9ft mount $M/agents again" "$L" \
  && waitfor '[ "$(pids agents | wc -w)" = 2 ]' 50 && [ "$(pids deep)" = "$PD" ] && ok "3.2 ... no aos9-down, nothing switched; the one already taken away mounted again, the other left as it was" || no "3.2 nothing stopped" "$(calls) | $(cat "$L")"
rm -f "$FP/down-rc-deep"

echo; echo "# 4. aos9-down does not stop everything: nothing started again, the line to mount each later"
echo 1 > "$B/down-rc"; : > "$CALLS"; swb restart; echo 0 > "$B/down-rc"
[ "$rc" = 1 ] && grep -qx '== stopped, not switched' "$L" && [ "$(calls)" = "p9ft-down $M/agents;p9ft-down $M/deep;down home-$D;" ] \
  && grep -qxF "aos9-switch: the p9ft mount $M/agents is not mounted again (no kernel was started again); once they are up, mount it yourself: $(again agents "$RB/main")" "$L" \
  && [ -z "$(pids agents)" ] && [ -z "$(pids deep)" ] && ok "4.1 aos9-down -> 1: stopped, not switched; neither mounted again; a line each with the command to mount it later" || no "4.1 down left" "rc=$rc: $(calls) | $(cat "$L")"
bash -c "$(sed -n 's/^aos9-switch: the p9ft mount .* mount it yourself: //p' "$L" | head -n 1)" > /dev/null && waitfor '[ "$(cmd agents)" = "$CA" ]' 50 \
  && ok "4.2 ... the line printed, pasted as it is, mounts it again as it was" || no "4.2 paste" "$(cmd agents)"
mnt deep "$RB/main/kernel/procs/x"

echo; echo "# 5. flip fails: the version there was started again, the mounts mounted again"
: > "$CALLS"; S=$(sb restart --write 2>&1 | sed -n 's/^aos9-switch: wrote \(.*\) (from .*$/\1/p'); L=${S%.sh}.log
AOS9_SWITCH_FAIL_AT=1 bash "$S" > "$L" 2>&1 < /dev/null; rc=$?
[ "$rc" = 1 ] && grep -q '^error: not switched (all put back as it was); starting again the version there was' "$L" && [ "$(commit)" = c-new1 ] \
  && [ "$(calls)" = "p9ft-down $M/agents;p9ft-down $M/deep;down home-$D;up home-$D;p9ft-up $M/agents $UP;p9ft-up $M/deep $UPD;" ] && waitfor '[ "$(cmd agents)" = "$CA" ] && [ "$(cmd deep)" = "$CD" ]' 50 \
  && ok "5.1 flip fails (made to): the old version up again, both mounted again after it; exit 1" || no "5.1 flip fails" "rc=$rc: $(calls) | $(cat "$L")"

echo; echo "# 6. a mount that cannot be put back: an error line with the line to mount it, exit 1, switched all the same"
echo 1 > "$FP/up-rc-agents"; : > "$CALLS"; swb restart; rm -f "$FP/up-rc-agents"
[ "$rc" = 1 ] && [ "$(commit)" = c-new2 ] && grep -qxF "error: aos9-switch: cannot mount the p9ft mount $M/agents again (error: did not mount: (stand-in) made to fail); mount it yourself: $(again agents "$RB/main")" "$L" \
  && grep -q '^== done' "$L" && waitfor '[ "$(cmd deep)" = "$CD" ]' 50 && [ -z "$(pids agents)" ] \
  && ok "6.1 p9ft.sh up fails for one: an error line with the line to mount it; the other mounted again; switched (c-new2); the script exits 1" || no "6.1 up fails" "rc=$rc: $(calls) | $(cat "$L")"
mnt agents "$RB/main"

echo; echo "# 7. back does the same; with no mount nothing is said"
: > "$CALLS"; swb back --no-templates
[ "$rc" = 0 ] && [ "$(commit)" = c-new1 ] && [ "$(calls)" = "p9ft-down $M/agents;p9ft-down $M/deep;down home-$D;up home-$D;p9ft-up $M/agents $UP;p9ft-up $M/deep $UPD;" ] \
  && waitfor '[ "$(cmd agents)" = "$CA" ] && [ "$(cmd deep)" = "$CD" ]' 50 && ok "7.1 back -> 0: unmounted before aos9-down, mounted again after aos9-up" || no "7.1 back" "rc=$rc: $(calls) | $(cat "$L")"
P9FT_MNT=$M/agents "$FP/p9ft.sh" down > /dev/null; P9FT_MNT=$M/deep "$FP/p9ft.sh" down > /dev/null; waitfor '[ -z "$(pids agents)$(pids deep)" ]' 50
: > "$CALLS"; stub home-new "$D" c-new3; OUT=$(sb restart --write 2>&1); swb restart
[ "$rc" = 0 ] && [ "$(commit)" = c-new3 ] && [ "$(calls)" = "down home-$D;up home-$D;" ] && ! grep -q p9ft "$L" && ! printf '%s\n' "$OUT" | grep -q 'p9ft mount' \
  && ok "7.2 no mount: nothing said, the log has no p9ft line; switched as before" || no "7.2 none" "rc=$rc: $(calls) | $(cat "$L")"
[ "$(pids other)" = "$PO" ] && ok "7.3 the mount of a root elsewhere ran all along, never touched" || no "7.3 other" "$(pids other)"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
