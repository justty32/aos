Build sheet for line cost-step1-1222: the exact files, shapes and lib API of resource-framework step 1, fixed by the lead so the writers working in parallel agree.

# Build sheet: resource framework step 1

Sources, in this order of authority: this sheet, then `thinking/2026-12/22/resource-framework-1222/plan.md` "Step 1" and "Amendments", then `design.md`. The user decided: shared spec home `proto9/spec/cost/`, type names dotted with `/vN` (`llm.tokens/v1`), claim file `cost.json` (single file `F`: hidden sibling `.F.cost.json`). Facts about today's code: `work/facts-a.md`, `work/facts-b.md`.

Ground rules for every writer: English. No behaviour change to anything existing. Spec pages follow `proto9/spec/spec/` (first line one sentence, one `#`, `← [..](../readme.md)` line, no numbered lists, links only same folder / one up / one down, other specs as `aos-spec/<path>` without link, readme ≤ 4 KB ending in `## Contents` listing every item incl. `type.json`, `samples.json`, dot programs and `decl/`; other pages ≤ 8 KB). Code follows `proto9/spec/impl/main.md` and `impl/py/main.md` (first line one sentence after the shebang, ≤ 900 lines / 24 KB, lines ≤ 200 chars, stdlib only, named exit-code constants, English messages, `main(argv)` + `sys.exit(main(sys.argv[1:]))` in entries).

## Files

```
proto9/spec/readme.md                 + one Contents row for cost/ between proc/ and llm/
proto9/spec/cost/readme.md            intro, Why, Contents (type/, claim/, money/, hourly.md, time/)
proto9/spec/cost/hourly.md            input format cost.hourly/v1
proto9/spec/cost/type/readme.md       intro, Contents, runnable files line (decl/check-type)
proto9/spec/cost/type/main.md         type.json, kinds, declared rules, programs and wire, failures, purity, inputs, conversion
proto9/spec/cost/type/main-detail.md  only if main.md passes 8 KB: exact reply keys, failure order, samples.json
proto9/spec/cost/type/stat.md         branch: stat, snapshot, diff and continuity, readings <format>, bare readings
proto9/spec/cost/type/decl/check-type executable Python
proto9/spec/cost/claim/readme.md (+ main.md if > 4 KB)  assessment, timing keys, self-claim files, measurers, the match
proto9/spec/cost/money/{readme.md,type.json,.scalar,.convert,samples.json,decl/check-money}
proto9/spec/cost/time/{readme.md,type.json,.convert,samples.json,decl/check-time}
proto9/spec/impl/std/limit/main.md    line 13 sentence replaced (below)
proto9/spec/impl/std/limit/ways.md    one line added to "A cost interface" (below)
proto9/lib/base/aos_stat.py           the lib
proto9/lib/README.md                  add aos_stat to the base/ row
proto9/test/misc/p-cost.sh            harness with a Python driver; fixtures made in $W at run time
```

`limit/main.md` line 13 becomes: `- Each cost keeps its own unit; combine costs only through declared conversions with named inputs, and keep the raw readings.`
`ways.md`, last bullet of "A cost interface", new: `- Typed readings, one format per word (`readings <format>`), are in aos-spec/cost/type stat.md.`

## Shapes

