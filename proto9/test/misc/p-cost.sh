#!/usr/bin/env bash
# p-cost.sh checks typed cost arithmetic, dispatch, claim helpers, and the installed cost declarations.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init cost "$1" "$2"
mkdir -p "$W" || exit 1
cat > "$W/t.py" <<'PY'
import json
import subprocess
import sys
import time as clock
from pathlib import Path

sys.dont_write_bytecode = True
H, W = map(Path, sys.argv[1:])
sys.path.insert(0, str(H / 'lib' / 'base'))
import aos_stat as S
import aos_stat_claim as C

FORMAT = 'test.cost/v1'
MONEY = 'cost.money/v1'
TIME = 'cost.time/v1'
HOURLY = 'cost.hourly/v1'
MISSING, INVALID = 1, 2
OK = 0
FIELDS = {'count': 'counter', 'gauge': 'gauge', 'peak': 'peak', 'last': 'last', 'floor': 'floor', 'unit': 'label'}


def report(name, why=''):
    print(('FAIL ' if why else 'PASS ') + name, flush=True)
    if why:
        print('  | ' + why.replace('\n', '\n  | '), flush=True)


def check(name, want, fn, *args, **kwargs):
    try:
        got = fn(*args, **kwargs)
        why = '' if got == want else f'want {want!r}, got {got!r}'
    except Exception as e:
        why = f'{type(e).__name__}: {e}'
    report(name, why)


def expect_error(name, code, reason, fn, *args, missing=None, label=None, route=None):
    try:
        got = fn(*args)
        why = f'expected {reason}, got {got!r}'
    except S.OpError as e:
        if (e.code, e.reason) != (code, reason):
            why = f'want exit {code} {reason}, got exit {e.code} {e.reason}'
        elif missing is not None and sorted(e.missing) != sorted(missing):
            why = f'want missing {missing!r}, got {e.missing!r}'
        elif label is not None and label not in (e.detail or ''):
            why = f'detail does not name {label!r}: {e.detail!r}'
        elif route is not None and (e.frm, e.to) != route:
            why = f'want route {route!r}, got {(e.frm, e.to)!r}'
        else:
            why = ''
    except Exception as e:
        why = f'{type(e).__name__}: {e}'
    report(name, why)


def broken(fn, *args):
    try:
        fn(*args)
    except S.Broken as e:
        return bool(e.detail)
    return False


def broken_before(seconds, fn, *args):
    start = clock.monotonic()
    failed = broken(fn, *args)
    return failed, clock.monotonic() - start < seconds


def stat(fmt=FORMAT, **value):
    return {'format': fmt, 'value': value}


def snapshot(at, value, *, series='one', epoch='first', fmt=FORMAT):
    return dict(stat(fmt, **value), series=series, epoch=epoch, at=at)


def write_json(path, data):
    path.write_text(json.dumps(data) + '\n', encoding='utf-8')


def write_program(path, text):
    path.write_text(text, encoding='utf-8')
    path.chmod(0o755)


def fixture(name, descriptor, program=None):
    folder = W / name
    folder.mkdir(exist_ok=True)
    write_json(folder / 'type.json', descriptor)
    write_json(folder / 'samples.json', [])
    if program is not None:
        write_program(folder / '.compare', '#!/usr/bin/env python3\n# Compare fixture for the cost harness.\n' + program)
    return folder


def rules():
    return {
        'format': FORMAT,
        'fields': {**{k: {'kind': v} for k, v in FIELDS.items()}, 'dec': {'kind': 'gauge', 'decimal': 6}},
        'compare': {'fields': ['count', 'gauge']},
        'scalar': {'unit': 'points', 'sum': ['count', 'dec']},
        'inputs': {'scalar': {'adjust': {'required': False}}},
        'to': {MONEY: {'inputs': {'rate': {'required': True}}}},
    }


