#!/bin/sh
# cmd-lib.sh: shared functions of the tests of base/cmd (source it with: . "$AOS_SPEC/test/cmd-lib.sh"): a temp folder, kill trap, probe, helpers; X is the aos executable, kept in $A.
# The caller needs AOS_OBJ and AOS_SPEC from the checker and python3 on PATH. It starts with the probe `aos -h` (exit 1 when X does not run), clears AOS_MTPP, AOS_MT_BUSY, sets stdin to /dev/null.
exec </dev/null
A=$AOS_OBJ; T=$AOS_SPEC/test; FAKEEP=$AOS_SPEC/../req/test/fakeep.py
unset AOS_MTPP AOS_MT_BUSY AOS_OP
tmp=$(mktemp -d) || { echo "cmd-lib: mktemp failed" >&2; exit 1; }
pids=""
cleanup() { for p in $pids; do kill "$p" 2>/dev/null; done; rm -rf "$tmp"; }
trap cleanup EXIT
trap 'exit 1' INT TERM
fail() { echo "$(basename "$0"): $1" >&2; exit 1; }
"$A" -h >/dev/null 2>&1 || fail "probe: $A -h failed"
# want GOT EXPECTED WHAT
want() { [ "$1" = "$2" ] || fail "$3: got '$1', expected '$2'"; }
# rc CODE WHAT CMD...: CMD (stdout and stderr dropped) must exit with CODE
rc() { c=$1; w=$2; shift 2; "$@" >/dev/null 2>&1; r=$?; [ "$r" -eq "$c" ] || fail "$w: exit $r, expected $c"; }
# mt DIR NAME BODY: an executable metatable program DIR/.NAME (sh); prog PATH BODY: an executable file
mt() { printf '#!/bin/sh\n%s\n' "$3" > "$1/.$2"; chmod +x "$1/.$2"; }
prog() { mkdir -p "$(dirname "$1")"; printf '#!/bin/sh\n%s\n' "$2" > "$1"; chmod +x "$1"; }
# same FILE TEXT: FILE holds exactly TEXT (printf format)
same() { [ "$(cat "$1"; printf x)" = "$(printf "$2x")" ] || fail "$1 does not hold exactly '$2'"; }
# ep MODE PATH REPLY LOG [MODE2]: start a fake endpoint (req/test/fakeep.py) and wait until PATH is there
ep() {
  python3 "$FAKEEP" "$@" & pids="$pids $!"
  i=0; while [ ! -e "$2" ] && [ "$i" -lt 30 ]; do sleep 0.1; i=$((i + 1)); done
  [ -e "$2" ] || fail "fake endpoint did not come up at $2"
}
reply() { f=$1; shift; printf "$@" > "$f"; }
hits() { [ -f "$1.hits" ] && wc -l < "$1.hits" || echo 0; }
