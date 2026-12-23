#!/usr/bin/env bash
# stat.sh: harness llm-stat: ledger projection, priced token readings, and continuity across restart and reset.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-stat "$1" "$2"
rm -rf "$W"; mkdir -p "$W" || exit 1
W=$(realpath "$W"); R=$W/r; L=$R/kernel/procs/L
trap 'aos-shutdown "$R" >/dev/null 2>&1' EXIT

die() {
  echo "FAIL $1"; shift
  printf '%s\n' "$*" | sed 's/^/  | /'
  fail=$((fail+1)); finish; exit 1
}

cat > "$W/t.py" <<'PY'
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
H, W = map(Path, sys.argv[1:3])
sys.path[:0] = [str(H / 'lib' / 'llm' / 'kernel'), str(H / 'lib' / 'base')]
import aos_path  # noqa: F401  (puts the rest of lib on the path, as llm-kernel does)
import aos_stat as S
SPEC = H / 'spec' if (H / 'spec').is_dir() else H / 'iface'  # iface: the specs in a home installed before the rename
import llmkstat as K

TOKENS = 'llm.tokens/v1'
MONEY = 'cost.money/v1'
SERIES = json.dumps(['probe', 'fake'])
OK = 0
CANNOT_ANSWER = 1
INVALID = 2


def check(name, want, fn, *args):
    try:
        got = fn(*args)
        why = '' if got == want else f'want {want!r}, got {got!r}'
    except Exception as e:
        why = f'{type(e).__name__}: {e}'
    print(('FAIL ' if why else 'PASS ') + name, flush=True)
    if why:
        print('  | ' + why.replace('\n', '\n  | '), flush=True)


def refusal(fn, *args):
    try:
        return fn(*args)
    except S.OpError as e:
        return e.code, e.reply()


def value(model, calls, n_in, n_out, unknown):
    return {'model': model, 'calls': calls, 'in': n_in, 'out': n_out, 'unknown': unknown}


def row(caller, model, n_in, n_out):
    return {'t': '2026-01-01T00:00:00Z', 'from': caller, 'preset': None, 'model': model,
            'in': n_in, 'out': n_out, 'sec': 0.25, 'rc': 0}


