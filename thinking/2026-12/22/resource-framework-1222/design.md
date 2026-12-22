Merged design for resource-framework-1222, round 4: cost types as specs with six operations, money and time as hubs, three forks for the user.

# Resource framework: merged design, 12-22

## 1. Summary

Three questions, each usable alone: what can be done with a measurement (a **cost type**), what is measured about a proc (a **stat**), what is said about an exec (an **assessment**).

New since 12-21: a format and its resource object are one cost type, a spec folder with six operations (add, sub, merge, compare, scalar, convert). Money and time are hub types others convert to, one declared hop at a time. Operations are pure; prices and rates are passed in. No policy, discovery, enforcement or registry, and nothing says when a kernel uses it. Every part is optional. `limits.json` and `aoslimit.py` stay.

## 2. Cost type

A spec folder, e.g. `spec/llm/costs/tokens/`:

- `readme.md`: what one unit means and how it is counted.
- `type.json`: the descriptor: name, fields, declared rules, inputs, targets.
- `.add .sub .merge .compare .scalar .convert`: optional programs.
- `decl/`: checks against the cost contract (§12), run on sample operands.

```json
{"format":"llm.tokens/v1",
 "fields":{"model":{"kind":"label"},"calls":{"kind":"counter","unit":"call"},
  "in":{"kind":"counter","unit":"token"},"out":{"kind":"counter","unit":"token"}},
 "compare":{"fields":["in","out"]},
 "scalar":{"unit":"token","sum":["in","out"]},
 "to":{"cost.money/v1":{"inputs":{"price":{"format":"llm.price/v1","required":true}}}}}
```

**Kinds** give add, sub and merge with no program:

| kind | `sub(earlier, later)` | `add` (in sequence) | `merge` (side by side) |
|---|---|---|---|
| `counter` | later − earlier | sum | sum |
| `gauge` | later − earlier, signed | sum | sum |
| `peak` | none | larger | larger |
| `last` | later | the later one | none |
| `floor` | none | smaller | smaller |
| `label` | must be equal | must be equal | must be equal |

- A `label` is a string, other kinds are numbers. Unequal labels in add, sub or merge are exit 2 `invalid`, with `detail` naming the label. Grouping: §10.
- In these three, `null` means not measured and gives `null`; "none" means the field is left out.
- Fields not in the descriptor are ignored. `add` combines diffs or per-run rows, not gauge snapshots.
- A label may carry `"keep": true` (it is never dropped, §10). A number may carry `"decimal": N`: read through its shortest decimal text (never as a binary float), results rounded to N places half to even and written as a JSON number; a program rounds the decimal fields it produces; compare uses unrounded values.

**Declared rules.** Kinds give no ordering: a kind does not say whether more is worse. The descriptor may declare one without a program:

- `"compare":{"fields":[...]}`: the listed fields one by one; some up and some down is `incomparable`.
- `"scalar":{"unit","sum":[...]}`: the sum of the listed fields.

**Programs.** A program replaces the rule for its one operation. No words, one JSON object on stdin, one on stdout. Operands are stats (§3). Every request also has `inputs` (§6).

| program | request | reply on exit 0 |
|---|---|---|
| `.add` | `a`, `b` | a stat |
| `.sub` | `earlier`, `later` | a stat |
| `.merge` | `items` | one stat |
| `.compare` | `a`, `b` | `{"order":"smaller"\|"equal"\|"bigger"\|"incomparable"}` |
| `.scalar` | `a` | `{"number","unit"}` |
| `.convert` | `a`, `to` | a stat in format `to` |

- Exit 0 answered. Exit 1 cannot answer: `{"reason":"missing"|"unsupported"|"no_conversion"}`. Exit 2 bad input: `{"reason":"invalid"}`. Optional keys: `missing` (paths, e.g. `a.value.out`, `inputs.price`), `from`, `to`, `detail`.
- `incomparable` is an answer, exit 0, never a failure. Unequal labels in compare give it.
- In compare, scalar and convert, a field or label the operation needs that is `null` or absent is `missing`, with its path.
- An operation with neither program nor rule is `unsupported`.
- A program that breaks (stdout not one JSON object, exit other than 0/1/2, over the timeout, default 5 s) is `broken`, a lib error apart from the reasons; the lib never falls back to the rule.
- `scalar` is optional and may lose information. One law: where compare says `bigger`, the scalar is not smaller. It does not replace compare.

In the example only `.convert` is a program: `in` and `out` times the price of `model`. No `model`, or a price table without it, is `missing`. The price reading carries `currency`; convert copies it to the result.

## 3. Stat and snapshot

A **stat** is `{"format","value"}`; `value` is a flat, plain JSON object of the type's fields. A ledger row can be a `value`; some need a small projection first (§13). A caller holding an object writes it out as JSON before any operation.

A **snapshot** adds `series` (what was measured), `epoch` (one unbroken counting history) and `at` (UTC). The first two are opaque, chosen by the producer.

