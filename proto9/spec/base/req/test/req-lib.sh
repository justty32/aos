#!/bin/sh
# req-lib.sh: shared functions of the tests of base and base/req (source it with: . "$AOS_SPEC/<../ to base>req/test/req-lib.sh"): a temp folder, fake endpoints, a kill trap.
# The caller sets REQ_TEST (the path of this folder) before sourcing; it needs AOS_OBJ from the checker and python3 on PATH. Starts with the probe `aos req X help` (exit 1 when it fails) and
# sets stdin to /dev/null.
exec </dev/null
tmp=$(mktemp -d) || { echo "req-lib: mktemp failed" >&2; exit 1; }
pids=""
cleanup() { for p in $pids; do kill "$p" 2>/dev/null; done; rm -rf "$tmp"; }
trap cleanup EXIT
trap 'exit 1' INT TERM
fail() { echo "$(basename "$0"): $1" >&2; exit 1; }
# probe: X takes requests (the kind every test starts with)
aos req "$AOS_OBJ" help >/dev/null 2>&1 || fail "probe: $AOS_OBJ does not answer help"
# ep MODE PATH REPLY LOG [MODE2]: start a fake endpoint and wait until PATH is there; REPLY is a file of bytes
ep() {
  python3 "$REQ_TEST/fakeep.py" "$@" & pids="$pids $!"
  i=0; while [ ! -e "$2" ] && [ "$i" -lt 30 ]; do sleep 0.1; i=$((i + 1)); done
  [ -e "$2" ] || fail "fake endpoint did not come up at $2"
}
# reply FILE TEXT...: the reply bytes (printf format)
reply() { f=$1; shift; printf "$@" > "$f"; }
hits() { [ -f "$1.hits" ] && wc -l < "$1.hits" || echo 0; }
