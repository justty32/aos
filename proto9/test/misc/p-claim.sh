#!/usr/bin/env bash
# p-claim.sh checks claim helpers and the installed claim spec.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init claim "$1" "$2"
mkdir -p "$W" || exit 1

out=$(python3 -I - "$H" <<'PY' 2>&1
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(sys.argv[1]) / 'lib' / 'base'))
import aos_stat_claim as C

FMT = 'cost.time/v1'
OTHER = 'test.absent/v1'
base = {
    'subject': {'object': '/work/task', 'op': 'exec'},
    'source': {'by': '/work/task', 'method': 'self'},
    'needs': {},
    'traits': {},
    'cost': {
        'start': {FMT: {'sec': 1}},
        'rate': {FMT: {'sec': 2}},
        'run': {FMT: {'sec': 3}},
        'event': {'prepare': {FMT: {'sec': 4}}, 'write': {FMT: {'sec': 5}}},
        'overall': {FMT: {'sec': 6}},
    },
}
extended = {
    **base,
    'takes': {'schema': {'type': 'object'}},
    'returns': {'schema': {'type': 'object'}},
    'touches': {'write': ['/work/output']},
    'relations': [{'rel': 'waits_for', 'to': '/work/prepare'}],
    'risks': {'output-lost': {'level': 'redo', 'p': None, 'loss': {FMT: {'sec': 3}}, 'detect': 1, 'bearer': '/work',
                              'on': '#/touches/write/0'}},
    'write_mode': 'owner',
    'traits': {'idempotent': True},
    'x.note': 'Extra assessment data.',
}


def check(name, want, fn, *args):
    try:
        got = fn(*args)
        problem = '' if got == want else f'want {want!r}, got {got!r}'
    except (OSError, KeyError, TypeError, ValueError) as exc:
        problem = f'{type(exc).__name__}: {exc}'
    print(('FAIL ' if problem else 'PASS ') + name)
    if problem:
        print('  | ' + ' '.join(problem.splitlines()))


for when in ('start', 'rate', 'run', 'event', 'overall'):
    for fmt in (FMT, OTHER):
        for event in (None, 'prepare', 'write'):
            name = f'part-{when}-{fmt}-{event or "all"}'
            check(name, C.part(base, when, fmt, event), C.part, extended, when, fmt, event)
check('claim-path-folder', '/a/b/cost.json', C.claim_path, '/a/b', True)
check('claim-path-file', '/a/.f.cost.json', C.claim_path, '/a/f', False)
PY
)
rc=$?
while IFS= read -r line; do
  case $line in
    'PASS '*) pass=$((pass+1)); printf '%s\n' "$line" ;;
    'FAIL '*) fail=$((fail+1)); printf '%s\n' "$line" ;;
    '  '*) printf '%s\n' "$line" ;;
    ?*) printf '  | %s\n' "$line" ;;
  esac
done <<< "$out"
if [ "$rc" -ne 0 ]; then
  fail=$((fail+1)); printf 'FAIL Python driver\n  | exit %s\n' "$rc"
fi

out=$(PYTHONDONTWRITEBYTECODE=1 "$H/spec/spec/.exec" "$H/spec/claim" 2>&1)
rc=$?
if [[ $rc == 0 && ${out%%$'\n'*} == ok ]]; then
  pass=$((pass+1)); echo 'PASS installed claim spec'
else
  fail=$((fail+1)); printf 'FAIL installed claim spec\n  | exit %s; expected ok on the first line\n' "$rc"
  printf '%s\n' "$out" | sed 's/^/  | /'
fi
if [[ ! -e $H/spec/cost/claim && ! -L $H/spec/cost/claim ]]; then
  pass=$((pass+1)); echo 'PASS no old claim folder'
else
  fail=$((fail+1)); printf 'FAIL no old claim folder\n  | %s still exists\n' "$H/spec/cost/claim"
fi
finish
