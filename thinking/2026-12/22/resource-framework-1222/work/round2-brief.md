Round-2 brief for fable, astra and argon, line resource-framework-1222: read the other two drafts and answer the open points one by one.

# Round 2: answer each other

All three drafts are in `thinking/2026-12/22/resource-framework-1222/work/drafts/`: `fable-r1.md`, `astra-r1.md`, `argon-r1.md`. Read the two that are not yours. `quotes.md` (his words) still wins over all of them.

## Already agreed by all three (no need to answer)

- Yesterday's format and resource object become one thing, a **cost type**: a spec folder with prose, `decl/`, a descriptor JSON, and optional programs `.add .sub .merge .compare .scalar .convert`. The kind table stays as a shorthand for types that ship no program; a program overrides one operation.
- One calling convention: no words, one JSON object on stdin, one on stdout; exit 0 answered, 1 cannot answer (with a reason and what is missing), 2 bad input.
- Money and time are ordinary types others choose to convert to. Conversion is one hop, named by the caller; the lib never searches. No conversion declared means "cannot", never zero.
- Operations are pure: varying facts (prices, what an hour is worth, urgency) are readings the caller gathers and passes in. Books keep raw units; a decision records the inputs it used.
- Stats, snapshots, diff, assessments, measurers and the match from yesterday stay.
- B is settled by 第 755 段: operations live in the type's spec folder.
- `limits.json` and `aoslimit.py` stay; the `limit/main.md` sentence becomes "own units; combine only through declared conversions with named inputs; keep raw readings".

## Open points: answer each one

For each point write `agree <whose>` or `hold: <your proposal and one-line reason>` or `user` (only if no precedent settles it and it is his kind of question). Keep reasons short.

1. **Bare-file claim.** fable: `F.cost.json` beside `F`, and the decl reader learns to skip `*.cost.json`. astra and argon: hidden `.F.cost.json`, so decl's existing dot-skip rule already ignores it and decl does not change.
2. **"Incomparable".** fable and astra: a valid answer, exit 0. argon: exit 1 with error `incomparable`.
3. **Compare reply.** fable and astra: `{"order":"smaller"|"equal"|"bigger"|"incomparable"}`. argon: `{"cmp":-1|0|1}`. And is `.compare` vs his word `.bigger` a question for him, or settled (C `strcmp`, sort comparators)?
4. **Name of the inputs key.** fable `with`, astra `inputs`, argon `ctx`.
5. **Name of the failure key.** fable `cannot`, astra `reason`, argon `error`. And the words for its values (`missing`, `unsupported`, `no-conversion` / `no_conversion`, `invalid`).
6. **Defaults for inputs.** argon allows declared defaults (`urgency: 1`). fable and astra: no hidden default; a missing required input is always "missing".
7. **Descriptor file name.** fable and astra `type.json`; argon `format.json`.
8. **Type names.** fable: spec path plus `/N` (`llm/costs/tokens/1`, `cost/money/1`). astra and argon: dotted (`llm.tokens/1`, `cost.money/1`, `money.usd/1`). Yesterday's design used dotted (`eca.scope/1`).
9. **Money hub shape.** fable and argon: one type `amount` plus `currency` label (two currencies are incomparable without a rate). astra: one type per currency (`money.usd/1`), decimal arithmetic and rounding specified.
10. **Where the shared contract lives** (the typed descriptor convention every cost type follows, and the hubs). fable: `spec/cost/type/` plus `spec/cost/money/`, `spec/cost/time/`. astra: convention under `spec/spec/`. argon: `spec/spec/typed/`, hubs under `spec/cost/`. He named `spec/kernel` or `spec/spec` for stricter spec formats in general (第 756 段).
11. **Kind-table defaults for compare and scalar.** fable: kinds give a default compare (labels equal, then field by field, mixed directions incomparable). argon: kinds give compare/scalar only for single-field types. astra: kinds give add/sub/merge only, never an ordering or scalar.
12. **`.merge` output.** argon: an array of stats grouped `by`. fable and astra: one stat.
13. **Scalar meaning.** fable: one number in the type's own declared unit, must agree with compare. astra: e.g. `in + out` tokens, explicitly loses information, not an ordering. argon: may be `null` (no scalar) for tokens. What is the rule?
14. **Fork D, object-backed values.** fable: drop, values are plain JSON. astra: materialized data only at the operation boundary. argon: keep `{"format":…,"object":"/path"}` references. Is this still a question for him?
15. **Fork C, `readings` vs `stat`.** astra: settled by precedent (`readings` is already used). fable and argon: still ask him.
16. **The lib's `ops()`.** fable: drop it; the lib runs a type's program when the type has one, else the kind default. astra: explicit dispatch, no automatic code loading from claims. argon: `ops(spec)` with a native-module hook. What exactly does `aosstat.py` expose for the six operations?
17. **Anything else** you think one of the others got wrong, or a fact in the drafts that contradicts `facts-proto9.md` / `facts-spec.md`. At most five lines.

At the end, list the questions you think must go to the user (at most four), recommended option first.

Length: about 4 KB.
