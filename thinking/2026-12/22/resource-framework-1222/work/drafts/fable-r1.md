fable's round 1 draft for resource-framework-1222: a cost type is one spec folder that carries its own operations, with money and time as hubs reached by one declared hop.

# fable r1: cost types as specs

## 1. Summary

Yesterday's "resource format" and "resource object" become one thing, a **cost type**: a spec folder with a data file and, where needed, operation programs. The op set grows from add/sub/merge to add, sub, merge, **compare, scalar, convert**. The kind table stays as the default for a type that ships no program. **Money** and **time** are hubs; other types declare a conversion to them. The lib converts only to a target the caller names, in one hop. What varies (prices, what an hour is worth) is passed in as readings. Stats, snapshots, diff, assessments, measurers and the match are kept. His words settle forks B and D; A and C stay.

## 2. Cost type as a spec

One folder, e.g. `spec/llm/costs/tokens/`. A caller is handed its path. It holds:

- `readme.md`: what one unit means and how it is counted.
- `type.json`: name, fields, own scalar unit, conversion targets.
- `.add .sub .merge .compare .scalar .convert`: optional programs. Where one is missing the lib uses the default from the kinds, or answers "unsupported".
- `decl/`: executable checks that run sample operands against expected results.

**Calling convention**, the same for all six: no words; one JSON object on stdin, one on stdout. Exit 0 answered; 1 cannot answer, with `{"cannot":"unsupported"|"missing"|"no-conversion","missing":[...]}` on stdout; 2 bad input. Operands and results are stats `{"format","value"}`. Varying inputs come under `with` (§5).

| program | stdin | stdout on 0 |
|---|---|---|
| `.add` | `{"a","b"}` | `{"stat"}` |
| `.sub` | `{"earlier","later"}` | `{"stat"}` |
| `.merge` | `{"items":[...]}` | `{"stat"}` |
| `.compare` | `{"a","b","with"}` | `{"order":"smaller"\|"equal"\|"bigger"\|"incomparable"}` |
| `.scalar` | `{"stat","with"}` | `{"number","unit"}` |
| `.convert` | `{"stat","to","with"}` | `{"stat","via":{"from","with"}}` |

- `compare`: "incomparable" is an answer (exit 0), not a failure. Default from kinds: labels equal, then field by field; mixed directions are incomparable.
- `scalar`: one number in the type's **own** declared unit, for sorting and picking; it must agree with `compare`. A number in money is `convert`, then money's `scalar`.
- `convert`: only to formats listed under `to`. `via` echoes the inputs used.

**Example, LLM tokens.** Only `.convert` is a program.

```json
{"type":"llm/costs/tokens/1",
 "fields":{"calls":{"kind":"counter","unit":"call"},
  "in":{"kind":"counter","unit":"token"},"out":{"kind":"counter","unit":"token"},
  "sec":{"kind":"counter","unit":"s"},"model":{"kind":"label"}},
 "scalar":{"unit":"token","sum":["in","out"]},
 "to":{"cost/money/1":{"with":{"price":{"format":"llm/costs/price/1","required":true}}},
       "cost/time/1":{"with":{}}}}
```

To money, `.convert` multiplies `in` and `out` by the price of `model`. A stat merged across models has no `model`, so it answers `missing: ["stat.value.model"]`: convert the rows first, then add money.

## 3. Relation to yesterday's formats

- The kind table is a **shorthand**, kept: a type with `fields` and no programs gets add/sub/merge/compare from the kinds, in process, with no exec. A program overrides the default for its operation only.
- Yesterday's resource object is a cost type with programs. One noun replaces two.
- Yesterday's format file is `type.json`; dotted names (`eca.scope/1`) become spec paths plus `/N`.

## 4. Hubs and conversion

- **Hubs.** `spec/cost/money/` (`amount`, label `currency`) and `spec/cost/time/` (`sec`). A hub is an ordinary type that others agree to convert to; the lib does not know the word.
- **Declared.** A type lists its targets under `to`, each with the inputs it takes. N types need N converters.
- **One hop, named by the caller.** `convert(type, stat, to, with)` runs the source type's `.convert`; the lib never searches. Time → money is the time type's own `to`, taking an hour-value reading. A caller wanting tokens → time → money makes two calls and so sees both rates.
- **Cost in X against a limit in Y.** The kernel picks the unit, usually the limit's, converts X to Y (or both to a hub), then runs that type's `compare`.
- **Missing.** No `to` entry: exit 1, `{"cannot":"no-conversion","from":X,"to":Y}`. What that means (refuse, allow, ask) is the caller's rule.
- **Recorded.** Ledgers keep raw units. Conversion happens at compare time. A kernel that judged on a converted value records `via` beside its verdict, so the judgement can be replayed.
- **Rates are free.** A rate is an input, not part of the type. Whoever disagrees passes another reading or ships another type.

