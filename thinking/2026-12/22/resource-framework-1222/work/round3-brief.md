Round-3 brief, line resource-framework-1222: opus's tally of round 2, the rulings for fable's merged design.md, and what astra and argon check.

# Round 3: the tally and the merge

Round-2 answers: `drafts/fable-r2.md`, `drafts/astra-r2.md`, `drafts/argon-r2.md`. Below, each open point is settled by all three, by two of three, or by precedent; three are left for the user.

## Settled

| # | Point | Ruling | Votes |
|---|---|---|---|
| 1 | Bare-file claim | `X/cost.json` for a folder; hidden sibling `.F.cost.json` for a bare file `F` (an executable decl included). decl's dot-skip already ignores it; `base/decl.md` does not change. | 3 |
| 2 | Incomparable | A valid answer of `.compare`, exit 0. Never an exit-1 reason. A price for the wrong model is `missing`. | 3 |
| 3 | Compare reply | `{"order":"smaller"\|"equal"\|"bigger"\|"incomparable"}`. The op is `.compare`; his `.bigger` was an example (「.bigger之類」); comparator precedent settles it. Not a user question. | 3 |
| 4 | Inputs key | `inputs` (his word 輸入). | 3 |
| 5 | Failure | Exit 1 or 2 with `{"reason", "missing"?, "from"?, "to"?, "detail"?}`. Values: `missing`, `unsupported`, `no_conversion` (exit 1), `invalid` (exit 2). `missing` lists paths, operand holes (`a.value.out`) and inputs (`inputs.price`) alike. | 2 (fable, argon; astra `error`) |
| 6 | Defaults | No default values. An input may be declared `required: false`: that factor is not applied when absent. The lib fills nothing in. | 3 |
| 7 | Descriptor | File `type.json`; inside, the name key is `"format"`, the same key every stat uses. | file: 2 (astra, argon); key: fable's point |
| 9 | Money | One `cost.money/1`: `amount` plus `currency` label; the money spec states decimal precision and rounding; compare before display rounding; currency exchange is money's own `.convert` with a rate in `inputs`. | 3 |
| 11 | Compare/scalar without a program | Nothing is inferred from kinds (a kind has no polarity). The descriptor may **declare** a rule with no program: `"compare":{"fields":[...]}` (labels equal, then the listed fields; crossed directions incomparable) and `"scalar":{"unit":…,"sum":[...]}`. Neither declared nor a program: `unsupported`. Kinds keep giving add/sub/merge. | merge of 3 |
| 12 | Merge | One stat. Grouping `by` labels is a lib helper around it. | 3 |
| 13 | Scalar | Optional, one number plus a declared unit, may lose information. One law: where compare says `bigger`, scalar is not smaller. Not a substitute for compare. | 3 |
| 14 | Fork D | Dropped. Values on the operation wire are plain JSON. His 「json或一個aos物件，底下可以有.add/.sub」 is met by the type's spec folder carrying the ops. A caller holding an object materializes it first. | 3 |
| 15 | Fork C | Dropped, `readings` by precedent (`limit/ways.md`, `attention/main.md`; `stat` is a base op). Bare `readings` keeps today's flat line (attention ships it); `readings <format>` prints one snapshot of that format. What is offered live is listed in the spec (yesterday's §7). | 2 (fable, astra; argon asked to put it to him) |
| 16 | Lib | Pure functions on a `type.json` dict for the declared rules (`add`, `sub`, `merge`, `diff`, `compare`, `scalar`, plus `check`, `part`, `match`, `limit_reading` as yesterday); never execs. `ops(type_dir, timeout=)` explicitly binds a type folder and returns the six operations, each taking `inputs={}`: a program in the folder wins, else the declared rule, else `unsupported`. `diff` checks continuity before sub. Reading a claim never binds or runs anything. No native-module hook: a kernel wanting speed writes its own functions with the same contract (第 756 段「我們不管」). | 2 (astra, argon) |
| 17 | Corrections | No tokens → time conversion (`sec` is already seconds; whose time is unclear). `overall` entries are never summed by default (eca holds tokens and `total_cost_usd` for the same spend); the walkthrough selects one entry. Ledger rows need yesterday's projection (one row = one call). Price and hour-value readings are proposed, not existing in proto9; a USD-per-token table exists outside aos in llm_proxy. | 3 |
| — | Hops | Explicit one hop, caller names the target; no search, no preferred hub. | 3 |

## Left for the user (fable writes them as §forks, recommended first)

- **U1. Where the cost contract and hubs live.** `spec/cost/{type,money,time}/` (recommended by all three); `spec/spec/` (where a general typed layer may later go); `spec/kernel/` (his other suggestion; reads as kernel-only). Any general typed spec layer belongs in `spec/spec/` and is his to design (第 756 段 「等明天再來想」); the cost contract does not wait for it.
- **U2. Type names.** astra and argon: dotted `llm.tokens/1` (names identify meaning; moving a folder must not rename stored observations). fable: spec path plus `/N`, `llm/costs/tokens/1` (a dotted name needs a name → folder map before anyone can run an op or read `to`, e.g. the aos-C reader that has only the name from alice's claim). fable writes both options fairly; in the dotted option say plainly who hands the caller the folder (the caller's own list, like the kernel's list in §7), without inventing a registry.
- **U3. Claim file name** (yesterday's A, kept): `cost.json` + `.F.cost.json` (recommended: his word 「宣稱cost界面」); `exec.json` + `.F.exec.json`.

## What each of you does now

- **fable**: rewrite yesterday's design into one English `drafts/design-r3.md` (at most 14 KB) applying the rulings above, keeping what yesterday's design and the round-1 drafts agree on (stats, snapshots, diff, assessments, measurers, match, migration, the aos-C walkthrough, the new `limit/main.md` sentence). End with the three user forks and a short "Dissent" section for anything you still disagree with. Write in four write_file calls (new, then append), so no single model call runs long.
- **astra, argon** (after fable): read `drafts/design-r3.md`; reply `sign` or list errors (each with section and a fix), at most 2 KB.