def test_rules(t):
    # One field at a time makes drops and the three distinct merge rules observable.
    rows = {
        'count': ((2, 5, 3), (7, 3, 10)),
        'gauge': ((5, 2, 1), (7, -3, 8)),
        'peak': ((5, 2, 7), (5, None, 7)),
        'last': ((5, 2, 9), (2, 2, None)),
        'floor': ((5, 2, 1), (2, None, 1)),
        'unit': (('x', 'x', 'x'), ('x', 'x', 'x')),
    }
    for key, (values, results) in rows.items():
        a, b, c = (stat(**{key: v}) for v in values)
        for op, args, value in zip(('add', 'sub', 'merge'), ((a, b), (a, b), ([a, b, c],)), results):
            want = stat() if value is None else stat(**{key: value})
            check(f'{FIELDS[key]} {op}', want, getattr(S, op), t, *args)

    for op in ('add', 'sub', 'merge'):
        fn = getattr(S, op)
        def run(a, b):
            return fn(t, [a, b]) if op == 'merge' else fn(t, a, b)
        check(f'{op} preserves null', stat(count=None, unit=None), run, stat(count=2, unit=None), stat(count=None, unit=None))
        check(f'{op} treats absent number as null', stat(count=None), run, stat(), stat(count=3))
        check(f'{op} leaves absent fields out', stat(), run, stat(unknown=1), stat())
        expect_error(f'{op} rejects unequal labels', INVALID, 'invalid', run, stat(unit='x'), stat(unit='y'), label='unit')
        expect_error(f'{op} rejects a one-sided label', INVALID, 'invalid', run, stat(unit='x'), stat(), label='unit')
    expect_error('empty merge is invalid', INVALID, 'invalid', S.merge, t, [])
    check('decimal 0.1 + 0.2', stat(dec=0.3), S.add, t, stat(dec=0.1), stat(dec=0.2))
    for value, want in ((0.0000005, 0.0), (0.0000015, 0.000002)):
        check(f'decimal half-even {value:.7f}', stat(dec=want), S.add, t, stat(dec=value), stat(dec=0))

    grouped = {**t, 'fields': {**t['fields'], 'where': {'kind': 'label'}, 'unit': {'kind': 'label', 'keep': True}}}
    items = [stat(unit='z', where='left', count=1), stat(unit='a', where='left', count=2), stat(unit='z', where='right', count=4)]
    check('merge_by keeps groups in first-seen order and drops other labels',
          [stat(unit='z', count=5), stat(unit='a', count=2)], S.merge_by, grouped, items, ['unit'])
    expect_error('merge_by cannot drop keep label', INVALID, 'invalid', S.merge_by, grouped, items, ['where'])


def test_continuity(t, bound):
    t0, t1 = '2026-01-01T00:00:00Z', '2026-01-01T00:00:01Z'
    a = snapshot(t0, {'count': 2})
    b = snapshot(t1, {'count': 5})
    expected = {'format': FORMAT, 'from': t0, 'to': t1, 'value': {'count': 3}}
    check('diff of a continuous pair', expected, S.diff, t, a, b)
    check('bound diff of a continuous pair', expected, bound.diff, a, b)
    half = '2026-01-01T00:00:00.500Z'
    check('diff accepts a fractional timestamp after a whole second', dict(expected, to=half), S.diff, t, a, dict(b, at=half))
    for x, y in ((a, dict(b, format='other.stat/v1')), (dict(a, format='other.stat/v1'), b)):
        check('diff of two formats has no result, whichever comes first', None, S.diff, t, x, y)
    check('diff rejects a whole second after its fractional timestamp', None, S.diff, t, dict(a, at=half), dict(b, at=t0))
    for name, other in (
        ('epoch change', dict(b, epoch='second')), ('series change', dict(b, series='two')),
        ('format change', dict(b, format=MONEY)), ('out of order', dict(b, at='2025-12-31T23:59:59Z')),
        ('counter down', dict(b, value={'count': 1})),
    ):
        check(f'diff rejects {name}', None, S.diff, t, a, other)
    wanted = dict(expected, value={'count': None})
    check('diff gives null for an absent counter', wanted, S.diff, t, a, dict(b, value={}))
    check('diff gives null for an unknown counter', wanted, S.diff, t, dict(a, value={'count': None}), b)
    check('diff omits a counter absent from both snapshots', dict(expected, value={}), S.diff, t, dict(a, value={}), dict(b, value={}))

    strict = fixture('strict-sub', t)
    write_program(strict / '.sub', '''#!/usr/bin/env python3
# Reject snapshot metadata on the subtraction operands.
import json, sys
INVALID = 2
req = json.load(sys.stdin)
if any(set(req[key]) != {'format', 'value'} for key in ('earlier', 'later')):
    print(json.dumps({'reason': 'invalid'}))
    sys.exit(INVALID)
print(json.dumps(req['later']))
''')
    check('bound diff passes only stats to .sub', dict(expected, value=b['value']), S.ops(strict).diff, a, b)


