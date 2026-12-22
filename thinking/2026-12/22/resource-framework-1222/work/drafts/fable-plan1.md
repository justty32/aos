fable's review 1 of plan.md against design.md (resource-framework-1222): ten points, each with a fix.

# Plan review 1: fable

1. **Stat, snapshot, diff and `readings <format>` have no spec page** (design §3, §4); step 1 builds `diff` without one, and step 4 uses a word first described in step 3. Fix: add `<home>/type/stat.md` in step 1 with stat, snapshot, continuity and the `readings <format>` reply. Steps 3 and 4 only add producers.
2. **Order.** Step 3's llm half needs step 2's type and projection, so "2, 3, 4 depend only on step 1" is false. Fix: move `llm readings llm.tokens/1` into step 2; step 3 is eca only.
3. **`llm.tokens/1` is changed in step 2** (`from` label, `sec` counter). With `from` as a label, two callers cannot be merged and usage against a limit is `incomparable`. `sec` is time inside a token type. Fix: keep the design's fields (`model`, `calls`, `in`, `out`); the caller is the snapshot's `series`; drop `sec`.
4. **Epoch rules in step 3 contradict design §4.** A ledger-backed counter survives a restart, so "restart changes epoch" is wrong there. `--again` is not a new series: the booked counter is rebased (new epoch), the cgroup counter goes on. Fix: state the rule per counter source; test "ledger intact over restart keeps epoch, reset changes it".
5. **A broken program has no defined result** (bad JSON, exit other than 0/1/2, timeout). Fix: `ops` raises a separate lib error (say `broken`, with `detail`), never `unsupported` or `missing`, and never falls back to the declared rule. State the default timeout.
6. **"Unless the type forbids it" has no descriptor key**, and `merge_by` sees only the dict. Fix: name it, e.g. `"keep":true` on a label field, in the contract page and design §2.
7. **Money arithmetic is left to "as the page states".** Fix: decide before writing: how `amount` is written (number or decimal string), digits kept after convert, rounding mode. Compare uses unrounded values.
8. **Step 4 makes the writer guess.** The reading-speed input has no name or format; time's new target needs a `.convert` the plan does not list; a scalar summing `chars`, `lines`, `options` has no single unit. Fix: name the input (a rate per field); list time's `.convert`; give attention compare only, no scalar. State the projection from today's flat `readings`.
9. **`<home>/claim/` is not in U1**, and "may share a page" is a guess. Fix: make it a definite folder and add it to U1. Say that `llm.price/1` and `user.hour/1` are input formats: a page, no `type.json`, not run through `check-type`.
10. **The decl does not check the scalar law.** Fix: `check-type` runs compare and scalar over sample pairs and fails where compare says `bigger` and the scalar is smaller; the contract page defines `samples.json`.

No smuggled policy found: admission by converted cost, the two producers and the measurer are kept out or optional.

not yet
