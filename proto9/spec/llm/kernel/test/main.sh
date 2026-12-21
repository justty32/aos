#!/usr/bin/env bash
# Checks one complete reply, preset overrides, unchanged extra input, and handling of upstream exits 1 and 3.
. "$AOS_SPEC/test/check.sh"
begin "${TL_KERNEL:-}"
save_ledger
get_preset
models=$(l models) || fail 'list models'
other=$(printf '%s\n' "$models" | awk -F '\t' -v p="$preset_model" '$1 != p {print $1; exit}')
[[ -n $other ]] || fail 'fixture needs a second model'
body='{"system":"Fixture system.","history":[{"role":"user","text":"show args","extra":3}],"tools":[],"extra":"'"$tag"'"}'
base=$(call "$preset") || fail 'preset call failed'
over=$(call "$preset" --model "$other" --temperature 0.6) || fail 'override call failed'
python3 - "$base" "$over" <<'PY' || fail 'wrong flags or not one JSON reply'
import json, sys
for reply, temp in zip(sys.argv[1:3], (0.2, 0.6)):
    text = json.loads(reply)['text']
    assert text.startswith('args='), text
    args = text.removeprefix('args=').split()
    flags = dict(zip(args[::2], args[1::2]))
    assert float(flags['--temperature']) == temp and float(flags['--top-p']) == 0.9, flags
PY
body='{"history":[{"role":"user","text":"park"}],"extra":"'"$tag"'"}'
printf '%s' "$body" | "$TL_FAKE" > "$tmp/want"; rc=$?
[[ $rc == 3 ]] || fail 'fixture fake did not return 3'
call --model "$other" > "$tmp/park"; rc=$?
[[ $rc == 3 ]] && cmp -s "$tmp/want" "$tmp/park" || fail 'exit 3 or its stdout was not passed through'
body='{"history":[{"role":"user","text":"llmfail"}],"extra":"'"$tag"'"}'
out=$(call --model "$other"); rc=$?
[[ $rc == 1 && $out == *"$other"* && $out == *'exit 1'* && $out == *'fake-llm: asked to fail'* ]] || fail 'upstream failure lacks the model, code or output'
python3 - "$TL_SENT" "$preset_model" "$other" "$tag" <<'PY' || fail 'upstream input changed, went to the wrong model, or was sent more than once'
from collections import Counter
from pathlib import Path
import json, sys
sent, first, other, tag = sys.argv[1:]
seen = Counter()
for f in Path(sent).iterdir():
    d = json.loads(f.read_text())
    if d.get('extra') != tag:
        continue
    msg = d['history'][0]['text']
    seen[f.name.rsplit('.', 1)[0], msg] += 1
    if msg == 'show args':
        assert d == {'system': 'Fixture system.', 'history': [{'role': 'user', 'text': msg, 'extra': 3}], 'tools': [], 'extra': tag}, d
assert seen == {(first, 'show args'): 1, (other, 'show args'): 1, (other, 'park'): 1, (other, 'llmfail'): 1}, seen
PY