- **Stat**: `{"format": "<name>", "value": {<field>: <value>}}`. Label values are strings or `null`; other kinds are JSON numbers (not booleans) or `null`.
- **Snapshot**: a stat plus `"series"` (string), `"epoch"` (string), `"at"` (UTC text `YYYY-MM-DDTHH:MM:SS[.fff]Z`, compared as text).
- **Diff result**: `{"format", "from": <earlier at>, "to": <later at>, "value"}`.
- **type.json** keys, nothing else allowed at the top: `format` (required, `^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+/v[0-9]+$`), `fields` (required, non-empty; each `{"kind": one of counter gauge peak last floor label, "unit"?: string, "keep"?: true (label only), "decimal"?: int 0..18 (non-label only)}`), `compare`? `{"fields": [non-label names]}`, `scalar`? `{"unit": string, "sum": [non-label names]}`, `inputs`? `{<op>: {<name>: <input decl>}}` with `<op>` one of add sub merge compare scalar convert, `to`? `{<format>: {"inputs"?: {<name>: <input decl>}}}`. Input decl: `{"required": bool, "format"?: string}`. When an input decl names a `format`, the input value passed is `{"format": <that>, "value": {...}}`; without one, a plain JSON value the type's readme describes.
- **Program request** on stdin, one JSON object; `inputs` always present (`{}` when none): `.add {a,b,inputs}`, `.sub {earlier,later,inputs}`, `.merge {items,inputs}`, `.compare {a,b,inputs}`, `.scalar {a,inputs}`, `.convert {a,to,inputs}`. Operands are stats. Run with no arguments, cwd = the type folder, default timeout 5 s.
- **Program reply** on stdout, one JSON object. Exit 0: one stat (add, sub, merge, convert); compare `{"order": "smaller"|"equal"|"bigger"|"incomparable"}`; scalar `{"number": n, "unit": s}`. Exit 1: `{"reason": "missing"|"unsupported"|"no_conversion", ...}`; exit 2: `{"reason": "invalid", ...}`. Optional keys `missing` (list of paths like `a.value.out`, `inputs.price`), `from`, `to`, `detail`. Anything else (not one object, other exit, reason not allowed for that exit, timeout, not executable) is broken.
- **samples.json**: a JSON array; each item `{"op": <one of the six>, "request": <request as above, inputs may be left out>, "exit": 0|1|2, "reply": {...}}`, optional `"note"`. Exit 0: the reply must equal the actual reply exactly (JSON equality, numbers by value). Exit 1 or 2: every key in the expected reply must equal the actual one (the actual may have more, e.g. `detail`).

## Rules (lib, when no program)

Kinds, per design §2 table: counter and gauge: sub later−earlier, add sum, merge sum. peak: sub drops the field, add and merge larger. last: sub later, add the later (b), merge drops it. floor: sub drops, add and merge smaller. label: must be equal in all three, else invalid with `detail` naming the label.
- In add, sub, merge: `null` on either side gives `null`; a number field absent on one side is treated as `null`; absent on all sides stays absent. A label absent on one side and present on the other is unequal. Fields not in the descriptor are dropped from the result. Merge of an empty list is invalid.
- `decimal: N`: operands read as `Decimal(repr(x))` (ints `Decimal(x)`), result quantized to N places ROUND_HALF_EVEN and written as a float. Other numbers use plain Python arithmetic.
- compare (declared): first collect holes: every listed field and every label field of the descriptor, on both sides, `null` or absent → `missing` with all paths (`a.value.x`, `b.value.x`). Then any label unequal → `incomparable`. Then the listed fields one by one (decimal fields compared as Decimal, unrounded): all equal → equal; some smaller and none bigger → smaller; some bigger and none smaller → bigger; both → incomparable.
- scalar (declared): holes in the summed fields → missing; else `{"number": sum, "unit": rule unit}` (decimal fields summed as Decimal, result rounded to the largest `decimal` among them).
- convert has no rule: only a program.

## Failure order (lib, for every operation through `ops`)

1. Operands that fail `check` (wrong format, value not an object, wrong JSON type in a field) → invalid, exit-2 meaning.
2. convert only: `to` not under the descriptor's `to` → `no_conversion` with `from` and `to`, even if `.convert` exists.
3. Neither program nor rule → `unsupported`.
4. Required inputs absent (from `inputs.<op>` and, for convert, `to.<target>.inputs`) → `missing` with `inputs.<name>` paths.
5. Run the program, or the rule (which may itself say `missing`).
The lib never falls back to the rule when a program breaks, and fills in no input.

The lib API, money, time and the decl checks are in [build-sheet-api.md](build-sheet-api.md).
