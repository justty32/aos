Build sheet part 2 for line cost-step1-1222: the lib API, the money and time types, and the decl checks of resource-framework step 1.

# Build sheet, part 2

← [build-sheet.md](build-sheet.md)

## Lib API `proto9/lib/base/aos_stat.py`

Pure stdlib (`json`, `os`, `subprocess`, `decimal`, `re`). Imports no other aos module. No clock, no network; the only I/O is `load` reading `type.json` and `ops` running programs.

```
KINDS, OPS, ORDERS, PROGRAMS = ('.add', '.sub', '.merge', '.compare', '.scalar', '.convert')
class OpError(Exception): reason, missing (list), frm, to, detail; .reply() -> dict (only non-empty keys, 'from' for frm); .code -> 1 or 2
class Broken(Exception): detail
load(type_dir) -> dict                      read and validate type.json; OpError('invalid', detail=...) when bad
check_type(t) -> None                       validate a descriptor dict; OpError invalid
check(t, stat) -> None                      validate an operand
add(t, a, b) / sub(t, earlier, later) / merge(t, items) -> stat
merge_by(t, items, by) -> [stat]            groups by the labels in by (first-seen order), drops other labels; a keep label not in by -> invalid
compare(t, a, b, inputs=None) -> order      declared rule; unsupported when none
scalar(t, a, inputs=None) -> {number, unit} declared rule; unsupported when none
diff(t, earlier, later, sub_fn=None) -> diff result or None
    None when: format/series/epoch differ, at out of order (earlier.at > later.at), or a counter went down.
    A counter null/absent on either side gives null in the result. Then sub (sub_fn if given).
ops(type_dir, timeout=5) -> Bound           Bound.t, .dir, .timeout; methods add(a,b,inputs=None), sub(earlier,later,inputs=None),
    merge(items,inputs=None), compare(a,b,inputs=None), scalar(a,inputs=None), convert(a,to,inputs=None), diff(earlier,later,inputs=None)
    A program in the folder wins, else the rule, else unsupported, in the failure order above.
run_sample(bound, sample) -> ''|why         one samples.json item through bound
scalar_law(bound, sample) -> ''|why         for a compare sample answered bigger or smaller: scalars of a and b (skip when scalar is
    unsupported, missing, or units differ) must not contradict it
part(assessment, when, fmt, event=None) -> [value]   when in start rate run overall: [cost[when][fmt]] or [];
    when == 'event': with event, [cost.event[event][fmt]] or []; without, that format's value of every event, in key order
match(offered, managed) -> [interface]      interfaces {"format","via"} in both lists, offered's order, no duplicates
limit_reading(row, used, cand=None) -> number|None   used[row['cost']] (+ cand[row['cost']] when cand given); None when null/absent
claim_path(path, is_dir) -> str             X/cost.json, or dirname(F)/.F.cost.json; no I/O
```

Every function used across modules documents inputs, return value and failures in a docstring (py/main.md).

## money (`cost.money/v1`)

`type.json`: `amount` counter, `decimal: 6`; `currency` label, `keep: true`; `compare` on `["amount"]`; no declared scalar; `to` `{"cost.money/v1": {"inputs": {"currency": {"required": true}, "rate": {"required": true}}}}`. `inputs.currency` is the target currency code (string); `inputs.rate` is a plain number, units of the target per one unit of the source, > 0.
`.scalar`: `{"number": amount, "unit": currency}`; amount or currency null/absent → exit 1 missing. `.convert`: `to` other than `cost.money/v1` → exit 1 no_conversion; rate/currency absent → exit 1 missing; rate not a number > 0 or currency not a non-empty string → exit 2 invalid; else amount × rate rounded to 6 places half to even, currency = inputs.currency. Currency codes are free text (ISO 4217 suggested in the readme as an example, not checked).

## time (`cost.time/v1`)

`type.json`: `sec` counter, unit `s`; compare on `["sec"]`; scalar `{"unit": "s", "sum": ["sec"]}`; `to` `{"cost.money/v1": {"inputs": {"rate": {"format": "cost.hourly/v1", "required": true}}}}`.
`.convert`: amount = sec / 3600 × rate.value.amount, rounded to 6 places half to even, currency = rate.value.currency. Bad rate shape → exit 2 invalid; sec null/absent → exit 1 missing `a.value.sec`.
`cost.hourly/v1` (page `cost/hourly.md`): `{"format": "cost.hourly/v1", "value": {"amount": <money per hour, decimal 6>, "currency": <code>}}`. What the user's hour is worth is one producer of such a value; proto9 has none today. An input format has no `type.json` and is never run.

## decl checks

All Python, executable, one output line per check (`<heading it checks>: pass` or `: fail <why>`), exit 0 only when all pass, well within 2000 ms. They find the lib by walking up from their own real path until `lib/base/aos_stat.py` exists (repo `proto9/lib/base`, installed `$D/lib/base` since the spec is installed at `$D/iface`); not found → one fail line, exit 1.
- `type/decl/check-type` (X = `$AOS_OBJ`, a type folder): type.json loads; each dot program present is executable; samples.json is an array of valid items; every sample passes `run_sample`; every compare sample passes `scalar_law`.
- `money/decl/check-money`, `time/decl/check-time` (X a folder claiming that type): X/type.json `format` is the type's name and its field markers match (money: amount decimal 6, currency keep); Y's own `samples.json` (`$AOS_SPEC/samples.json`) all pass against `ops(X)`; then the contract sub-check `"$AOS_DECL_CHECKER" "$AOS_OBJ" --spec "$AOS_SPEC/../type"` exits 0 (skip with a pass line naming the skip when `AOS_DECL_CHECKER` is unset).
