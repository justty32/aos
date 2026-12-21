#!/bin/sh
# ext-record.sh: generic check of the record of one level (`meta.json` in the instance: four keys, kept consistent by add and rm); X is left as found (the record keeps the history).
# Usage: ext-record.sh <ext-name> [<level word>...]   run by the checker (AOS_OBJ is X); the level words as in ext-main.sh; the record is X/meta.json for the top
#   and X/<words joined with />/meta.json for a level. <ext-name>: a name this level can take on and off while running, not carried now.
# Starts with the probes `aos req X help` and `ext ls`. Exit 0: every rule holds; 1: the first that fails (named on stderr), or <ext-name> is carried already; 2: no <ext-name>.
# A key ext-added or ext-deleted that is absent counts as empty (the prose does not say a first meta.json has all four). Rules: "The list in the instance", "The list is a record" (main) and "The
# list in the instance" (main-detail) of base/ext: add records first-there-then-written, rm strikes it,
# ext = original + added - deleted, rm leaves original and added alone, add removes the name from deleted, no .aosm written in the instance.
[ $# -ge 1 ] || { echo "usage: ext-record.sh <ext-name> [<level word>...]" >&2; exit 2; }
name=$1; shift; LV="$*"; set -f
fail() { echo "ext-record[$LV]: $1" >&2; exit 1; }
ext() { aos req "$AOS_OBJ" $LV ext "$@"; }
dir=$AOS_OBJ; for w in $LV; do dir=$dir/$w; done
meta=$dir/meta.json
added=0
cleanup() { [ "$added" = 1 ] && ext rm "$name" >/dev/null 2>&1; }
trap cleanup EXIT
trap 'exit 1' INT TERM
# rec WHAT: python reads the record; prints nothing, exits 1 with a reason on the first rule WHAT breaks
rec() {
  python3 - "$meta" "$name" "$1" "$2" <<'PY'
import json, sys
p, n, what, prev = sys.argv[1:5]
d = json.load(open(p))
k = ('ext', 'ext-original', 'ext-added', 'ext-deleted')
for x in k:
    if x in d and not isinstance(d[x], list) or x in k[:2] and x not in d:
        sys.exit(f'{x} is missing or not a list in {p}')
e, o, a, g = (set(d.get(x, [])) for x in k)
if e != (o | a) - g:
    sys.exit(f'ext {sorted(e)} is not original {sorted(o)} + added {sorted(a)} - deleted {sorted(g)}')
if what == 'added':
    if n not in e or n in g or not (n in a or n in o):
        sys.exit(f'after add {n}: ext {sorted(e)}, added {sorted(a)}, deleted {sorted(g)}')
elif what == 'removed':
    if n in e or n not in g:
        sys.exit(f'after rm {n}: ext {sorted(e)}, deleted {sorted(g)}')
    if prev and (sorted(o), sorted(a)) != tuple(json.loads(prev)):
        sys.exit('rm changed ext-original or ext-added')
print(json.dumps([sorted(o), sorted(a)]))
PY
}

aos req "$AOS_OBJ" help >/dev/null 2>&1 || fail "probe: $AOS_OBJ does not answer help"
before=$(ext ls) || fail "probe: ext ls failed"
printf '%s\n' "$before" | grep -qx -- "$name" && fail "$name is carried already; give a name this level does not carry now"
added=1; ext add "$name" >/dev/null || fail "add $name failed"
oa=$(rec added '') || fail "$oa"
[ -e "$dir/.aosm" ] && fail "a .aosm was written in the instance ($dir)"
ext rm "$name" >/dev/null || fail "rm $name failed"
added=0
out=$(rec removed "$oa") || fail "$out"
added=1; ext add "$name" >/dev/null || fail "add $name back failed"
out=$(rec added '') || fail "add back: $out"
ext rm "$name" >/dev/null || fail "final rm $name failed"
added=0
out=$(rec removed "$oa") || fail "end: $out"
[ "$(ext ls)" = "$before" ] || fail "the list is not as found at the end"
exit 0
