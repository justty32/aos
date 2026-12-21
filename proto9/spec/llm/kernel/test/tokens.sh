#!/usr/bin/env bash
# Checks reply usage, ledger appends, caller names, and fresh daily totals including a malformed line.
. "$AOS_SPEC/test/check.sh"
begin "${TL_KERNEL:-}"
save_ledger
get_model
get_preset
body='{"history":[{"role":"user","text":"usage 7 3"}],"agent":"fixture-agent"}'
out=$(call "$preset" --from "$tag") || fail 'call with usage'
python3 -c 'import json,sys; u=json.loads(sys.argv[1])["usage"]; assert (u["in"], u["out"]) == (7,3)' "$out" || fail 'reply usage'
cp -a "$ledger_dir" "$tmp/first" || fail 'copy first append'
body='{"history":[{"role":"user","text":"nousage"}],"agent":"'"$tag"'"}'
out=$(call --model "$model") || fail 'call without usage'
python3 -c 'import json,sys; assert "usage" not in json.loads(sys.argv[1])' "$out" || fail 'reply invented usage'
body='{"history":[{"role":"user","text":"Fixture text."}],"tl_rc2":true}'
out=$(call --model "$model" --from "$tag"); rc=$?
[[ $rc == 2 && $out == *'fake-llm: unknown model'* ]] || fail 'upstream 2 not passed back with its explanation'
cp -a "$ledger_dir" "$tmp/before-invalid" || fail 'copy ledger before invalid call'
body='{"history":[],"agent":123}'
call --model "$model" >/dev/null 2>&1; [[ $? == 2 ]] || fail 'invalid call not refused'
diff -r "$tmp/before-invalid" "$ledger_dir" || fail 'invalid call changed the ledger'
python3 - "$tmp" "$ledger_dir" "$tag" "$preset" "$preset_model" "$model" <<'PY' || fail 'wrong ledger append, entries or totals'
from pathlib import Path
import json, os, re, subprocess, sys
work, ledger, tag, preset, base, model = sys.argv[1:]
work, ledger = Path(work), Path(ledger)

def diff_append(old, now):
    for p in old.glob('*'):
        assert (now / p.name).read_bytes().startswith(p.read_bytes()), p.name
    rows = []
    for p in sorted(now.iterdir()):
        orig = old / p.name
        for line in p.read_bytes()[orig.stat().st_size if orig.exists() else 0:].splitlines():
            d = json.loads(line)
            assert d['t'].startswith(p.name + 'T') and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', d['t']), d
            assert d['sec'] >= 0 and 'Fixture text.' not in str(d), d
            rows.append(tuple(d[k] for k in ('from', 'preset', 'model', 'in', 'out', 'rc')))
    return rows

assert diff_append(work / 'saved/ledger', work / 'first') == [(tag, preset, base, 7, 3, 0)]
assert diff_append(work / 'first', ledger) == [(tag, None, model, None, None, 0), (tag, None, model, None, None, 2)]

def tokens(day):
    return subprocess.check_output(['aos', 'req', os.environ['AOS_OBJ'], 'llm', 'tokens', '--day', day], text=True).splitlines()

for p in sorted(ledger.iterdir()):
    groups = {}
    for line in p.read_text().splitlines():
        d = json.loads(line)
        g = groups.setdefault((d['model'], d['from']), [0, 0, 0])
        g[0] += 1
        g[1] += d['in'] or 0
        g[2] += d['out'] or 0
    rows = ['\t'.join(map(str, (*k, *g))) for k, g in groups.items()]
    total = '\t'.join(map(str, ('total', '-', *(sum(v) for v in zip(*groups.values())))))
    before = tokens(p.name)
    assert sorted(before[:-1]) == sorted(rows) and before[-1] == total, before
    with p.open('a') as f:
        f.write('not JSON\n')
    assert tokens(p.name) == before[:-1] + [os.environ['BAD_LINES'], total]
PY