def test_dispatch(folder, bound):
    t = bound.t
    a = stat(count=2, gauge=1, unit='x', dec=0.2)
    b = stat(count=4, gauge=3, unit='x', dec=0.3)
    check('bound add uses the rule', stat(count=6, gauge=4, unit='x', dec=0.5), bound.add, a, b)
    check('bound sub uses the rule', stat(count=2, gauge=2, unit='x', dec=0.1), bound.sub, a, b)
    check('bound merge uses the rule', stat(count=6, gauge=4, unit='x', dec=0.5), bound.merge, [a, b])
    required_merge = {**t, 'inputs': {**t['inputs'], 'merge': {'weight': {'required': True}}}}
    merge = S.ops(fixture('required-merge', required_merge)).merge
    expect_error('empty bound merge is invalid before checking required inputs', INVALID, 'invalid', merge, [])
    check('declared compare smaller', 'smaller', bound.compare, a, b)
    check('declared compare bigger', 'bigger', bound.compare, b, a)
    check('declared compare equal', 'equal', bound.compare, a, a)
    check('declared compare mixed directions', 'incomparable', bound.compare, a, stat(count=4, gauge=0, unit='x'))
    check('declared compare unequal labels', 'incomparable', bound.compare, a, stat(count=4, gauge=3, unit='y'))
    expect_error('declared compare reports all holes', MISSING, 'missing', bound.compare, stat(gauge=None, unit='x'), stat(count=4, gauge=3),
                 missing=['a.value.count', 'a.value.gauge', 'b.value.unit'])
    expect_error('declared scalar reports holes', MISSING, 'missing', bound.scalar, stat(count=2), missing=['a.value.dec'])
    check('declared scalar without optional input', {'number': 2.2, 'unit': 'points'}, bound.scalar, a)
    unrounded = {**t, 'compare': {'fields': ['dec']}}
    check('decimal compare does not round', 'smaller', S.compare, unrounded, stat(dec=0.0000001, unit='x'), stat(dec=0.0000002, unit='x'))

    sample = {'op': 'compare', 'request': {'a': a, 'b': b}, 'exit': OK, 'reply': {'order': 'smaller'}}
    check('sample matches declared reply', '', S.run_sample, bound, sample)
    check('declared scalar agrees with compare', '', S.scalar_law, bound, sample)
    wrong = dict(sample, reply={'order': 'equal'})
    check('wrong expected reply is rejected', True, lambda: bool(S.run_sample(bound, wrong)))
    # The shell checks this otherwise valid fixture against the installed contract.
    bad = fixture('wrong-sample', t)
    write_json(bad / 'samples.json', [wrong])

    custom = {**t, 'inputs': {**t['inputs'], 'compare': {'reverse': {'required': False}}}}
    program = '''import json, sys
from pathlib import Path
request = json.load(sys.stdin)
assert len(sys.argv) == 1 and Path('type.json').is_file()
assert set(request) == {'a', 'b', 'inputs'}
print(json.dumps({'order': 'smaller' if request['inputs'].get('reverse') else 'bigger'}))
'''
    override = S.ops(fixture('compare-program', custom, program))
    check('compare program wins, absent optional input is not filled', 'bigger', override.compare, a, b)
    check('compare program receives a supplied input', 'smaller', override.compare, a, b, {'reverse': True})
    contrary = dict(sample, reply={'order': 'bigger'})
    check('scalar law rejects a contradictory program result', True, lambda: bool(S.scalar_law(override, contrary)))
    for name, body in (
        ('bad-json', "print('not json')\n"),
        ('exit-seven', "import sys\nEXIT_BROKEN = 7\nprint('{\"order\":\"equal\"}')\nsys.exit(EXIT_BROKEN)\n"),
        ('timeout', "import time\ntime.sleep(2)\nprint('{\"order\":\"equal\"}')\n"),
    ):
        check(f'broken compare {name} does not fall back', True, broken, S.ops(fixture(name, t, body), timeout=0.5).compare, a, b)
    sleepy = fixture('timeout-child', t)
    write_program(sleepy / '.compare', '#!/bin/sh\n# Keep the pipes open in a child of the shell.\nsleep 30\n')
    check('compare with a sleeping child is broken within 5 seconds', (True, True), broken_before, 5, S.ops(sleepy, timeout=0.5).compare, a, b)

    expect_error('invalid operand precedes an undeclared conversion', INVALID, 'invalid', bound.convert, stat(count=True), TIME)
    expect_error('no_conversion precedes unsupported and missing', MISSING, 'no_conversion', bound.convert, a, TIME, route=(FORMAT, TIME))
    expect_error('unsupported precedes missing required rate', MISSING, 'unsupported', bound.convert, a, MONEY)
    expect_error('non-string conversion target is invalid', INVALID, 'invalid', bound.convert, a, 123)
    nested = fixture('nested-conversion', t)
    write_program(nested / '.convert', '#!/usr/bin/env python3\n# Return an invalid nested conversion value.\n'
                  'print(\'{"format":"cost.money/v1","value":{"amount":[1]}}\')\n')
    check('a list inside a cross-type conversion value is broken', True, broken, S.ops(nested).convert, a, MONEY, {'rate': 1})