A proc may answer `readings`. The bare word keeps today's flat line where one exists (attention); where none exists it exits 2 naming the formats offered. `readings <format>` prints one snapshot per line, one line per series (an llm kernel: one per caller or model). Formats offered live are listed in the spec (§9). A kernel reading cgroups or its own ledger builds the same object with no request.

## 4. Diff

`diff(type, earlier, later)` gives `{format, from, to, value}`.

- Same format, series and epoch, in time order; otherwise no result.
- A counter that went down inside one epoch breaks the whole pair.
- A counter missing or `null` on either side gives `null`, never 0.
- The producer changes `epoch` on every reset, and when it deletes history already counted. Moving files without loss keeps the epoch.
- eca `--again` rebases booked CPU while the cgroup counter goes on. A reading taken before the run ends is not a whole-run measurement.
- A rate is the reader's own division.

## 5. Hubs and conversion

- **Hubs.** `cost.money/v1` (`amount` with `decimal: 6`, label `currency` with `keep`; a `.scalar` program whose unit is the currency) and `cost.time/v1` (`sec`; to money with `inputs.rate` of `cost.hourly/v1`, money per hour; what the user's hour is worth is one producer of it). A hub is an ordinary type others choose to convert to. The money spec states decimal precision and rounding; compare comes before display rounding.
- **Currency exchange.** `cost.money/v1` lists itself in `to`. Its convert takes `inputs.currency` (the target) and `inputs.rate`, both required.
- **One hop, declared under `to`, named by the caller.** No search, no preferred hub. Attention → time → money is two calls; the caller sees both rates.
- **Cost in X against a limit in Y.** The caller picks the common type (often Y), converts what is not in it, then runs that type's compare.
- **Order of failure.** First the target: no `to` entry is `no_conversion` with `from` and `to`, even if a `.convert` program exists. A declared target with no program and no rule is `unsupported`. Then inputs and operand holes: `missing`. Never zero. What follows (refuse, allow, ask) is the caller's rule.
- **Recorded.** Books keep raw units. Conversion happens at compare time. A decision worth replaying records the operands, the target, the inputs used and the result.
- The same spend seen in two types (tokens and USD) is never added.

## 6. Purity and inputs

- An operation depends only on its operands and `inputs`: no clock, network or changing file. A promise, not a sandbox.
- What varies is a reading the caller takes first and passes as data: a price table, what the user's hour is worth now. "In a hurry" is a different reading, not a different function. Price and hour-value readings are proposed; proto9 has neither today.
- `type.json` may declare inputs for any of the six operations, `"inputs":{"<op>":{name:{format,required}}}`, and per target under `to.<target>.inputs`.
- A required input that is absent gives `missing`. No default values. `required: false` means that factor is not applied when absent. The lib fills nothing in.
- Rates are free: whoever disagrees passes another reading or ships another type.

## 7. Assessment and claim

One JSON object is one source's view of one subject. Several views are several objects; none overwrites another.

```json
{"subject":{"object":"/tools/chat","op":"exec","rev":"r17"},
 "source":{"by":"/tools/chat","method":"self","at":"2026-12-22T08:00:00Z"},
 "needs":{"commands":["claude"],"network":true},
 "traits":{"effects":["network"],"idempotent":false},
 "cost":{"start":{"eca.load/v1":{"running":1,"mem":400000000}},
  "rate":{"eca.scope/v1":{"cpu_usec":300000}},
  "run":{"llm.tokens/v1":{"model":"m","calls":1,"out":null}},
  "event":{"compact":{"llm.tokens/v1":{"model":"m","out":600}}},
  "overall":{"llm.tokens/v1":{"model":"m","in":20000,"out":4000}}}}
```

- `source.method`: `self`, `source` (read the code), `run` (measured), `human`; an open word. A statement, not proof.
- `needs`: what must be there before exec. `traits`: open names, plain values, no arithmetic. Unknown is not false.
- `cost`: five timing keys. `start` (on coming up), `rate` (per second), `run` (one whole run) and `overall` (a rough total) map type name → value. `event` maps event name → type name → value. Entries may overlap and are never summed by default; a reader selects one.
- `null` means used, size unknown. Absent means no claim. Ceilings stay in `limits.json`.

**Self-claim.** A folder `X` ships `X/cost.json`. A bare file `F`, an executable decl included, has the hidden sibling `.F.cost.json`; decl already skips dot names, so `base/decl.md` does not change. A claim is read without running anything, with no upward search. Cost that depends on the input would be a dry-run word returning an assessment.

**Others.** An assessment by someone else is kept by whoever made it. A prediction is never booked as a measurement.

## 8. Measurer

Any callable that takes a subject and returns an assessment: a program reading source, one that runs the subject and diffs two snapshots, an agent, a human through attention.

- `aos req|exec M <domain> measure`, subject JSON on stdin, assessment on stdout. Exit codes follow base `call.md`; 3 means accepted, not finished.
- `source.by` is whoever judged, not the relay.
- A measurer may carry its own claim: asking a human costs attention.
- Nothing here permits an experiment or demands an assessment before exec.

## 9. The match

Not inheritance. The object says what it has, the kernel says what it can manage, and they match where both name the same **interface**: a type plus how it is offered, by claim or by live `readings`.

- Object's side: the types in its claim, and those its spec lists as live.
- Kernel's side: a list in its spec, e.g. `[{"format":"eca.load/v1","via":"claim"},{"format":"eca.scope/v1","via":"readings"}]`.
- The caller is handed both sides; nothing is discovered. Empty is a valid result.

A kernel can manage an object that never heard of it, using a measured assessment in place of a claim. Stacked kernels seeing the same work must not add their readings.

## 10. The lib

`proto9/lib/base/aosstat.py`, beside `aoslimit.py`. Plain functions, no clock, no requests.

- On a `type.json` dict, never running a program: `check`, `add`, `sub`, `merge`, `diff` (continuity, then sub), and `compare` and `scalar` where a rule is declared.
- `merge_by(items, by)` gives a list of stats: it groups by the `by` labels and drops the other labels before merging each group. Dropping is the caller's explicit choice. A label marked `keep` (money's `currency`) is never dropped; `merge_by` then refuses with `invalid` unless it is in `by`.
- `ops(type_dir, timeout=)` binds one type folder the caller chose and returns the six operations, each taking `inputs={}`, plus `diff`, which checks continuity and then calls the bound sub. A program in the folder wins, else the declared rule, else `unsupported`. Merge returns one stat. Failure is one exception with `reason` and `missing`; a broken program is a separate `broken` error. `claim_path(path, is_dir)` gives `X/cost.json` or `.F.cost.json`, no I/O. Input formats (`llm.price/v1`, `cost.hourly/v1`) are a page each, no `type.json`.
- `part(assessment, when, format, event=None)`, `match(offered, managed)`, `limit_reading(row, used, cand=None)` as on 12-21.
- Reading a claim never binds or runs anything. No native hook: a kernel wanting speed writes the same contract itself.