def projection():
    a = row('alpha', 'fake', None, 7)
    b = row('alpha', 'fake', 8, 9)
    c = row('alpha', 'other', 1, 2)
    d = row('beta', 'fake', 3, 4)
    bad = dict(d, **{'in': True})
    check('project counts one unknown call and no usage', value('fake', 1, 0, 0, 1), K.project, a)
    check('project skips a row with invalid usage', None, K.project, bad)
    never = dict(row('alpha', 'fake', None, None), rc=5, sent=False)
    old = dict(row('alpha', 'fake', None, None), rc=5)
    dropped = dict(row('alpha', 'fake', None, None), rc=5)
    check('project: a call never sent has nothing unknown', value('fake', 1, 0, 0, 0), K.project, never)
    check('project: a rc 5 line without the key stays unknown', value('fake', 1, 0, 0, 1), K.project, old)
    check('project: sent true does not clear unknown', value('fake', 1, 0, 0, 1), K.project, dict(dropped, sent=True))
    check('project: 0 is not false', value('fake', 1, 0, 0, 1), K.project, dict(dropped, sent=0))
    check('project: usage on a line marked not sent is still counted', value('fake', 1, 8, 9, 0), K.project, dict(b, sent=False))
    root = W / 'fixture'
    ledger = root / 'ledger'
    ledger.mkdir(parents=True)
    (ledger / '2026-01-01').write_text('\n'.join([json.dumps(d), 'not JSON', json.dumps(a), json.dumps(bad)]) + '\n', encoding='utf-8')
    (ledger / '2026-01-02').write_text('\n'.join(map(json.dumps, (b, c))) + '\n', encoding='utf-8')
    want = [(json.dumps(['alpha', 'fake'], ensure_ascii=False), TOKENS, value('fake', 2, 8, 9, 1)),
            (json.dumps(['alpha', 'other'], ensure_ascii=False), TOKENS, value('other', 1, 1, 2, 0)),
            (json.dumps(['beta', 'fake'], ensure_ascii=False), TOKENS, value('fake', 1, 3, 4, 0))]
    check('snapshots group sorted caller/model pairs across days and skip bad lines', want,
          lambda: [(s['series'], s['format'], s['value']) for s in K.snapshots(str(root), 1767312000.5)])

    root = W / 'retention'
    ledger = root / 'ledger'
    ledger.mkdir(parents=True)
    oldest = ledger / '2026-01-01'
    oldest.write_text(json.dumps(a) + '\n', encoding='utf-8')
    (ledger / '2026-01-02').write_text(json.dumps(b) + '\n', encoding='utf-8')
    before = K.snapshots(str(root), 1767312000.5)[0]['epoch']
    oldest.unlink()
    after = K.snapshots(str(root), 1767312001.5)[0]['epoch']
    check('deleting the oldest ledger day changes the epoch', True, lambda: after != before)
    tokens = S.ops(SPEC / 'llm' / 'costs' / 'tokens')
    gone = K.snapshots(str(root), 1767312001.5)[0]
    oldest.write_text(json.dumps(a) + '\n', encoding='utf-8')
    back = K.snapshots(str(root), 1767312002.5)[0]
    check('adding an earlier ledger day changes the epoch', True, lambda: back['epoch'] != gone['epoch'])
    check('no diff across the restore of an earlier day', None, S.diff, tokens.t, gone, back)
    with (ledger / '2026-01-02').open('a', encoding='utf-8') as fh:
        fh.write(json.dumps(b) + '\n')
    later = K.snapshots(str(root), 1767312003.5)[0]
    check('readings after the restore share one epoch', back['epoch'], lambda: later['epoch'])
    want = {'format': TOKENS, 'from': back['at'], 'to': later['at'], 'value': value('fake', 1, 8, 9, 0)}
    check('readings after the restore diff to the new line alone', want, S.diff, tokens.t, back, later)

    root = W / 'no-day'
    (root / 'ledger').mkdir(parents=True)
    (root / 'ledger.epoch').write_text('feedface\n\n', encoding='utf-8')
    (root / 'ledger' / '2026-01-01').write_text(json.dumps(a) + '\n', encoding='utf-8')
    check('the first day under an empty recorded day keeps the token', 'feedface', lambda: K.snapshots(str(root), 1767312000.5)[0]['epoch'])
    check('that first day is recorded', 'feedface\n2026-01-01\n', lambda: (root / 'ledger.epoch').read_text(encoding='utf-8'))


def day_made_again():
    """Today's ledger file deleted and begun anew by the next call: the counters went down, so the epoch must change."""
    import threading
    import llmkledger
    root = W / 'again'
    root.mkdir()
    led = llmkledger.LedgerMixin()
    led.dir, led.ledger_lock = str(root), threading.Lock()
    call = lambda: led.ledger({'from': 'probe', 'preset': None, 'model': 'fake'}, 0, {'in': 1, 'out': 2}, 0)
    epoch = lambda: K.snapshots(str(root), 1767312000.5)[0]['epoch']
    call()
    before = epoch()
    call()
    check('a second call the same day keeps the epoch', before, epoch)
    for day in (root / 'ledger').iterdir():
        day.unlink()
    call()
    check("today's ledger file made again changes the epoch", True, lambda: epoch() != before)


def cache_keys():
    """Which cache counts the ledger line takes from a usage: non-negative ints only, and only beside a readable in and out."""
    import threading
    import llmkledger
    root = W / 'cache'
    root.mkdir()
    led = llmkledger.LedgerMixin()
    led.dir, led.ledger_lock = str(root), threading.Lock()

    def line(usage):
        for day in (root / 'ledger').glob('*'):
            day.unlink()
        led.ledger({'from': 'probe', 'preset': None, 'model': 'fake'}, 0, usage, 0)
        d = json.loads(next((root / 'ledger').iterdir()).read_text(encoding='utf-8'))
        return {k: v for k, v in d.items() if k.startswith('cache')}

    check('cache counts are copied into the line', {'cache_read': 9, 'cache_write': 0}, line, {'in': 7, 'out': 3, 'cache_read': 9, 'cache_write': 0})
    check('a bad cache count is left out', {}, line, {'in': 7, 'out': 3, 'cache_read': -1, 'cache_write': True})
    check('a cache count that is no integer is left out', {'cache_write': 2}, line, {'in': 7, 'out': 3, 'cache_read': '9', 'cache_write': 2})
    check('no cache count beside an unreadable usage', {}, line, {'in': -1, 'out': 3, 'cache_read': 9})