def program_reply(path, request):
    result = subprocess.run([str(path)], input=request, text=True, capture_output=True, cwd=path.parent, timeout=5)
    return result.returncode, json.loads(result.stdout).get('reason')


def test_hubs():
    money = S.ops(H / 'spec' / 'cost' / 'money')
    time = S.ops(H / 'spec' / 'cost' / 'time')
    dollars = stat(MONEY, amount=10, currency='USD')
    seconds = stat(TIME, sec=5400)
    rate = stat(HOURLY, amount=30, currency='USD')
    check('money exchange through installed program', stat(MONEY, amount=9, currency='EUR'),
          money.convert, dollars, MONEY, {'currency': 'EUR', 'rate': 0.9})
    expect_error('money exchange needs its rate', MISSING, 'missing', money.convert, dollars, MONEY, {'currency': 'EUR'}, missing=['inputs.rate'])
    expect_error('undeclared target is refused even when a program exists', MISSING, 'no_conversion', money.convert, dollars, TIME, route=(MONEY, TIME))
    check('time subtracts what was added', stat(TIME, sec=0.2), time.sub, stat(TIME, sec=0.1), time.add(stat(TIME, sec=0.1), stat(TIME, sec=0.2)))
    check('time converts through installed program', stat(MONEY, amount=45, currency='USD'), time.convert, seconds, MONEY, {'rate': rate})
    expect_error('time conversion needs its rate', MISSING, 'missing', time.convert, seconds, MONEY, missing=['inputs.rate'])
    expect_error('time conversion rejects the wrong rate format', INVALID, 'invalid', time.convert, seconds, MONEY, {'rate': dollars})

    # Send the number as literal JSON so Python does not turn it into infinity first.
    cost = H / 'spec' / 'cost'
    money_request = ('{"a":{"format":"cost.money/v1","value":{"amount":1e900000,"currency":"USD"}},'
                     '"to":"cost.money/v1","inputs":{"currency":"EUR","rate":1}}')
    time_request = ('{"a":{"format":"cost.time/v1","value":{"sec":1e900000}},"to":"cost.money/v1",'
                    '"inputs":{"rate":{"format":"cost.hourly/v1","value":{"amount":30,"currency":"USD"}}}}')
    check('money .convert rejects 1e900000 amount', (INVALID, 'invalid'), program_reply, cost / 'money' / '.convert', money_request)
    check('time .convert rejects 1e900000 seconds', (INVALID, 'invalid'), program_reply, cost / 'time' / '.convert', time_request)