Out: judging, waiting, windows, `per` rules, ledgers, sampling, picking a rate, choosing whom to believe.

## 11. Walkthrough: `if agent-alice-def.cost<be_money>() > 100 USD`

1. Read alice's claim; select one `cost.overall` entry, say `llm.tokens/v1`.
2. Get that type's folder (U2), read `to`. No `cost.money/v1`: report "alice's cost has no conversion to money".
3. No price reading: `missing`, `inputs.price`. Else `convert`, then money's `compare` with `{"amount":100,"currency":"USD"}`; `incomparable` is reported, not guessed.

## 12. The contract and spec homes

- Contract: `spec/cost/type/` (with `stat.md`) and `spec/cost/claim/`; hubs: `spec/cost/money/`, `spec/cost/time/`, the input page `spec/cost/hourly.md` (U1). A type lives with its owner: `spec/llm/costs/tokens/`, `spec/user/attention/`.
- `limit/main.md` changes one sentence: "Each cost keeps its own unit; combine only through declared conversions with named inputs; keep raw readings."
- Spec versions and inheritance come later.
- Left out: discovery, registries, enforcement, conversion search, automatic rates, a mandatory common unit, a built-in rate, the old `.cost` and `aos cost`.

## 13. Projection and migration

Projection: an llm ledger row has no `calls` (one row is one call; unknown tokens stay `null`); eca rows hold `cpu_sec`, not `cpu_usec`.

Steps, each useful alone (details in plan.md): (1) contract, claim, money, time, lib; (2) tokens type, price input format, llm `readings <format>`; (3) eca types and `readings <format>`; (4) attention types; (5) claims and a measurer in use. No producer of price or hour-value readings yet (llm_proxy, outside aos, has a per-token price table).

## 14. Forks for the user

**U1. Home of the contract and hubs.**
- `spec/cost/{type,claim,money,time}/` and `spec/cost/hourly.md` (all three recommend).
- `spec/spec/`: home of a later general typed layer, his to design; the cost contract does not wait for it.
- `spec/kernel/`: his other suggestion; reads as kernel-only.

**U2. Type names.**
- Dotted, `llm.tokens/v1` (astra, argon): the name says what is meant; moving a folder renames no stored record. The caller's own name → folder list (like the kernel's list in §9) gives the folder; a reader with only a name from a claim needs that list first.
- Spec path, `llm/costs/tokens/1` (fable): the name is the folder under `spec/`; no list is needed. Moving a spec renames the type; old records keep the old name.

**U3. Claim file name.**
- `cost.json`, `.F.cost.json` (recommended): his word; understates `needs`, `traits`.
- `exec.json`, `.F.exec.json`: says what is inside; reads like launch config.

## Dissent

- fable: U2 only; examples use dotted names.
- astra (r2): failure key `error`, not `reason`.