def load_one(name):
    rows = [json.loads(line) for line in (W / name).read_text(encoding='utf-8').splitlines()]
    if len(rows) != 1 or rows[0]['series'] != SERIES or rows[0]['format'] != TOKENS:
        raise ValueError(f'{name}: expected one snapshot for {SERIES!r}, got {rows!r}')
    s = rows[0]
    if not isinstance(s['epoch'], str) or not s['epoch'] or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z', s['at']):
        raise ValueError(f'{name}: invalid epoch or UTC millisecond timestamp: {s!r}')
    return s


def live():
    tokens = S.ops(SPEC / 'llm' / 'costs' / 'tokens')
    money = S.ops(SPEC / 'cost' / 'money')
    before, after, restarted, reset = map(load_one, ('before', 'after', 'restarted', 'reset'))
    want = {'format': TOKENS, 'from': before['at'], 'to': after['at'], 'value': value('fake', 1, 10, 20, 0)}
    check('one fake call diffs to one call and 10 input / 20 output tokens', want, S.diff, tokens.t, before, after)
    check('restart keeps the epoch and totals', (after['epoch'], after['value']), lambda: (restarted['epoch'], restarted['value']))
    check('recreating the ledger changes the epoch', True, lambda: reset['epoch'] != restarted['epoch'])
    check('new ledger counts only the new fake call', value('fake', 1, 10, 20, 0), lambda: reset['value'])
    check('no diff across the ledger reset', None, S.diff, tokens.t, restarted, reset)

    a = {k: after[k] for k in ('format', 'value')}
    price = {'format': 'llm.price/v1', 'value': {'currency': 'USD', 'basis': 'cash', 'models': {'fake': {'in': 3, 'out': 15}}}}
    unpriced = {**price, 'value': {**price['value'], 'models': {'other': {'in': 3, 'out': 15}}}}
    cost = {'format': MONEY, 'value': {'amount': 0.00033, 'currency': 'USD'}}
    limit = {'format': MONEY, 'value': {'amount': 100, 'currency': 'USD'}}
    check('convert a token reading at the supplied price', cost, tokens.convert, a, MONEY, {'price': price})
    check('compare the priced reading against 100 USD', 'smaller', lambda: money.compare(tokens.convert(a, MONEY, {'price': price}), limit))
    check('no price is missing inputs.price', (CANNOT_ANSWER, {'reason': 'missing', 'missing': ['inputs.price']}), refusal, tokens.convert, a, MONEY)
    check('unpriced model is missing its price entry', (CANNOT_ANSWER, {'reason': 'missing', 'missing': ['inputs.price.value.models.fake']}),
          refusal, tokens.convert, a, MONEY, {'price': unpriced})
    fixture = W / 'no-conversion'
    fixture.mkdir()
    descriptor = {k: v for k, v in tokens.t.items() if k != 'to'}
    (fixture / 'type.json').write_text(json.dumps(descriptor), encoding='utf-8')
    check('a type with no route to money reports no_conversion', (CANNOT_ANSWER, {'reason': 'no_conversion', 'from': TOKENS, 'to': MONEY}),
          refusal, S.ops(fixture).convert, a, MONEY, {'price': price})

    reading = {k: reset[k] for k in ('format', 'value')}
    api_price = dict(price, value=dict(price['value'], basis='api'))
    api_cost = dict(cost, value=dict(cost['value'], basis='api'))
    check('convert an API-priced reading to money with basis api', api_cost, tokens.convert, reading, MONEY, {'price': api_price})

    def add_api_and_cash():
        api = tokens.convert(reading, MONEY, {'price': api_price})
        cash = tokens.convert(reading, MONEY, {'price': price})
        try:
            return money.add(api, cash)
        except S.OpError as e:
            return e.code, e.reason

    check('adding API-priced money to cash is invalid', (INVALID, 'invalid'), add_api_and_cash)
    unknown = dict(reading, value=dict(reading['value'], unknown=1))
    check('unknown usage is missing a.value.unknown', (CANNOT_ANSWER, {'reason': 'missing', 'missing': ['a.value.unknown']}),
          refusal, tokens.convert, unknown, MONEY, {'price': price})


