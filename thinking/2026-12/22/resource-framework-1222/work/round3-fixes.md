Fixes to design-r3.md collected from astra's and argon's round-3 checks, as opus rules them, for fable to apply.

# Round 3 fixes

Checks: `drafts/argon-r3.md` (7 points), `drafts/astra-r3.md` (5 points, in Chinese). Neither signed. All points are taken; where the two differ, opus's ruling is given.

1. **§12 "Left out"** still says "a shared currency" (argon 1). Change to "a mandatory common unit, a built-in rate".
2. **Labels in add, sub, merge** (argon 2, astra 2). Plain `add`, `sub`, `merge` need every label equal; unequal labels are exit 2 `invalid` with `detail` naming the label (as adding vectors of different shape). The label table row becomes "must be equal" in all three columns with that rule stated once. Grouping is a separate helper `merge_by(items, by)` → a list of stats: it groups by the `by` labels and **drops the other labels** before merging each group; dropping is the caller's explicit choice. A type's spec may say a label must never be dropped (money's `currency`), and `merge_by` then refuses with `invalid` if it is not in `by`. `ops` returns one stat from merge (ruling 12 stays).
3. **`null` and missing fields outside kind arithmetic** (argon 3, astra 1). `null` propagation applies only to kind arithmetic (add, sub, merge). In `compare`, `scalar` and `convert`, a field or label that the operation needs and that is `null` or absent gives exit 1 `missing` with its path. In `compare`, unequal labels give `incomparable` (exit 0).
4. **Order of failure reasons** (astra 4). First the target: no `to` entry for the target → `no_conversion` (with `from`, `to`), even if a `.convert` program exists. Target declared but no program and no rule → `unsupported`. Then inputs and operand holes → `missing`.
5. **Currency exchange** (argon 4). `cost.money/1` lists itself in `to`; its convert takes the target currency and the rate in `inputs` (e.g. `inputs.currency`, `inputs.rate`), both required.
6. **Inputs for any operation** (argon 5). `type.json` may declare inputs for any of the six operations, not only per `to` target: `"inputs":{"<op>":{name:{format,required}}}`, with per-target inputs under `to.<target>.inputs` as now.
7. **`diff` with a `.sub` program** (argon 6, astra 3). The pure `diff` on a dict stays. `ops(type_dir)` also returns `diff`, which checks continuity and then calls the bound sub.
8. **`readings <format>`** (argon 7). One snapshot per line, one line per series (an llm kernel has one series per caller or model).
9. **`event` timing key** (astra 5). State that `event` maps event name → type → value; the other four map type → value directly.

Do not change anything else. Keep the size at most 14 KB; cut words, not rules.