## 5. Purity and inputs

- An operation reads stdin and writes stdout: no clock, no network, no file outside its folder. Same input, same output.
- What varies is a **reading**, a stat in its own format: `llm/costs/price/1` (per-model prices, from the llm kernel or a file), `user/hour-value/1` (what the user's hour is worth now, from attention). "I am in a hurry" is a different reading, not a different function.
- The type declares inputs per target in `to.<target>.with`: name → `{format, required}`. The caller gathers them, by any means, and passes `"with":{"price":{stat}}`.
- Missing: exit 1, `{"cannot":"missing","missing":["with.price"]}`; a hole in the operand is named the same way. No default rate is built in, and `null` is never 0.

## 6. Claims on executables

- A folder object: `X/cost.json`, as yesterday.
- A bare executable `F`, an executable decl included: a sidecar `F.cost.json` beside it, read without running `F`. Inside a `decl/` folder every `.json` is read as a decl, so the decl reader needs one new rule: skip `*.cost.json`.

## 7. The aos-C walkthrough

`agent-alice-def.cost<be_money>() > 100 USD`:

1. Read `agent-alice-def/cost.json`; `part(claim, "overall")` gives type → value entries (no timing named means `overall`).
2. Read each type's `type.json`. If `to` has no `cost/money/1`, stop: this is data, so the compiler finds it without running anything.
3. Gather the declared `with` readings; `convert` each entry to money.
4. Money's `add` over the results. `100 USD` is `{"format":"cost/money/1","value":{"amount":100,"currency":"USD"}}`.
5. Money's `compare`; true when `bigger`. `incomparable` (two currencies) is an error, not false.

Error: `agent-alice-def cost: type agent/x/1 has no conversion to cost/money/1 (converts to: cost/time/1)`.

## 8. Spec format minimum

A cost type needs a data file with fixed name and keys, programs with fixed names and one stdin/stdout shape, and a check that samples pass. Today's decl can do all three: the contract is one spec, `spec/cost/type/`, and each type's `decl/` sub-checks against it with `$AOS_DECL_CHECKER --spec`. The typed layer is that one spec, not a new mechanism. `/N` in the name is enough for versions now.

## 9. Changes to yesterday's design

- §1, §3–7 keep; format names become type paths. §2 change: `type.json` gains `scalar` and `to`; object form merged in.
- §8: add `compare`, `scalar`, `convert` (program if present, else kind default); `ops` goes.
- §10: "a shared currency" leaves the list; "a built-in rate, a conversion search, choosing the hub" join it.
- **A** update: `cost.json` stands (his word 成本); the bare executable is §6. **B** drop: ops live in the type's spec (第 755 段). **C** keep. **D** drop: values are plain JSON of a named type.

## 10. limits.json and migration

`limits.json` and `aoslimit.py` stay. The sentence becomes: "Each cost keeps its own unit. Different types are combined only through a conversion a type declares, with its inputs named; books keep raw units."

Steps: (1) `spec/cost/type`, money, time, lib ops; no behaviour change. (2) `llm/costs/tokens` and a price reading (proto9 has no price table). (3) `user/` attention type and an hour-value reading.

## 11. Forks for the user

1. **Comparing.** `.compare` with four answers (recommended): one call, "incomparable" sayable. `.bigger`, his word, yes/no: equal and incomparable need more calls.
2. **Home of the contract and hubs.** `spec/cost/` (recommended): one obvious place. `spec/kernel/`: his suggestion, but non-kernel readers use it. `spec/spec/`: mixes cost into spec-writing rules.
3. **A bare executable's claim.** Sidecar `F.cost.json` (recommended): beside the file; decl reader must skip it. One `cost.json` in the parent keyed by file name: no skip rule, claim apart from its file. None: become a folder.
4. **Request word** (yesterday's C): `readings` or `stat`.
