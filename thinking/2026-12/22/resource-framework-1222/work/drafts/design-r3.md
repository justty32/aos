Merged design of fable, astra and argon for resource-framework-1222 after three rounds: cost types as specs with six operations, money and time as hubs, and three forks left for the user.

# Resource framework: merged design, 12-22

## 1. Summary

Three questions, each usable alone: what can be done with a measurement (a **cost type**), what is measured about a proc (a **stat**), what is said about an exec (an **assessment**).

New since 12-21: yesterday's format and resource object are one thing, a cost type, which is a spec folder. It has six operations: add, sub, merge, compare, scalar, convert. Money and time are hub types that others convert to, one declared hop at a time. Operations are pure; prices and rates are passed in. Nothing here is policy, discovery, enforcement or a registry, and nothing says when a kernel uses it. Every part is optional. `limits.json` and `aoslimit.py` stay.

## 2. Cost type

A spec folder, e.g. `spec/llm/costs/tokens/`:

- `readme.md`: what one unit means and how it is counted.
- `type.json`: the descriptor: name, fields, declared rules, conversion targets.
- `.add .sub .merge .compare .scalar .convert`: optional programs.
- `decl/`: checks against the cost contract (§12), run on sample operands.

```json
{"format":"llm.tokens/1",
 "fields":{"model":{"kind":"label"},"calls":{"kind":"counter","unit":"call"},
  "in":{"kind":"counter","unit":"token"},"out":{"kind":"counter","unit":"token"}},
 "compare":{"fields":["in","out"]},
 "scalar":{"unit":"token","sum":["in","out"]},
 "to":{"cost.money/1":{"inputs":{"price":{"format":"llm.price/1","required":true}}}}}
```

**Kinds** give add, sub and merge with no program:

| kind | `sub(earlier, later)` | `add` (one span after the other) | `merge` (side by side) |
|---|---|---|---|
| `counter` | later − earlier | sum | sum |
| `gauge` | later − earlier, signed | sum | sum |
| `peak` | none | larger | larger |
| `last` | later | the later one | none |
| `floor` | none | smaller | smaller |
| `label` | must be equal | must be equal | must be equal |

A `label` is a string, other kinds are numbers. `null` means not measured and gives `null` in the result. "None" means the field is left out. Fields not in the descriptor are ignored. `add` combines diffs or per-run rows, not gauge snapshots.

**Declared rules.** Kinds give no ordering, because a kind does not say whether more is worse. The descriptor may declare one without a program:

- `"compare":{"fields":[...]}`: labels must be equal, then the listed fields one by one; some up and some down is `incomparable`.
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
- `incomparable` is an answer, exit 0, never a failure.
- An operation with neither program nor rule is `unsupported`.
- `scalar` is optional and may lose information. One law: where compare says `bigger`, the scalar is not smaller. It does not replace compare.

In the example only `.convert` is a program: `in` and `out` times the price of `model`. A stat with no `model`, or a price table without that model, is `missing`.

## 3. Stat and snapshot

A **stat** is `{"format","value"}`; `value` is a flat, plain JSON object of the type's fields. A ledger row can be carried as a `value`; some rows need a small projection first (§13). A caller holding an object writes it out as JSON before any operation.

A **snapshot** adds `series` (what was measured), `epoch` (one unbroken counting history) and `at` (UTC). The first two are opaque strings chosen by the producer.

A proc may answer `readings`. The bare word keeps today's flat line (attention ships it). `readings <format>` prints one snapshot of that format. Which formats are offered live is listed in the spec (§9). A kernel reading cgroups or its own ledger builds the same object with no request.

## 4. Diff

`diff(type, earlier, later)` gives `{format, from, to, value}`. It checks continuity, then runs sub.

- Same format, series and epoch, in time order; otherwise there is no result.
- A counter that went down inside one epoch breaks the whole pair.
- A counter missing or `null` on either side gives `null`, never 0.
- The producer changes `epoch` on every reset, and when it deletes history already counted. Moving files without loss keeps the epoch.
- eca `--again` rebases booked CPU while the cgroup counter goes on. A reading taken before the run ends is not a whole-run measurement.
- A rate is the reader's own division. The lib has no clock.