def test_enum():
    money = S.ops(H / 'spec' / 'cost' / 'money')
    plain = stat(MONEY, amount=1, currency='USD')
    api = stat(MONEY, amount=1, currency='USD', basis='api')
    for name, basis in (('cash', 'cash'), ('null', None)):
        bad = stat(MONEY, amount=1, currency='USD', basis=basis)
        for op, args in (('add', (bad, bad)), ('merge', ([bad],)), ('compare', (bad, bad))):
            expect_error(f'money {op} refuses basis {name}', INVALID, 'invalid', getattr(money, op), *args, label='basis must be absent or one of "api"')
    check('money accepts an absent basis', 'equal', money.compare, plain, plain)
    check('money accepts basis api', 'equal', money.compare, api, api)
    for name, field in (('on a number field', {'kind': 'counter', 'enum': ['a']}), ('with an empty list', {'kind': 'label', 'enum': []})):
        expect_error(f'enum {name} is refused', INVALID, 'invalid', S.check_type, {'format': FORMAT, 'fields': {'x': field}}, label='enum')


def test_claims():
    first, second = {'count': None}, {'count': 4}
    assessment = {'cost': {'event': {'z': {FORMAT: first}, 'a': {FORMAT: second}, 'other': {MONEY: {'amount': 2}}}, 'run': {FORMAT: {'count': 5}}}}
    check('part selects the named nested event', [first], C.part, assessment, 'event', FORMAT, event='z')
    check('part returns all matching events in key order', [second, first], C.part, assessment, 'event', FORMAT)
    check('part skips a missing event format', [], C.part, assessment, 'event', FORMAT, event='other')
    check('part selects a run value', [{'count': 5}], C.part, assessment, 'run', FORMAT)
    claim, live = {'format': FORMAT, 'via': 'claim'}, {'format': FORMAT, 'via': 'readings'}
    other = {'format': MONEY, 'via': 'claim'}
    check('match respects via, offered order and uniqueness', [live, claim], C.match, [live, other, live, claim], [claim, live])
    check('match with the same format but different via is empty', [], C.match, [claim], [live])
    row = {'cost': 'count'}
    check('limit_reading without candidate', 4, C.limit_reading, row, {'count': 4})
    check('limit_reading adds a candidate', 7, C.limit_reading, row, {'count': 4}, {'count': 3})
    check('limit_reading with a null reading', None, C.limit_reading, row, {'count': None})
    check('limit_reading with an absent candidate reading', None, C.limit_reading, row, {'count': 4}, {})
    check('claim_path for a folder', '/not-needed/obj/cost.json', C.claim_path, '/not-needed/obj', True)
    check('claim_path for a file', '/not-needed/.obj.cost.json', C.claim_path, '/not-needed/obj', False)


def main(argv):
    folder = fixture('rules', rules())
    bound = S.ops(folder)
    test_rules(bound.t)
    test_continuity(bound.t, bound)
    test_dispatch(folder, bound)
    test_hubs()
    test_enum()
    test_claims()
    return OK


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
PY
out=$(timeout 60s python3 -I "$W/t.py" "$H" "$W" 2>&1)
rc=$?
while IFS= read -r line; do
  case "$line" in
    'PASS '*) pass=$((pass+1)); printf '%s\n' "$line" ;;
    'FAIL '*) fail=$((fail+1)); printf '%s\n' "$line" ;;
    '  '*) printf '%s\n' "$line" ;;
    ?*) printf '  | %s\n' "$line" ;;
  esac