def unsent():
    tokens = S.ops(SPEC / 'llm' / 'costs' / 'tokens')
    price = {'format': 'llm.price/v1', 'value': {'currency': 'USD', 'basis': 'cash', 'models': {'fake': {'in': 3, 'out': 15}}}}

    def ledger_of(caller):
        lines = [json.loads(x) for p in sorted((W / 'r/kernel/procs/L/llm/ledger').iterdir()) for x in p.read_text(encoding='utf-8').splitlines()]
        return [(d['rc'], d['in'], d['out'], d.get('sent', 'no key')) for d in lines if d['from'] == caller]

    def reading(caller, model='fake'):
        rows = [json.loads(x) for x in (W / 'unsent').read_text(encoding='utf-8').splitlines()]
        got = [s for s in rows if s['series'] == json.dumps([caller, model])]
        return {k: got[0][k] for k in ('format', 'value')}

    def cache_of(caller):
        lines = [json.loads(x) for p in sorted((W / 'r/kernel/procs/L/llm/ledger').iterdir()) for x in p.read_text(encoding='utf-8').splitlines()]
        return [{k: v for k, v in d.items() if k.startswith('cache')} for d in lines if d['from'] == caller]

    check('the cache counts of a reply are in its ledger line', [{'cache_read': 9, 'cache_write': 4}], cache_of, 'cached')
    check('a reply without cache counts gives a line without them', [{}], cache_of, 'plain')
    check('a reading has the same value keys with cache counts in the ledger', value('fake', 1, 7, 3, 0), lambda: reading('cached')['value'])
    check('a refused call is booked as never sent', [(5, None, None, False)], ledger_of, 'refused')
    check('a refused call is a call with nothing unknown', value('fake', 1, 0, 0, 0), lambda: reading('refused')['value'])
    check('a call dropped while it waited is booked as never sent', [(5, None, None, False)], ledger_of, 'held')
    check('a call dropped while it waited has nothing unknown', value('fake', 1, 0, 0, 0), lambda: reading('held')['value'])
    check('a model that cannot be started is booked as never sent', [(1, None, None, False)], ledger_of, 'gone')
    check('a model that cannot be started has nothing unknown', value('gone', 1, 0, 0, 0), lambda: reading('gone', 'gone')['value'])
    check('money still answers after a refused call', {'format': MONEY, 'value': {'amount': 0.0, 'currency': 'USD'}},
          lambda: tokens.convert(reading('refused'), MONEY, {'price': price}))
    check('a call dropped while being sent does not say it was not sent', [(5, None, None, 'no key')], ledger_of, 'dropped')
    check('a call dropped while being sent stays unknown', value('fake', 1, 0, 0, 1), lambda: reading('dropped')['value'])


def main(argv):
    for step in {'fixture': (projection, day_made_again, cache_keys), 'live': (live,), 'unsent': (unsent,)}[argv[0]]:
        step()
    return OK


if __name__ == '__main__':
    sys.exit(main(sys.argv[3:]))
PY

driver() {
  local out rc line
  out=$(timeout 60s python3 -I "$W/t.py" "$H" "$W" "$1" 2>&1); rc=$?
  while IFS= read -r line; do
    case "$line" in
      'PASS '*) pass=$((pass+1)); echo "$line" ;;
      'FAIL '*) fail=$((fail+1)); echo "$line" ;;
      '  '*) echo "$line" ;;
      ?*) printf '  | %s\n' "$line" ;;
    esac
  done <<< "$out"
  [ "$rc" = 0 ] || die "driver-$1" "Python exited $rc"
}

ready() {
  local i
  for i in $(seq 100); do
    timeout 2s aos req "$L" llm status >/dev/null 2>&1 && return 0
    sleep 0.1
  done
  return 1
}

call() {
  printf '{"history":[{"role":"user","text":"usage %s %s"}]}\n' "$1" "$2" |
    timeout 30s aos req "$L" llm call --model fake --from probe
}

readings() { timeout 30s aos req "$L" llm readings llm.tokens/v1; }
capture() {
  local out
  out=$(readings 2>&1) || die "readings-$1" "$out"
  printf '%s\n' "$out" > "$W/$1"
}

driver fixture
out=$(timeout 30s aos-boot "$R" 2>&1) || die boot "$out"
out=$(timeout 30s aos req "$R" kernel exec --name L --log L.log "$H/src/llm" 2>&1) || die exec-L "$out"
ready || die ready-L 'The llm kernel did not answer status.'
out=$(timeout 30s aos req "$L" llm readings 2>&1); rc=$?
if [ "$rc" = 2 ] && [[ "$out" == *llm.tokens/v1* ]]; then
  pass=$((pass+1)); echo 'PASS bare readings names llm.tokens/v1'
