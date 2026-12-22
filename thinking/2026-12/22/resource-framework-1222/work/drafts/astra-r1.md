A cost type is a spec that teaches any kernel how to do arithmetic on its values, including how to express them in common units when given the missing facts.

# Resource framework: round 1, astra

## 1. Summary

Keep yesterday's three independent interfaces: resource types, proc readings and exec assessments. Move behaviour onto the type's spec, not the measured value. Give the type six operations with one calling convention. Money and time are ordinary types that many others can convert to; neither is compulsory. Make the exchange rate an explicit input, itself possibly a reading. Keep observations in their original units and distinguish an impossible conversion from one waiting for data. Nothing chooses when to measure, whose price to use or whether to admit an exec.

## 2. Cost type as a spec

Example new folder `spec/llm/costs/tokens/`:

- `readme.md` and `main.md`: meaning, units, valid operands, arithmetic, information lost, examples.
- `decl/`: ordinary conformance checks for an implementation of this interface. Not the arithmetic itself.
- `type.json`: machine-readable format name, fields, supported operations, scalar unit, conversion targets and input requirements per operation or target.
- `.add`, `.sub`, `.merge`, `.compare`, `.scalar`, `.convert`: reference implementations where the common field rules do not suffice. Outside `decl/`. A compatible implementation may replace them.

A type advertises only operations it supports. The descriptor says which use common rules and which use programs. A reader is handed the descriptor and implementation location, never searches by name.

**Wire convention.** Run the selected program directly, no arguments. One UTF-8 JSON object on stdin, one JSON object on stdout. Every request has `inputs` (an object, empty if none). Operands are complete stats `{format,value}`. Additional request keys and successful replies:

| Program | Request keys | Reply |
|---|---|---|
| `.add` | `a,b` consecutive amounts | stat |
| `.sub` | `earlier,later` | difference stat |
| `.merge` | `items` nonempty array of independent amounts | stat |
| `.compare` | `a,b` | `{order}`: `bigger`, `equal`, `smaller` or `incomparable` |
| `.scalar` | `a` | `{number,unit}` |
| `.convert` | `a,to` target format name | target stat |

Operands have the source type; convert before mixing types. Exit 0 means a valid reply, including a valid partial-order answer `incomparable` (give `reason`). Exit 1 means no result: `{reason:"missing",missing:[...]}`, `{reason:"unsupported"}` or `{reason:"incomparable"}`. Exit 2 means malformed input, `{reason:"invalid",detail:...}`. Other exits, broken output and timeouts are execution failures, not answers. Stderr is diagnostic only.

**Example `llm.tokens/1`.** `model` is a label, `in` and `out` nonnegative integer token counters. Add and merge sum corresponding counts for the same model; sub takes later minus earlier. Compare componentwise within a model: equal if both equal, bigger if neither smaller and one bigger, smaller symmetrically; crossed counts or different models are incomparable. Scalar is `in + out` in `token`, deliberately losing direction, not a price or an equivalent ordering. Convert to `money.usd/1` given matching `price.model`, `price.in`, `price.out` in USD per token. Result `value.amount` is input count times input price plus output count times output price. No time conversion promised. Image tool usage is not part of either count.

## 3. Yesterday's formats

The kind table is shorthand for implementing add/sub/merge, not a universal ordering or scalar. Keep its six kinds, unknown propagation, omitted unsupported fields and label checks. A type can override an operation wholesale. No inference that a gauge is additive across arbitrary samples or that fewer of every field is better.

Yesterday's resource object becomes the type's executable implementation. An individual value can remain plain JSON even when its operations are elaborate. Object-backed data can be materialized by the caller as the type's declared input representation; reading a claim never invokes an object.

## 4. Hubs and conversion

Start with `time.seconds/1` and `money.usd/1`, each with one `amount` and a fixed unit. Additional currencies are possible. Specify decimal arithmetic and rounding for money; compare before display rounding. No universal score.

Each source type lists directed targets and required inputs, e.g. `llm.tokens/1 -> money.usd/1` requires a model price. `time.seconds/1 -> money.usd/1` could require a user's USD per hour. Different callers can supply different prices. Conversion is not presumed reversible.

For X versus Y, compare directly if the same type. Otherwise the caller picks a common target H, possibly Y itself. Convert each non-H operand once, then call H's compare. Same for merging unlike independent amounts. No graph search, preferred hub or automatic chaining. A caller can explicitly compose conversions. No common target means incomparable, not zero. Never sum two representations of the same expenditure.

