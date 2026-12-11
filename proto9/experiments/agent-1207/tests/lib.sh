# tests/lib.sh: the shared functions of run.sh (sourced by it before the sections): ok, no, x, iserr, t, xt, c, waitfor and the small lookups (lines, gone, first, ast, has, lsl, ms, idof, lastis, procof, jl), TAB and TS. Not a script of its own.
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1"; [ -n "$2" ] && printf '     %s\n' "$2"; }
x() { { OUT=$(printf '%s' "${IN-}" | timeout -k 2 "${CAP:-20}" "$@" 2>&1); RC=$?; } 2>/dev/null; }   # run one command (capped); stdin = $IN (a NUL in its output is dropped quietly)
iserr() { case "$OUT" in "error: "*|"aos: "*) return 0;; esac; return 1; }        # line 1 starts with "error: " or (a failure of aos itself) "aos: "
# t NAME WANT ERE. WANT: 0 = success (exit 0, line 1 not "error: "); E = failed (exit non-0 and not 3; line 1 "error: " or "aos: ",
# our habit); E<n> = failed with exit n (line 1 "error: " or "aos: "); T = taken, not done (agent v0.1.0 #5: exit 3, no "error: ");
# <n> = exit n only. Since call format v0.0.9 the exit code comes back over .sock and .in/.out too (the trailer).
t() { local w=$2 good=1
  case "$w" in
    0) [ "$RC" = 0 ] && ! iserr || good= ;;
    E) [ "$RC" != 0 ] && [ "$RC" != 3 ] && iserr || good= ;;
    T) [ "$RC" = 3 ] && ! iserr || good= ;;
    E*) [ "$RC" = "${w#E}" ] && iserr || good= ;;
    *) [ "$RC" = "$w" ] || good= ;;
  esac
  if [ -n "$good" ] && { [ -z "$3" ] || printf '%s\n' "$OUT" | grep -qE -- "$3"; }; then ok "$1"; else no "$1" "exit $RC (want $w); output: $(printf '%s' "$OUT" | head -c 400 | tr '\n\t' '|>')"; fi; }
xt() { local n=$1 w=$2 p=$3; shift 3; x "$@"; t "$n" "$w" "$p"; }   # xt NAME WANT ERE cmd...
c() { local n=$1; shift; if "$@"; then ok "$n"; else no "$n" "check failed: $*"; fi; }
waitfor() { local i; for i in $(seq "${2:-100}"); do eval "$1" && return 0; sleep 0.05; done; return 1; }   # default 5 s
lines() { printf '%s\n' "$OUT" | grep -c .; }
gone() { ! kill -0 "$1" 2>/dev/null || grep -q '^State:.*Z' "/proc/$1/status" 2>/dev/null; }   # ended (a zombie counts)
first() { head -1 "$1" 2>/dev/null; }
ast() { "$C" "$1" agent status 2>/dev/null | head -1; }      # the agent's status, line 1 (agent v0.1.1: apart from the proc's state)
TAB=$'\t'
TS='[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z'      # proc rule 14: a log line's time, UTC, 2026-12-07T14:46:38Z
has() { printf '%s\n' "$OUT" | grep -qxF -- "$1"; }      # OUT has this exact line
lsl() { "$C" "$1" kernel ls -l 2>/dev/null | grep -qxF -- "$2"; }   # lsl K "id<TAB>status<TAB>target" (kernel v0.1.4 ls -l)
ms() { echo $(( ($(date +%s%N) - $1) / 1000000 )); }       # ms since a date +%s%N
idof() { printf '%s\n' "$OUT" | grep -o '(id m[0-9]*)' | head -1 | tr -d '()' | cut -d' ' -f2; }   # the id in an ask -t text
lastis() { [ "$(printf '%s\n' "$OUT" | tail -1)" = "$1" ]; }       # exit 3 (taken): the last line is the id
procof() { local f e; for f in /proc/[0-9]*/environ; do e=$(tr '\0' '\n' 2>/dev/null < "$f") 2>/dev/null || continue; printf '%s\n' "$e" | grep -qE "^AOS_PROC_SELF=$1\$" && { f=${f#/proc/}; echo "${f%/environ}"; }; done; }   # pids started with AOS_PROC_SELF matching the ERE
jl() { python3 -c 'import json,sys; L=[json.loads(l) for l in open(sys.argv[1]) if l.strip().startswith("{")]; sys.exit(0 if eval(sys.argv[2]) else 1)' "$W/hooklog" "$1"; }   # jl PY-EXPR over L = the JSON lines in hooklog