else
  fail=$((fail+1)); echo 'FAIL bare readings names llm.tokens/v1'
  printf '  | want exit 2 and llm.tokens/v1; got exit %s\n' "$rc"
  printf '%s\n' "$out" | sed 's/^/  | /'
fi
out=$(readings 2>&1) || die empty-readings "$out"
if [ -z "$out" ]; then pass=$((pass+1)); echo 'PASS no readings before the ledger exists'
else fail=$((fail+1)); echo 'FAIL no readings before the ledger exists'; printf '%s\n' "$out" | sed 's/^/  | /'; fi

# Seed the same series with a real zero-usage call so the first snapshot exists.
out=$(call 0 0 2>&1) || die seed-call "$out"
capture before
out=$(call 10 20 2>&1) || die fake-call "$out"
capture after
out=$(timeout 30s aos req "$R" kernel kill L 2>&1) || die kill-L "$out"
out=$(timeout 30s aos req "$R" kernel start L 2>&1) || die restart-L "$out"
ready || die ready-restarted-L 'The restarted llm kernel did not answer status.'
capture restarted
rm -rf "$L/llm/ledger" || die remove-ledger 'Could not remove the scratch ledger.'
out=$(call 10 20 2>&1) || die reset-call "$out"
capture reset
driver live

usage_call() {
  printf '{"history":[{"role":"user","text":"%s"}]}\n' "$2" | timeout 30s aos req "$L" llm call --model fake --from "$1"
}
out=$(usage_call cached 'usage 7 3 cache_read=9 cache_write=4' 2>&1) || die cached-call "$out"
out=$(usage_call plain 'usage 7 3' 2>&1) || die plain-call "$out"

# Never sent: refused by a limit, dropped while waiting, a model that cannot be started. Dropped while the model works on it: sent.
echo '[{"cost": "stdin", "who": "refused", "per": "call", "max": 0, "then": "refuse"}]' > "$L/llm/limits.json"
out=$(printf '{"history":[{"role":"user","text":"hello"}]}\n' | timeout 30s aos req "$L" llm call --model fake --from refused 2>&1); rc=$?
[ "$rc" = 5 ] || die refused-call "want exit 5, got $rc: $out"
rm -f "$L/llm/limits.json"
# queued STATE FROM PID OUT: wait for that caller's call in that state, drop it, and want its caller to get 5.
queued() {
  local n= i rc
  for i in $(seq 100); do
    n=$(timeout 2s aos req "$L" llm queue 2>/dev/null | awk -F '\t' -v s="$1" -v f="$2" '$2 == s && $5 == f { print $1 }')
    [ -n "$n" ] && break
    sleep 0.1
  done
  [ -n "$n" ] || die "$2-queue" "$(cat "$4")"
  out=$(timeout 30s aos req "$L" llm drop "$n" 2>&1) || die "$2-drop" "$out"
  wait "$3"; rc=$?
  [ "$rc" = 5 ] || die "$2-call" "want exit 5, got $rc: $(cat "$4")"
}
out=$(timeout 30s aos req "$L" llm hold 2>&1) || die hold "$out"
printf '{"history":[{"role":"user","text":"hello"}]}\n' | timeout 30s aos req "$L" llm call --model fake --from held > "$W/held.out" 2>&1 &
queued waiting held "$!" "$W/held.out"
out=$(timeout 30s aos req "$L" llm go 2>&1) || die go "$out"
printf '{"history":[{"role":"user","text":"slow 20"}]}\n' | timeout 30s aos req "$L" llm call --model fake --from dropped > "$W/dropped.out" 2>&1 &
queued running dropped "$!" "$W/dropped.out"
# Last: it changes the model list, so L starts again.
printf '{"models": [{"name": "gone", "llm": ["%s"], "flags": []}]}\n' "$W/no-such-model" > "$L/llm/conf.json"
out=$(timeout 30s aos req "$R" kernel kill L 2>&1) || die kill-L-gone "$out"
out=$(timeout 30s aos req "$R" kernel start L 2>&1) || die start-L-gone "$out"
ready || die ready-L-gone 'The llm kernel did not answer status.'
out=$(printf '{"history":[{"role":"user","text":"hello"}]}\n' | timeout 30s aos req "$L" llm call --model gone --from gone 2>&1); rc=$?
[ "$rc" = 1 ] || die gone-call "want exit 1, got $rc: $out"
capture unsent
driver unsent
finish