done <<< "$out"
if [ "$rc" -ne 0 ]; then
  fail=$((fail+1)); printf 'FAIL Python driver\n  | exit %s\n' "$rc"
fi

# Check the executable's result, not just the aggregate exit code.
fit() {
  local name=$1 want=$2 subject=$3 spec=$4 check=$5 out rc
  out=$(timeout 20s "$DECL_CHECK" "$subject" --spec "$spec" 2>&1)
  rc=$?
  if { [ "$want" = 0 ] && [ "$rc" = 0 ] && [[ "$out" == *$'ok\t'"$check"$'\texit 0\t'* ]]; } ||
     { [ "$want" = 1 ] && [ "$rc" = 1 ] && [[ "$out" == *$'fail\t'"$check"$'\texit 1\t'* ]]; }; then
    pass=$((pass+1)); printf 'PASS %s\n' "$name"
  else
    fail=$((fail+1)); printf 'FAIL %s\n  | want exit %s, got %s\n' "$name" "$want" "$rc"
    printf '%s\n' "$out" | sed 's/^/  | /'
  fi
}
C=$H/spec/cost
for kind in money time; do
  fit "$kind fits cost/type" 0 "$C/$kind" "$C/type" decl/check-type
  fit "$kind fits its own spec" 0 "$C/$kind" "$C/$kind" "decl/check-$kind"
done
fit 'wrong expected sample fails cost/type' 1 "$W/wrong-sample" "$C/type" decl/check-type

# A type whose one sample calls its .add once, with the given shell body.
program_type() {
  mkdir -p "$W/$1"
  printf '%s\n' '{"format":"test.cost/v1","fields":{"count":{"kind":"counter"}}}' > "$W/$1/type.json"
  printf '%s\n' '[{"op":"add","request":{"a":{"format":"test.cost/v1","value":{}},"b":{"format":"test.cost/v1","value":{}}},' \
    '"exit":0,"reply":{"format":"test.cost/v1","value":{}}}]' > "$W/$1/samples.json"
  printf '#!/bin/sh\n# Add fixture for the cost harness.\n%s\n' "$2" > "$W/$1/.add"
  chmod 755 "$W/$1/.add"
}
program_type slow-add 'cat >/dev/null; sleep 1.3; echo '\''{"format":"test.cost/v1","value":{}}'\'''
fit 'a program taking 1.3 s passes cost/type' 0 "$W/slow-add" "$C/type" decl/check-type
program_type hung-add 'echo $$ > pid; exec sleep 30'
# The default 5 s is longer than the runner's limit for the whole check, so the runner ends the check.
out=$(timeout 20s "$DECL_CHECK" "$W/hung-add" --spec "$C/type" 2>&1)
rc=$?
if [ "$rc" = 1 ] && [[ "$out" == *$'fail\tdecl/check-type\ttimeout 2000ms\t'* ]]; then
  pass=$((pass+1)); printf 'PASS %s\n' 'a hung program fails cost/type'
else
  fail=$((fail+1)); printf 'FAIL %s\n  | exit %s\n' 'a hung program fails cost/type' "$rc"
  printf '%s\n' "$out" | sed 's/^/  | /'
fi
pid=$(cat "$W/hung-add/pid" 2>/dev/null)
left=$pid
for _ in {1..30}; do
  state=$(sed 's/.*) //' "/proc/$pid/stat" 2>/dev/null)
  if [ -z "$state" ] || [ "${state:0:1}" = Z ]; then left=; break; fi
  sleep 0.1
done
if [ -n "$pid" ] && [ -z "$left" ]; then
  pass=$((pass+1)); printf 'PASS %s\n' 'no process of the hung program is left'
else
  fail=$((fail+1)); printf 'FAIL %s\n  | pid %s\n' 'no process of the hung program is left' "${pid:-not written}"
  [ -n "$left" ] && kill -KILL "$left"
fi
finish