## 5. Hubs and conversion

- **Hubs.** `cost.money/1` (`amount`, label `currency`) and `cost.time/1` (`sec`). A hub is an ordinary type that others choose to convert to; the lib does not know the word. The money spec states decimal precision and rounding; compare comes before display rounding. Currency exchange is money's own convert with a rate in `inputs`.
- **Declared.** A type lists its targets under `to`, each with the inputs it takes. N types need about N converters.
- **One hop, named by the caller.** No search and no preferred hub. A caller wanting attention → time → money makes two calls and sees both rates.
- **Cost in X against a limit in Y.** The caller picks the common type (often Y), converts what is not in it, then runs that type's compare.
- **Missing.** No `to` entry: `no_conversion` with `from` and `to`. Never zero. What follows (refuse, allow, ask) is the caller's rule.
- **Recorded.** Books keep raw units. Conversion happens at compare time. A decision worth replaying records the operands, the target, the inputs used and the result. A price change rewrites no history.
- The same spend seen in two types (tokens and USD) is never added.

## 6. Purity and inputs

- An operation depends only on its operands and `inputs`: no clock, network or changing file. This is a promise, not a sandbox.
- What varies is a reading the caller takes first and passes as data: a price table, what the user's hour is worth now, remaining quota. "I am in a hurry" is a different reading, not a different function. Neither a price nor an hour-value reading exists in proto9 today; both are proposed.
- The descriptor names the inputs per target: name → `{format, required}`.
- A required input that is absent gives `missing`. There are no default values. `required: false` means that factor is not applied when absent. The lib fills nothing in.
- Rates are free: whoever disagrees passes another reading or ships another type.

## 7. Assessment and claim

One JSON object is one source's view of one subject. Several views are several objects; none overwrites another.

```json
{"subject":{"object":"/tools/chat","op":"exec","rev":"r17"},
 "source":{"by":"/tools/chat","method":"self","at":"2026-12-22T08:00:00Z"},
 "needs":{"commands":["claude"],"network":true},
 "traits":{"effects":["network"],"idempotent":false},
 "cost":{"start":{"eca.load/1":{"running":1,"mem":400000000}},
  "rate":{"eca.scope/1":{"cpu_usec":300000}},
  "run":{"llm.tokens/1":{"model":"m","calls":1,"out":null}},
  "event":{"compact":{"llm.tokens/1":{"model":"m","out":600}}},
  "overall":{"llm.tokens/1":{"model":"m","in":20000,"out":4000}}}}
```

- `source.method`: `self`, `source` (read the code), `run` (measured), `human`; an open word. A statement, not proof.
- `needs`: what must be there before exec. `traits`: open names, plain values, no arithmetic. Unknown is not false.
- `cost`: five timing keys, each mapping type name → value. `start` on coming up, `rate` per second, `run` one whole run, `event` per named event, `overall` a rough total. Entries may overlap and are never summed by default; a reader selects one.
- `null` means used, size unknown. Absent means no claim. Ceilings stay in `limits.json`.

**Self-claim.** A folder `X` ships `X/cost.json`. A bare file `F`, an executable decl included, has the hidden sibling `.F.cost.json`; decl already skips dot names, so `base/decl.md` does not change. A claim is read without running anything, with no upward search. Cost that depends on the input would be a dry-run word returning an assessment.

**Others.** An assessment by someone else is kept by whoever made it. A prediction is never booked as a measurement.

## 8. Measurer

Any callable that takes a subject and returns an assessment: a program reading source, one that runs the subject and diffs two snapshots, an agent, a human through attention.

- `aos req|exec M <domain> measure`, the subject JSON on stdin, the assessment on stdout. Exit codes follow base `call.md`; 3 means accepted, not finished.
- `source.by` is whoever judged, not the relay.
- A measurer may carry its own claim: asking a human costs attention.
- Nothing here permits an experiment or demands an assessment before exec.

## 9. The match