Keep raw books. For a decision worth replaying record the operands or stable references, target, operation implementation revision, actual inputs including rate observations and their times, and result. A price change need not rewrite history.

## 5. Purity and inputs

An operation depends only on operands and `inputs`, not the clock, environment, network, mutable files or a live proc. Its descriptor names required inputs and their shapes and units. The caller samples any changing facts first: time, urgency, quota, price. A rate provider can offer a stat or snapshot just like any proc. The operation receives data, not a provider to call.

With unknown output count and absent price, conversion replies exit 1, `{reason:"missing",missing:["a.value.out","inputs.price"]}`. A price for another model cannot fill that requirement. Bad field types are invalid; a well-formed price with incompatible model is incomparable. No hidden default. The caller decides whether to fetch, estimate, defer or stop. Purity is an interface promise, not a sandbox.

## 6. Claims on executables

Use `X/cost.json` for a folder and sibling `.X.cost.json` for a bare file named `X`. Thus executable `S/decl` has `S/.decl.cost.json`; `S/decl/check` has `S/decl/.check.cost.json`. The hidden sibling matters: recursive decl scanning skips dot names, whereas `check.cost.json` would be mistaken for a JSON decl.

One location determined by object kind, no precedence or upward lookup. The assessment names its subject and operation. A caller with no writable sibling can keep an external assessment. No change to decl execution or its exit rules.

## 7. The aos-C walkthrough

For `agent-alice-def.cost<be_money>() > 100 USD`:

1. Read Alice's assessment. In this example the expression selects her single `overall` estimate, `llm.tokens/1`. If ambiguous, ask which estimate; do not sum timing buckets.
2. Bind `be_money` and the literal to `money.usd/1`. Check the source descriptor for that target.
3. If absent, report at translation time when known: `Alice: llm.tokens/1 has no conversion to money.usd/1`. If present but unpriced, report the missing price input instead.
4. Call `.convert` with the estimate, target and supplied price. Call money `.compare` with the result and `{format:"money.usd/1",value:{amount:100}}`.
5. `bigger` takes the branch; `equal` and `smaller` do not. `incomparable` is not false.

## 8. Spec format minimum

Put an optional typed descriptor convention under `spec/spec/`, usable outside kernels. Require a stable interface name, machine-readable operand/result shapes, units, operation names and declared extra inputs. JSON with a small agreed vocabulary suffices initially. Keep prose for meaning and executable decls for conformance; no general schema language or Python layer required now. `/1` identifies these semantics, not a new spec-tree version mechanism. Change the name on incompatible meaning; defer inheritance and version resolution.

## 9. Delta from yesterday

- §§1–2: keep separation, replace value-owned behaviour with type specs and six operations.
- §§3–4: keep stats, snapshots and all continuity checks, including whole-pair rejection on counter decrease. Check continuity before invoking sub.
- §§5–6: keep needs, traits, five timings, independent sources and callable measurers, including humans. Add bare-file claims.
- §7: keep matching by format and offering; operation support is a further explicit capability, not implied by readings.
- §8: keep `aosstat.py` small. Add descriptor-based dispatch, compare, scalar and convert. Executable dispatch remains explicit; no automatic code loading from claims.
- §§9–10: keep projections and exclusions except the ban on common units. No automatic rates.
- §11: A update to folder plus hidden sibling; B settle on type folder; C keep `readings` for new interfaces; D narrow to data on the wire, executable types rather than executable values.

## 10. Limits and migration

Keep `limits.json`, `aoslimit.py`, native units, `per`, candidate handling and existing decisions unchanged. Replace the sentence in `limit/main.md` with:

> Keep each cost in its own unit. Combine unlike costs only through declared conversions to a common unit, with explicit inputs; keep the original readings.

Independent increments: publish the field rules and stat arithmetic; add a token projection over existing LLM rows preserving unknown counts; supply money and token operations with caller-provided prices; add optional typed readings and claims. Existing attention `readings` remains its flat reply; offer typed snapshots separately, not by silently changing that wire shape. ECA CPU seconds and sampled cores remain distinct. No new command, registry or ledger migration.

## 11. Forks for the user

**A. Claim name.** `cost.json` plus `.X.cost.json` (recommended): familiar and safe inside decl folders. `exec.json` plus `.X.exec.json`: better covers prerequisites and traits but sounds like launch configuration.

**D. Object-backed operands.** Materialized data only at the operation boundary (recommended): straightforward purity and replay; caller must export large evidence. Alternatively allow immutable object references with explicit content identity: less copying, but operations then need an agreed way to read those objects reproducibly.

B follows the new spec direction. C already has a precedent. Neither needs another decision.
