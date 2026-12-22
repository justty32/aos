#!/usr/bin/env bash
# p-concept.sh checks the cost concept checks and the stat value check on shipped types and broken fixtures.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init concept "$1" "$2"
OK=0
MISFIT=1

has_verdict() {
  local check=$1 code=$2 output=$3 verdict
  if [ "$code" = "$OK" ]; then verdict=ok; else verdict=fail; fi
  grep -Fq -- "$verdict"$'\t'"$check"$'\texit '"$code"$'\t' <<<"$output"
}

# Match actual exit lines so a timeout cannot stand in for a concept misfit.
fit() {
  local name=$1 want=$2 subject=$3 spec=$4 check=$5 prerequisite=${6:-} own=${7:-$2} prerequisite_rc=${8:-$OK} out rc
  out=$(timeout 20s "$DECL_CHECK" "$subject" --spec "$spec" 2>&1)
  rc=$?
  if [ "$rc" = "$want" ] && has_verdict "$check" "$own" "$out" &&
     { [ -z "$prerequisite" ] || has_verdict "$prerequisite" "$prerequisite_rc" "$out"; }; then
    pass=$((pass+1)); printf 'PASS %s\n' "$name"
  else
    fail=$((fail+1)); printf 'FAIL %s\n  | wanted exit %s from %s and exit %s overall; checker exited %s\n' "$name" "$own" "$check" "$want" "$rc"
    if [ -n "$prerequisite" ]; then printf '  | wanted exit %s from prerequisite %s\n' "$prerequisite_rc" "$prerequisite"; fi
    printf '%s\n' "$out" | sed 's/^/  | /'
  fi
}

setup_failed() {
  fail=$((fail+1)); printf 'FAIL fixture setup: %s\n' "$1"
  finish
  exit "$MISFIT"
}

C=$H/spec/cost
S=$C/concept
MONEY=$C/money
TIME=$C/time
TOKENS=$H/spec/llm/costs/tokens
SCOPE=$H/spec/agent/eca/kernel/costs/scope
mkdir -p "$W" || setup_failed 'cannot make work folder'
F=$(mktemp -d "$W/concept.XXXXXXXX") || setup_failed 'cannot make fixture folder'

fit money-comparable "$OK" "$MONEY" "$S/comparable" decl/check-comparable
fit money-addable "$OK" "$MONEY" "$S/addable" decl/check-addable
fit money-subtractable "$OK" "$MONEY" "$S/subtractable" decl/check-subtractable
fit money-scalar "$OK" "$MONEY" "$S/scalar" decl/check-scalar
fit money-be-money "$OK" "$MONEY" "$S/be-money" decl/check-be-money
fit money-not-be-time "$MISFIT" "$MONEY" "$S/be-time" decl/check-be-time decl/type.json#/requires/0

fit time-comparable "$OK" "$TIME" "$S/comparable" decl/check-comparable
fit time-addable "$OK" "$TIME" "$S/addable" decl/check-addable
fit time-subtractable "$OK" "$TIME" "$S/subtractable" decl/check-subtractable
fit time-scalar "$OK" "$TIME" "$S/scalar" decl/check-scalar
fit time-be-money "$OK" "$TIME" "$S/be-money" decl/check-be-money
fit time-be-time "$OK" "$TIME" "$S/be-time" decl/check-be-time

fit tokens-comparable "$OK" "$TOKENS" "$S/comparable" decl/check-comparable
fit tokens-addable "$OK" "$TOKENS" "$S/addable" decl/check-addable
fit tokens-subtractable "$OK" "$TOKENS" "$S/subtractable" decl/check-subtractable
fit tokens-scalar "$OK" "$TOKENS" "$S/scalar" decl/check-scalar
fit tokens-be-money "$OK" "$TOKENS" "$S/be-money" decl/check-be-money
fit tokens-not-be-time "$MISFIT" "$TOKENS" "$S/be-time" decl/check-be-time decl/type.json#/requires/0

fit scope-comparable "$OK" "$SCOPE" "$S/comparable" decl/check-comparable
fit scope-addable "$OK" "$SCOPE" "$S/addable" decl/check-addable
fit scope-subtractable "$OK" "$SCOPE" "$S/subtractable" decl/check-subtractable
fit scope-not-scalar "$MISFIT" "$SCOPE" "$S/scalar" decl/check-scalar decl/comparable.json#/requires/0
fit scope-not-be-money "$MISFIT" "$SCOPE" "$S/be-money" decl/check-be-money decl/type.json#/requires/0
fit scope-not-be-time "$MISFIT" "$SCOPE" "$S/be-time" decl/check-be-time decl/type.json#/requires/0

