Argon's Round 3 check of design-r3.md: seven errors with fixes.

1. **S12 (169) contradicts S1 (9), S5 (86), brief.md.** "Left out" still lists "a shared currency" (stale
   12-21 text), clashing with money/time hubs. *Fix*: change to "a mandatory currency".
2. **S2 (38,53) & S10 (150-151) break Settled #12 and `merge(...,by=)`.** S10 overloads `merge` to return
   groups (shape unstated) while `ops.merge` returns one stat; S2 (38) makes `label` "must be equal" in
   `merge`, blocking `by=("model",)` across `from`. *Fix*: `merge` returns one stat (`label`: kept if
   equal, else omitted); add separate `merge_by(t, items, by) -> list`.
3. **S2 (40,44-45,54-55) leaves `null`/missing fields and unequal labels undefined in `compare`/`scalar`.**
   Line 40 (`null`->`null`) breaks `order`/`number`; "labels must be equal" (44) omits `incomparable` (0)
   vs `invalid` (2). *Fix*: unequal labels in `compare` -> `incomparable` (0); missing/`null` field or
   label in `compare`/`scalar` -> exit 1 `missing` (as `.convert`).
4. **S5 (86) vs S2 (26,56) underspecifies `cost.money/1` exchange.** `.convert` only passes `to:`
   `"cost.money/1"`, not target currency (`USD`/`TWD`). *Fix*: `cost.money/1` lists itself in `to` and
   takes target currency + rate in `inputs`.
5. **S6 (98) vs S2 (47) & S10 (151) omits `inputs` for non-`convert` ops.** All six ops take `inputs`, but
   S6 only declares them per `to` target. *Fix*: allow `name->{format,required}` `inputs` on any op in
   `type.json`.
6. **S10 (150-151) vs S4 (75) & Settled #16.** `diff` is dict-only ("never running a program"), leaving
   `.sub`-program types without continuity-checked `diff`. *Fix*: expose `diff` on `ops` (or accept `ops`).
7. **S3 (71).** "`readings <format>` prints one snapshot" breaks multi-series kernels (`llm`, `eca`).
   *Fix*: "one snapshot per line (one per series)".
