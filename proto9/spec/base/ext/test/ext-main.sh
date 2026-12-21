#!/bin/sh
# ext-main.sh: generic round trip of the `ext` request of one level (ls, add, rm, the exit codes, one English line, nothing changed on refusal); X is left as found.
# Usage: ext-main.sh <ext-name> [<level word>...]   run by the checker (AOS_OBJ is X); the level words go between X and `ext`: with none, X's top
#   (`aos req X ext ...`); with `agent`, the agent level (`aos req X agent ext ...`). Callers from deeper folders write their own ../ path to it.
# <ext-name>: a name this level knows and can take on and off while running, and does not carry now (the test adds it, removes it, adds it back, removes it).
# Starts with the probes `aos req X help` and `ext ls` (a folder or a stopped object fails). Exit 0: every rule holds; 1: the first that fails (named on
# stderr), or <ext-name> is carried already; 2: no <ext-name>. Rules: main and main-detail of base/ext "List: ls", "Add now: add", "Remove now: rm".
[ $# -ge 1 ] || { echo "usage: ext-main.sh <ext-name> [<level word>...]" >&2; exit 2; }
name=$1; shift; LV="$*"; set -f
fail() { echo "ext-main[$LV]: $1" >&2; exit 1; }
ext() { aos req "$AOS_OBJ" $LV ext "$@"; }
one() { [ "$(printf '%s\n' "$1" | wc -l)" -eq 1 ] && printf '%s' "$1" | grep -q '[A-Za-z]'; }   # exactly one line, English
added=0
cleanup() { [ "$added" = 1 ] && ext rm "$name" >/dev/null 2>&1; }
trap cleanup EXIT
trap 'exit 1' INT TERM

aos req "$AOS_OBJ" help >/dev/null 2>&1 || fail "probe: $AOS_OBJ does not answer help"
before=$(ext ls) || fail "probe: ext ls failed"
ext help | cut -f1 | awk '{print $1}' | sort | tr '\n' ' ' | grep -q '^add help ls rm ' || fail "ext help does not list ls, add, rm and help"
printf '%s\n' "$before" | grep -qx -- "$name" && fail "$name is carried already; give a name this level does not carry now"
bad="decl-test-$$"

added=1; out=$(ext add "$name"); rc=$?
[ "$rc" -eq 0 ] && one "$out" || fail "add $name: exit $rc, output '$out' (expected 0 and one English line)"
[ "$(ext ls)" = "$(printf '%s\n%s' "$before" "$name")" ] || fail "ls after add is not the old list plus $name at the end"
out=$(ext add "$name"); rc=$?
[ "$rc" -eq 0 ] && one "$out" || fail "add of a name already carried: exit $rc, output '$out' (expected 0 and one line)"
[ "$(ext ls | grep -cx -- "$name")" -eq 1 ] || fail "a second add listed $name twice"

out=$(ext rm "$name"); rc=$?
[ "$rc" -eq 0 ] && printf '%s' "$out" | grep -q '[A-Za-z]' || fail "rm $name: exit $rc, output '$out' (expected 0 and English)"
added=0
[ "$(ext ls)" = "$before" ] || fail "ls after rm is not the list as it was"
out=$(ext rm "$name"); rc=$?
[ "$rc" -eq 0 ] && one "$out" || fail "rm of a known name not carried: exit $rc, output '$out' (expected 0 and one line)"
[ "$(ext ls)" = "$before" ] || fail "rm of a name not carried changed the list"

out=$(ext add "$bad"); rc=$?
[ "$rc" -eq 1 ] && printf '%s' "$out" | grep -q '[A-Za-z]' || fail "add of an unknown name: exit $rc, output '$out' (expected 1 and English on stdout)"
[ "$(ext ls)" = "$before" ] || fail "a refused add changed the list"
out=$(ext rm "$bad"); rc=$?
[ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q '[A-Za-z]' || fail "rm of an unknown name: exit $rc, output '$out' (expected non-zero and English on stdout)"
[ "$(ext ls)" = "$before" ] || fail "a refused rm changed the list"
for b in "a/b" ".."; do
  ext add "$b" >/dev/null 2>&1 && fail "add of the bad name '$b' succeeded"
  [ "$(ext ls)" = "$before" ] || fail "a refused add of '$b' changed the list"
done

added=1; ext add "$name" >/dev/null || fail "add back $name failed"
ext ls | grep -qx -- "$name" || fail "$name added back is not listed"
ext rm "$name" >/dev/null || fail "final rm $name failed"
added=0
[ "$(ext ls)" = "$before" ] || fail "the list is not as found at the end"
exit 0