cp -a "$TIME" "$F/no-compare" && cp -a "$TIME" "$F/asym" && cp -a "$SCOPE" "$F/labels-only" &&
  cp -a "$MONEY" "$F/no-scalar" && cp -a "$TOKENS" "$F/no-convert-sample" && cp -a "$TIME" "$F/bad-reply" ||
  setup_failed 'cannot copy type folders'

python3 -I - "$F" <<'PY' || setup_failed 'cannot write fixture data'
import json
from pathlib import Path
import sys

OK = 0


def read(path):
    with path.open(encoding='utf-8') as stream:
        return json.load(stream)


def write(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def remove_samples(path, op, success_only=False):
    samples = read(path)
    kept = [sample for sample in samples
            if not (sample['op'] == op and (not success_only or sample['exit'] == OK))]
    if len(kept) == len(samples):
        raise ValueError(f'{path}: no {op} samples to remove')
    write(path, kept)


def main(argv):
    """Write the changed descriptors, samples, and values in the scratch fixtures."""
    root = Path(argv[0])
    path = root / 'no-compare/type.json'
    desc = read(path)
    del desc['compare']
    write(path, desc)
    remove_samples(root / 'no-compare/samples.json', 'compare')

    # The forward sample agrees with the scalar and the program; reversing it does not.
    path = root / 'asym/samples.json'
    samples = read(path)
    for sample in samples:
        if sample['op'] == 'compare' and sample['exit'] == OK:
            req = sample['request']
            if req['a']['value']['sec'] > req['b']['value']['sec']:
                req['a'], req['b'] = req['b'], req['a']
            sample['reply'] = {'order': 'smaller'}
    write(path, samples)

    label = {'format': 'fixture.label/v1', 'value': {'model': 'm'}}
    write(root / 'labels-only/type.json', {'format': label['format'], 'fields': {'model': {'kind': 'label'}}})
    write(root / 'labels-only/samples.json', [
        {'op': 'merge', 'request': {'items': [label, label]}, 'exit': OK, 'reply': label},
    ])

    (root / 'no-scalar/.scalar').unlink()
    remove_samples(root / 'no-scalar/samples.json', 'scalar')
    remove_samples(root / 'no-convert-sample/samples.json', 'convert', success_only=True)

    for name, fmt, sec in (('valid', 'cost.time/v1', 3), ('wrong-sec', 'cost.time/v1', '3'), ('wrong-format', 'cost.money/v1', 3)):
        write(root / f'{name}.json', {'format': fmt, 'value': {'sec': sec}})
    return OK


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
PY

cat >"$F/asym/.compare" <<'SH' || setup_failed 'cannot write asymmetric compare'
#!/bin/sh
# Answers smaller regardless of operand order.
printf '%s\n' '{"order":"smaller"}'
SH
cat >"$F/bad-reply/.convert" <<'SH' || setup_failed 'cannot write invalid money reply'
#!/bin/sh
# Answers with a money stat whose amount is not a number.
printf '%s\n' '{"format":"cost.money/v1","value":{"amount":"x","currency":"USD"}}'
SH
chmod +x "$F/asym/.compare" "$F/bad-reply/.convert" || setup_failed 'cannot mark fixture programs executable'

fit no-compare "$MISFIT" "$F/no-compare" "$S/comparable" decl/check-comparable decl/type.json#/requires/0
# Scalar's own operation still works; its comparable prerequisite rejects this type.
fit scalar-needs-compare "$MISFIT" "$F/no-compare" "$S/scalar" decl/check-scalar decl/comparable.json#/requires/0 "$OK" "$MISFIT"
fit asymmetric-compare "$MISFIT" "$F/asym" "$S/comparable" decl/check-comparable decl/type.json#/requires/0
fit labels-only-not-addable "$MISFIT" "$F/labels-only" "$S/addable" decl/check-addable decl/type.json#/requires/0
fit no-scalar "$MISFIT" "$F/no-scalar" "$S/scalar" decl/check-scalar decl/comparable.json#/requires/0
fit no-successful-conversion-sample "$MISFIT" "$F/no-convert-sample" "$S/be-money" decl/check-be-money decl/type.json#/requires/0
fit bad-converted-value "$MISFIT" "$F/bad-reply" "$S/be-money" decl/check-be-money

AOS_COST_TYPE="$TIME" fit valid-time "$OK" "$F/valid.json" "$C/type/value" decl/check-value
AOS_COST_TYPE="$TIME" fit bad-sec "$MISFIT" "$F/wrong-sec.json" "$C/type/value" decl/check-value
AOS_COST_TYPE="$TIME" fit bad-format "$MISFIT" "$F/wrong-format.json" "$C/type/value" decl/check-value
unset AOS_COST_TYPE
fit no-value-type "$MISFIT" "$F/valid.json" "$C/type/value" decl/check-value
finish
