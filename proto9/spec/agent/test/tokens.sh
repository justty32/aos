# Checks token totals, missing usage, and usage delivered to hooks but not to history.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/check.sh"
setup "${AM_BRANCH:-}"
dirty=1
record_model --model fake
add_hook llm -- "$AM_HOOK" "$tmp"
add_hook llm_failed -- "$AM_HOOK" "$tmp"
a tokens -j > "$tmp/before" || fail 'read baseline usage'
usage='usage 12 3 cache_read=4 cache_write=2 fresh=6 turns=5 ctx=7 calls=9'
out=$(a ask -t 2 "$usage") || fail 'valid usage response'
equal "$out" "echo: $usage" 'valid usage reply'
a tokens -j > "$tmp/known" || fail 'read known usage'
a tokens > "$tmp/known-text" || fail 'read known usage text'
for text in nousage badusage; do
  out=$(a ask -t 2 "$text") || fail "$text should still answer"
  equal "$out" "echo: $text" "$text reply"
  a tokens -j > "$tmp/$text" || fail "read usage after $text"
done
a tokens > "$tmp/unknown-text" || fail 'read absent usage text'
out=$(a ask -t 2 llmfail); rc=$?
[[ $rc == 3 && $out == *'llm failed'* ]] || fail "failed model call exit $rc: $out"
id=$(line_id "$out") || exit 1
a tokens -j > "$tmp/failed" || fail 'read totals after failure'
a history ls -a -j > "$tmp/history" || fail 'read agent history'
a ctl cancel "$id" >/dev/null || fail 'drop stopped failed-call round'
out=$(a emit llm </dev/null); rc=$?
[[ $rc != 0 && $out =~ [[:alpha:]] ]] || fail 'emit llm did not refuse in English'
have_events() {
  local -a ok bad
  shopt -s nullglob; ok=("$tmp"/llm-*.json); bad=("$tmp"/llm_failed-*.json); shopt -u nullglob
  ((${#ok[@]} == 3 && ${#bad[@]} == 1))
}
poll have_events || fail 'wrong number of llm/llm_failed events'
python3 - "$tmp" "$AOS_OBJ" <<'PY' || fail 'usage accounting, rendering, events, or history disagree'
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
def read(k):
    return json.loads((root / k).read_text())
before, known, absent, invalid, failed = (read(k) for k in ('before', 'known', 'nousage', 'badusage', 'failed'))
u = {'in': 12, 'out': 3, 'cache_read': 4, 'cache_write': 2, 'fresh': 6, 'turns': 5, 'ctx': 7, 'calls': 9}
assert known['last'] == u
assert failed == invalid
base, tot = before['total'], known['total']
deltas = {'calls': 1, 'known': 1, 'cache_read': 4, 'cache_write': 2, 'fresh': 6, 'out': 3, 'in': 12}
assert tot == {k: base.get(k, 0) + d for k, d in deltas.items()}, tot
for n, unknown in enumerate((absent, invalid), 1):
    assert unknown['last'] is None and unknown['total'] == dict(tot, calls=tot['calls'] + n)
assert (root / 'known-text').read_text().splitlines()[0] == 'last\t12\t3\tcache read 4 write 2\tfresh 6\tturns 5\tctx 7'
t = invalid['total']
extra = f"cache read {t['cache_read']} write {t['cache_write']}\tfresh {t['fresh']}"
assert (root / 'unknown-text').read_text().splitlines() == [
    'last\t-\t-', f"total\t{t['calls']}\t{t['in']}\t{t['out']}\t{extra}", f"({t['calls'] - t['known']} calls without usage)"]
oks = [read(p.name) for p in root.glob('llm-*.json')]
assert len(oks) == 3 and [e['usage'] for e in oks if 'usage' in e] == [u]
bad, = (read(p.name) for p in root.glob('llm_failed-*.json'))
assert all(e['agent'] == sys.argv[2] and type(e['sec']) in (int, float) and e['sec'] >= 0 for e in [*oks, bad])
assert all('usage' not in json.loads(l) for l in (root / 'history').read_text().splitlines())
for p in root.glob('call-*.json'):
    assert all('usage' not in e for e in read(p.name)['request']['history'])
PY
