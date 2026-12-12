#!/bin/bash
# run-webchat.sh: one-shot check of the webchat side of the agent-1207 prototype (line p9-wca-1210: webchat interface 0.1.0, ./webchat, against tests/fake-page; never a real page, never a real model) -- section 35 the webchat proc's core, and the sections the later steps add (every tests/35-*.sh to 49-*.sh there is, in order). Prints PASS/FAIL per item and a total. The shared functions are tests/lib.sh's; each section is tests/<NN>-<name>.sh, sourced in order (they share their state). usage: ./run-webchat.sh > out.txt 2>&1   (scratch: $RUN_WEBCHAT_SCRATCH, default ~/.aos/scratch/agent-1207-webchat; keep it short: a .sock path is at most 107 bytes)
H0=$0; [ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }   # called through a link: the file it leads to (the only outside command before the guard)
case $H0 in */*) cd "${H0%/*}" || exit 2;; esac     # no dirname: the guard below must speak even when PATH has none
. tests/nocli.sh; nocli_path run-webchat.sh || exit 2      # no claude, codex or pi on PATH
[ -n "$RUN_WC_CAPPED" ] || RUN_WC_CAPPED=1 exec timeout -k 10 600 "$PWD/${H0##*/}" "$@"   # the whole run is capped at 600 s
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
[ -z "$(env | grep '^AOS_')" ] || { echo "run-webchat.sh: AOS_ variables left" >&2; exit 2; }
export PYTHONDONTWRITEBYTECODE=1
umask 022
ME=$PWD; T0=$(date +%s)
SCR=${RUN_WEBCHAT_SCRATCH:-$HOME/.aos/scratch/agent-1207-webchat}; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/wc-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2     # new and empty; left in place on purpose
nocli_scratch run-webchat.sh "$W" || { rmdir "$W"; exit 2; }
AOSD=$(cd "$ME/../../aos" && pwd); export PATH=$AOSD:$PATH      # the aos command (proto9/aos); rq = aos req, ex = aos exec, errors merged into stdout
mkdir -p "$W/bin"
printf '#!/bin/sh\nexec "%s" req "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/rq"
printf '#!/bin/sh\nexec "%s" exec "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/ex"
chmod +x "$W/bin/rq" "$W/bin/ex"; C=$W/bin/rq; CX=$W/bin/ex
echo "scratch: $W"
K=$W/K; BG=()
cleanup() { for p in "${BG[@]}"; do kill "$p" 2>/dev/null; done; wait 2>/dev/null; }
trap cleanup EXIT
trap 'echo "run-webchat.sh: stopped by a signal (the 600 s cap?)"; exit 124' TERM

PASS=0; FAIL=0
. "$ME/tests/lib.sh"

"$ME/kernel" "$K" > "$W/kernel.log" 2>&1 & KP=$!; BG+=("$KP")
waitfor '[ -S "$K/.sock" ]' || { echo "kernel did not come up"; exit 1; }

# wcsrc DIR CONF-JSON: a source folder of a webchat proc (its .exec links to ./webchat)
wcsrc() { mkdir -p "$1/webchat"; ln -sfn "$ME/webchat" "$1/.exec"; printf '%s\n' "$2" > "$1/webchat/conf.json"; }
# wcup SRC: kernel exec SRC -> $WC (its root), waits for its .sock and port file
wcup() { x "$C" "$K" kernel exec "$1"; WC=$K/kernel/procs/$(printf '%s\n' "$OUT" | tail -1); waitfor '[ -S "$WC/.sock" ] && [ -s "$WC/webchat/port" ]' 200; }
# wcstart ID: kernel start ID (a stopped one) -> waits for its .sock again
wcstart() { x "$C" "$K" kernel start "$1"; waitfor '[ -S "$WC/.sock" ] && [ -s "$WC/webchat/port" ]' 200; }
# wcstop: ctl stop $WC and wait until its state is gone
wcstop() { "$C" "$WC" ctl stop > /dev/null 2>&1; waitfor '[ ! -e "$WC/state" ]' 200; }
# fpup NAME [ARGS]: a fake page for $WC (log $W/NAME.log, mode file $W/NAME.mode) -> FP (its pid)
fpup() { local n=$1; shift; : > "$W/$n.log"; echo echo > "$W/$n.mode"; python3 -I "$ME/tests/fake-page" --port-file "$WC/webchat/port" --mode-file "$W/$n.mode" --log "$W/$n.log" "$@" > "$W/$n.out" 2>&1 & FP=$!; BG+=("$FP"); }
st1() { "$C" "$WC" webchat status 2>/dev/null | head -1; }
nconv() { "$C" "$WC" webchat ls 2>/dev/null | grep -c .; }

for f in "$ME"/tests/3[5-9]-*.sh "$ME"/tests/4[0-9]-*.sh; do [ -e "$f" ] && . "$f"; done      # sections 35 on, in order (run.sh has 1-34)

echo; echo "# end: stop everything, nothing left"
kill "$KP"; waitfor '! kill -0 $KP 2>/dev/null' 200
c "end.1 the kernel ended on SIGTERM; its procs with it" waitfor '[ -z "$(procof "$K/kernel/procs/.*")" ]' 200
cleanup; sleep 0.3
LEFT=$(pgrep -af "$W|$ME/" | grep -v -e "^$$ " -e 'run-webchat\.sh' -e pgrep)
c "end.2 no process left behind" [ -z "$LEFT" ]
[ -n "$LEFT" ] && printf '     left: %s\n' "$LEFT"
BUGS=$(find "$W" -name '*log' -type f -exec grep -h ': BUG \|^Traceback' {} + 2>/dev/null)
c "end.3 no handler raised an exception (a BUG line in a log)" [ -z "$BUGS" ]
[ -n "$BUGS" ] && printf '     %s\n' "$BUGS"

echo
echo "TOTAL: $PASS PASS, $FAIL FAIL ($(( $(date +%s) - T0 )) s; scratch $W)"
[ "$FAIL" = 0 ]
