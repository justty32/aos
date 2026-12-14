#!/bin/bash
# test-down.sh: checks that aos9-down lists what is left of a kernel by AOS_PROC_SELF too (an eca whose kernel was killed with kill -9 has no K in its command line), and finds K in a command line as a whole path (RUN/k1 not in RUN/k10) -- on a fake run folder and stand-in processes (sleep), no kernel, no model.
# usage: proto9/install/test-down.sh     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/down-<time>-XXXX/ (left in place)
# Prints PASS/FAIL per item and "TOTAL: N PASS, M FAIL"; exit 0 when nothing failed.
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_SESSION_ID CLAUDE_CODE_BRIDGE_SESSION_ID CLAUDE_CODE_CHILD_SESSION CLAUDE_PID CLAUDECODE      # a live Claude Code session's own names (its inbox socket; experiments/agent-1207/tests/nocli.sh NOCLI_SESSION_ENV): never carried into a test
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/down-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2
echo "scratch: $W"
PASS=0; FAIL=0; PIDS=
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
cleanup() { for p in $PIDS; do kill "$p" 2>/dev/null; done; wait 2>/dev/null; }
trap cleanup EXIT
has() { case " $1 " in *" $2 "*) return 0;; esac; return 1; }     # has LIST PID: PID is a word of LIST

# a fake AOS_HOME (its aos says nothing: every kernel is down) and a run folder with kernel main and main2
H=$W/home RUN=$W/run; K=$RUN/main
mkdir -p "$H/bin" "$K/kernel/procs/eca" "${K}2/kernel/procs/x" "$W/tmux" || exit 2
printf '#!/bin/sh\nexit 1\n' > "$H/bin/aos"; chmod +x "$H/bin/aos"
export AOS_HOME=$H AOS9_RUN=$RUN TMUX_TMPDIR=$W/tmux; unset TMUX
start() { "$@" & PIDS="$PIDS $!"; }
start env AOS_PROC_SELF="$K/kernel/procs/eca" sleep 300; ORPH=$!                  # the eca left by a killed kernel: no K in argv
start env AOS_PROC_SELF="$K/kernel/procs/eca/kernel/procs/sub" sleep 300; SUB=$!  # one deeper (its subagent)
start env AOS_PROC_SELF="$K/kernel/procs/eca" bash -c 'exec -a "sleep-$0" sleep 300' "$K"; BOTH=$!  # K in argv too (argv0): first line only
start env AOS_PROC_SELF="${K}2/kernel/procs/x" sleep 300; OTHER=$!                # kernel main2: not main's
start env AOS_PROC_SELF="$W/elsewhere" sleep 300; ELSE=$!                         # not under the run folder
# kernels k1 and k10 (one name the start of the other): each with a proc that has its own root in argv
K1=$RUN/k1; mkdir -p "$K1/kernel/procs/a" "${K1}0/kernel/procs/b" || exit 2
start env AOS_PROC_SELF="$K1/kernel/procs/a" bash -c 'exec -a "sleep-$0" sleep 300' "$K1/kernel/procs/a"; ONE=$!
start env AOS_PROC_SELF="${K1}0/kernel/procs/b" bash -c 'exec -a "sleep-$0" sleep 300' "--root=${K1}0"; TEN=$!
for _ in $(seq 50); do [ "$(tr '\0' '\n' < "/proc/$ELSE/environ" 2>/dev/null | grep -c AOS_PROC_SELF)" = 1 ] && break; sleep 0.1; done

echo "# aos9-down with procs of a kernel that is gone"
OUT=$("$HERE/aos9-down" 2>&1); rc=$?
L1=$(printf '%s\n' "$OUT" | grep "still running with $K in their command line" | sed 's/.*: //')
L2=$(printf '%s\n' "$OUT" | grep "still running with AOS_PROC_SELF under $K," | sed 's/.*: //')
[ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q "^aos9-down: kernel main is down already" && ok "1 aos9-down -> 1, kernel main down already" || no "1 rc / down already" "rc=$rc: $OUT"
has "$L2" "$ORPH" && has "$L2" "$SUB" && ok "2 the procs with AOS_PROC_SELF at or under main (no K in argv) are listed" || no "2 orphans listed" "$OUT"
has "$L1" "$BOTH" && ! has "$L2" "$BOTH" && ok "3 one with K in argv too: on the command-line line only, not twice" || no "3 listed once" "$OUT"
! has "$L2" "$OTHER" && ! has "$L2" "$ELSE" && printf '%s\n' "$OUT" | grep "still running with AOS_PROC_SELF under ${K}2," | grep -qw "$OTHER" \
  && ok "4 main2's proc only on main2's line; one elsewhere on none" || no "4 others" "$OUT"
[ "$(printf '%s\n' "$OUT" | grep -c "AOS_PROC_SELF under $K,")" = 1 ] && ok "5 one line for main" || no "5 one line" "$OUT"
C1=$(printf '%s\n' "$OUT" | grep "still running with $K1 in their command line" | sed 's/.*: //')
C10=$(printf '%s\n' "$OUT" | grep "still running with ${K1}0 in their command line" | sed 's/.*: //')
has "$C1" "$ONE" && ! has "$C1" "$TEN" && ok "5b k1's command-line line: its own proc, not k10's (RUN/k1 is not found in RUN/k10)" || no "5b k1 not k10" "$OUT"
has "$C10" "$TEN" && ! has "$C10" "$ONE" && ok "5c k10's command-line line: its own proc (--root=K), not k1's" || no "5c k10" "$OUT"

echo "# aos9-down run from a shell that carries AOS_PROC_SELF under main (as from an eca's tool)"
OUT=$(env AOS_PROC_SELF="$K/kernel/procs/eca" bash -c '"$0"; echo "rc=$?"' "$HERE/aos9-down" 2>&1)
L2=$(printf '%s\n' "$OUT" | grep "AOS_PROC_SELF under $K," | sed 's/.*: //')
[ "$(echo $L2 | tr ' ' '\n' | sort -n | tr '\n' ' ')" = "$(printf '%s\n' "$ORPH" "$SUB" | sort -n | tr '\n' ' ')" ] \
  && ok "6 lists the same two, not itself nor the shell that started it" || no "6 not itself" "$OUT"

echo "# after the leftovers are gone"
for p in $PIDS; do kill "$p" 2>/dev/null; done; wait 2>/dev/null; PIDS=
OUT=$("$HERE/aos9-down" 2>&1); rc=$?
[ $rc = 0 ] && ! printf '%s\n' "$OUT" | grep -q error && ok "7 aos9-down -> 0, no error line" || no "7 clean" "rc=$rc: $OUT"

echo; echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
