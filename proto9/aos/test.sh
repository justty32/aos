#!/bin/bash
# test.sh: checks of the aos command (A/): the header, the shared functions and the total; each group is tests/NN-<name>.sh, sourced in order (they share state). usage: bash proto9/aos/test.sh   (no kernel needed)
A=$(cd "$(dirname "$0")" && pwd)
exec < /dev/null     # no test reads the terminal
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_SESSION_ID CLAUDE_CODE_BRIDGE_SESSION_ID CLAUDE_CODE_CHILD_SESSION CLAUDE_PID CLAUDECODE      # a live Claude Code session's own names (its inbox socket; experiments/agent-1207/tests/nocli.sh NOCLI_SESSION_ENV): never carried into a test
export PYTHONDONTWRITEBYTECODE=1
umask 022
PATH=$A:$PATH
BASE=$HOME/.aos/scratch/aos-test
mkdir -p "$BASE" || exit 2
T=$(mktemp -d "$BASE/run-$(date +%m%d-%H%M%S)-XXXX") || exit 2
CNT=$T/cnt; export CNT
PASS=0; FAIL=0; N=0; PIDS=()
cleanup() { local p; for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null; done; }
trap cleanup EXIT

# want DESC CONDITION: CONDITION is evaluated (it may look at OUT, ERR, RC); numbered A.1, A.2, ...
want() { N=$((N+1)); if eval "$2"; then PASS=$((PASS+1)); echo "PASS A.$N $1"
  else FAIL=$((FAIL+1)); echo "FAIL A.$N $1"; printf '     rc=%s out=%s err=%s\n' "$RC" "$(printf %s "$OUT" | head -c 300 | tr '\n' '|')" "$(printf %s "$ERR" | head -c 300 | tr '\n' '|')"; fi; }
# run CMD...: stdout to OUT, stderr to ERR, exit code to RC; stdin = $IN (default empty); capped at 20 s
run() { printf '%s' "${IN-}" > "$T/in"; OUT=$(timeout -k 2 20 "$@" < "$T/in" 2> "$T/err"); RC=$?; ERR=$(< "$T/err"); }
mkd() { rm -rf "$T/$1"; mkdir -p "$T/$1"; D=$T/$1; : > "$CNT"; }       # a fresh folder $T/NAME (also in $D) and an empty counter
# mt FILE: a metatable that says what it got ("MT <its path> OP=.. OBJ=.. ARGV=[a][b]") and counts itself in $CNT
mt() { mkdir -p "$(dirname "$1")"; cat > "$1" <<'SH'
#!/bin/sh
printf 'MT %s OP=%s OBJ=%s ARGV=' "$0" "$AOS_OP" "$AOS_OBJ"; for a in "$@"; do printf '[%s]' "$a"; done; echo
echo x >> "$CNT"
SH
  chmod +x "$1"; }
cnt() { [ -f "$CNT" ] && wc -l < "$CNT" || echo 0; }
# startsock PATH:MODE...: a test .sock server (tests/sockfix.py), stopped at exit
startsock() { local a p; python3 "$A/tests/sockfix.py" "$@" & PIDS+=($!); for a in "$@"; do p=${a%:*}
  waitsock "$p" || echo "no socket at $p" >&2; done; }
waitsock() { local i; for i in $(seq 100); do [ -S "$1" ] && return 0; sleep 0.05; done; return 1; }

for f in "$A"/tests/[0-9][0-9]-*.sh; do . "$f"; done
SH=$(bash "$A/tests/shell.sh" 2>&1); echo "$SH" | grep -v '^TOTAL:'
sp=$(sed -n 's/^TOTAL: \([0-9]*\) PASS, \([0-9]*\) FAIL.*/\1/p' <<<"$SH"); sf=$(sed -n 's/^TOTAL: \([0-9]*\) PASS, \([0-9]*\) FAIL.*/\2/p' <<<"$SH")
PASS=$((PASS+${sp:-0})); FAIL=$((FAIL+${sf:-1}))     # shell.sh has its own numbering (S.n) and its own total
echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