Not inheritance. The object says what it has, the kernel says what it can manage, and they match where both name the same **interface**: a type plus how it is offered, by claim or by live `readings`.

- Object's side: the types in its claim, and those its spec lists as live.
- Kernel's side: a list in its spec, e.g. `[{"format":"eca.load/1","via":"claim"},{"format":"eca.scope/1","via":"readings"}]`.
- The caller is handed both sides; nothing is discovered. Empty is a valid result.

A kernel can manage an object that never heard of it by using a measured assessment in place of a claim. Stacked kernels seeing the same work must not add their readings.

## 10. The lib

`proto9/lib/base/aosstat.py`, beside `aoslimit.py`. Plain functions, no clock, no requests.

- On a `type.json` dict, never running a program: `check`, `add`, `sub`, `merge(items, by=())` (groups by labels, one merge per group), `diff`, and `compare` and `scalar` where a rule is declared.
- `ops(type_dir, timeout=)`: binds one type folder the caller chose and returns the six operations, each taking `inputs={}`. A program in the folder wins, else the declared rule, else `unsupported`. Failure is one exception carrying `reason` and `missing`.
- `part(assessment, when, format, event=None)`, `match(offered, managed)`, `limit_reading(row, used, cand=None)` as on 12-21.
- Reading a claim never binds or runs anything. No native hook: a kernel wanting speed writes the same contract itself.

Out: judging, waiting, windows, `per` rules, ledgers, sampling, picking a rate, choosing whom to believe.

## 11. Walkthrough: `if agent-alice-def.cost<be_money>() > 100 USD`

1. Read alice's claim and select one `cost.overall` entry, say `llm.tokens/1`.
2. Get that type's folder (U2) and read `to`. With no `cost.money/1` there, report "alice's cost has no conversion to money": his case.
3. Take the inputs it names (a price reading). Absent: `missing`, `inputs.price`.
4. Run `convert`, then money's `compare` with `{"amount":100,"currency":"USD"}`. `incomparable` (other currency, no rate) is reported, not guessed.

## 12. The contract and spec homes

- The contract (§2, §5, §6) is `spec/cost/type/`; the hubs are `spec/cost/money/` and `spec/cost/time/` (U1). A type lives with its owner: `spec/llm/costs/tokens/`, `spec/user/attention/`.
- `limit/main.md` changes one sentence: "Each cost keeps its own unit; combine only through declared conversions with named inputs; keep raw readings."
- Spec versions and inheritance come later.
- Left out: discovery, registries, enforcement, conversion search, automatic rates, a shared currency, the old `.cost` and `aos cost`.

## 13. Projection and migration

Projection: an llm ledger row has no `calls` (one row is one call; unknown tokens stay `null`); eca rows hold `cpu_sec`, not `cpu_usec`.

Steps, each useful alone: (1) contract, money, time, lib; (2) the tokens type and a price reading (a USD-per-token table exists outside aos, in llm_proxy); (3) eca types and `readings <format>`; (4) the attention type and an hour-value reading; (5) claims and measurers.

## 14. Forks for the user

**U1. Home of the contract and hubs.**
- `spec/cost/{type,money,time}/` (all three recommend).
- `spec/spec/`: where a general typed layer may go later; that layer is his to design, and the cost contract does not wait for it.
- `spec/kernel/`: his other suggestion; reads as kernel-only.

**U2. Type names.**
- Dotted, `llm.tokens/1` (astra, argon): a name says what is meant; moving a folder renames no stored record. The folder comes from the caller's own list of name → folder, like the kernel's list in §9. A reader with only a name from someone's claim needs that list before it can run an operation or read `to`.
- Spec path, `llm/costs/tokens/1` (fable): the name is the folder under `spec/`, so no list is needed. Moving a spec renames the type, and old records keep the old name.

**U3. Claim file name.**
- `cost.json` and `.F.cost.json` (recommended): his word; understates `needs` and `traits`.
- `exec.json` and `.F.exec.json`: says what is inside; sounds like launch config.

## Dissent

- fable: U2 only. The examples above use dotted names so the text reads one way.
- astra (from r2): failure key `error`, not `reason`.
