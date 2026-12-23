Argon's independent first draft (stage 2) for compare-noq-1223: comparing without numbers, widened interfaces, hazards, if/else, user judging, and worked cases.

# draft-argon

**Pushback on alt's reading:** "Everything in aos is first turned into a number" is wrong (`pack.md` §2-3). `proto9/spec/cost/concept/comparable/readme.md:7` already defines a partial order without `scalar`, the host's `stage` probe passed `check-comparable` with zero numbers, and `decl`, `aos-blueprint`, `shape.py`, `attention_queue.py`, `ecaguard.py`, and `trial-1` all compare without collapsing to one number. What is **really missing** is five concrete gaps: (1) limit tables hard-code numbers and `<=`, never calling `.compare` (`facts/cost-limit.md` §3-4); (2) `.compare` is pure/transitive and uses size words (`smaller`/`bigger`), so it cannot express preference or call a model/user (`spec/cost/type/main.md:115`); (3) `trial-1` is locked to rollout questions (`go_on`/`result`/`winner`) and records no judge `spent` or reliability evidence; (4) declared `compare` rejects `enum` labels (`aos_stat_type.py:99-106`); (5) `decl` has no `cannot_tell` outcome (`decl.md:135`).

Bins: **1** Format/promise (only Bin 1 uses "must"); **2** Open (`default / chooser / seen / test`); **3** Not yet; **4** For him (1-line why 1-3 fail).

## Q1. Kinds of numberless comparison

The six kinds collapse into **three distinct interface families**, splitting unary checks (1 item vs a statement) from binary comparisons (2 items):

1. **Unary check (1 thing vs statement -- not a two-thing comparison):**
   - *Condition satisfaction*: `X fits Y` (`spec/base/decl.md:15`, tests, §496 "return true").
   - *Set membership*: `X in S` (enum labels `cost/type/main.md:17`, `ecaguard.py:24`, `claim/risk.md`, Duet's `in` rule). Membership is just a unary predicate.
2. **Pure binary order / equivalence (deterministic, cheap, transitive):**
   - *Same / differs*: `name#hash`, `aos_blueprint_src.py:266`, `aos_blueprint_run.py:344`, `T/aos-c2-1223/shape.py:7`, `spec/proc/updatable/main.md:37`. Symmetric; returns `same` or a structured diff.
   - *Partial order without magnitude*: `cost/concept/comparable` (`smaller/equal/bigger/incomparable`), e.g. `stage` probe (`draft < reviewed < adopted`), `ecaguard.py` severity.
   - *Multi-field dominance without merging*: `cost/type/main.md:78-80` (`eca.load/v1`, `eca.scope/v1`, `aos-c1-1223/deciders/shipped`). Dominance is mathematically just a product partial order -- not a separate kind from partial order.
   - *Queue ordering* (`attention_queue.py:44` tuple key, `llm/kernel/impl/main.md:76`): lexicographic partial/total order over attributes.
3. **Judged choice (binary or k-way, may be non-transitive, stateful, or costly):**
   - *Pairwise preference by a judge* (program, model, or user): `first | second | tie | cannot_tell`. Exists only in narrow form via `trial-1` (`csv-decider-1223/contract.md`); no model-judged comparison exists in `proto9/spec/` or `lib/` (`facts/existing.md`).

Keep families 2 and 3 **separate**: a model or human judge violates `cost/type/main.md:115` (purity) and `comparable/readme.md:17` (transitivity).

## Q2. Smallest interface form

Widen what exists instead of inventing beside it:

1. **Pure order (`cost/type` `.compare`, no `.scalar`):** Already enough for cheap, pure, transitive non-numeric types (`stage`, `eca.load/v1`). Two tiny widenings: (a) allow declared `compare` on an `enum` label via explicit order (`"enum_order": ["draft","reviewed","adopted"]`) so simple ordinals need no `.compare` script; (b) connect limit tables (`spec/impl/std/limit/`) to `.compare` and `in` (matching Duet's three shapes: number, enum word, cost-type stat). Keep capability discovery via `decl/check-comparable` / `check-scalar` (`spec/cost/concept/readme.md:9`), not extra flags in `type.json`.
2. **`bigger` vs `better`:** Do **not** put `better` in `bigger`'s slot. In `cost/type`, `bigger` means more magnitude (worse for money/tokens, better for passes). Overloading it causes sign errors when costs and effects share one framework (`rulings:21`). Reserve `smaller/equal/bigger/incomparable` for pure magnitude/ordinal types; use role-neutral choice words (`first/second/tie/cannot_tell` or caller's `answers` map) for judged preference.
3. **Judged comparison (widened `trial-1`, adding question `"compare"`):** Any executable, JSON stdin -> stdout, reusing `trial-1`'s `answers`, `settings`, `language`, and crash -> `hold` rule:
```json
// stdin (caller -> judge)
{"contract": "trial-1", "question": "compare",
 "items": [{"id": "a#9f01", "content": "..."}, {"id": "b#4c12", "content": "..."}],
 "criteria": "clearer for a terminal reader",
 "answers": {"first": "item 0", "second": "item 1", "tie": "equal", "cannot_tell": "unsure"},
 "settings": {"swap_check": true}, "language": "zh"}
// stdout (judge -> caller; exit 0; crash/timeout/bad word => harness "hold", never an answer)
{"answer": "first", "why": "shorter and defines decl", "why_user": "...",
 "by": "model:luna", "basis": ["a#9f01", "b#4c12", "criteria#e7a1"],
 "diff": [],
 "spent": {"model_calls": 2, "tokens_in": 1800, "tokens_out": 90, "usd": null, "seconds": 3.1, "asks": 0},
 "evidence": {"kind": "empirical", "trials": 2, "agreed": 2, "swapped_agreed": true}}
```
   For structural equivalence, caller offers `answers: {"same": "...", "differs": "...", "cannot_tell": "..."}` and reads `diff[]` + `gaps[]`.
4. **Replacing "how sure":** A self-reported confidence number ("0.83") is uncalibrated fake precision (`pack.md` §6). Replace it with factual `evidence`: `{"kind": "deterministic"}` for rules/programs; `{"kind": "empirical", "trials", "agreed", "swapped_agreed"}` for model judges (if swapping A/B flips the answer, report `cannot_tell` with `why: "order-sensitive"`); `{"kind": "authority", "at"}` for the user.

**Bins for Q2:** **Bin 1** -- pure `.compare` wire (`smaller/equal/bigger/incomparable`, exit `0/1/2`), widened `trial-1` `compare` wire (`cannot_tell` legal and distinct from `hold`; `by`, `basis`, `spent`, factual `evidence` required; no invented confidence score), Duet's 3 reading shapes (`number`, `enum`, `stat`) and `max`/`min`/`in`/`by`. **Bin 2** -- which judge runs (`default`: deterministic rule/dominance; `chooser`: caller/kernel via `--judge` or limit `by`; `seen`: `decisions.jsonl` / `calls.jsonl` `by`; `test`: swap rule judge for model/user judge); swap-check for models (`default`: on, `n=2`; `chooser`: caller via `--set swap_check=false`; `seen`: `evidence`; `test`: order-flipped pair -> `cannot_tell`).

## Q3. Lost, gained, hazards, and non-numeric limits

- **Gained:** Zero invented scores; honest `incomparable` on trade-offs; works on prose, trees, diffs, and queues (§512).
- **Lost:** No sums, budgets, averages, effect-per-unit (§772), or magnitude ("3x faster" vs "1% faster").
- **Four judged-pair hazards:**
  1. *Cycles (A > B > C > A)*: `comparable` promises transitivity (`comparable/readme.md:17`, though unchecked by `check-comparable`, `pack.md` §3); judged `compare` promises **no** transitivity. For `k > 2` items, run champion-vs-challenger (`O(k)`) instead of sorting, and emit `cannot_tell` if a cycle is observed.
  2. *Disagreement & drift (§757)*: Every verdict records `by` (versioned) + `at` + `basis` hashes; never mix verdicts from different `by` versions into one ranking; split judges yield `cannot_tell` (or route per Bin 2 tie-break).
  3. *Comparison cost*: Every judged call logs `spent` in `calls.jsonl` and draws from the parent's `claim.json` budget.
  4. *`O(n^2)` pairs*: Default cap `max_pairs: 6` (Bin 2: `chooser` caller, `seen` run config, `test` run `n=6` -> dominance filter + tournament `n-1` instead of 15 pairs).
- **Limits without numbers (his 「不要只限制數字。或者說可以限制，但要說清楚你要限制啥」):**
  - *Cannot limit* cumulative totals/rates (`tokens/day`, `$5/run`) without an addable number.
  - *Can limit* via: (a) ordered `.compare` bounds (`risk <= redo`, `stage >= reviewed`, `eca.load` dominance ceiling), (b) set membership (`in`: `guard in ["allow","note"]`), (c) predicate/judge gates (`by: <program>`). For a partial-order limit, `incomparable` uses a Bin 2 policy `on_incomparable` (`default`: `refuse`; `chooser`: kernel in `limits.json`; `seen`: `limits.json` + `decisions.jsonl`; `test`: incomparable stat triggers `warn` when set).
- **When quantifying IS right vs harmful:** Quantify additive physical counts (`tokens`, `seconds`, `usd`, `pass/n` Wilson range §722, §772 ratios). Refuse numbers for arbitrary quality scales ("cleanliness 7.4/10") or weighted merges of orthogonal readings that hide regressions.

## Q4. If/else on unquantified conditions

Yes: `if fits(X, spec)` or `if judge(a, b) == first` needs no number (§761 makes quantifiability optional). Three Bin 1 effects:
1. **Mechanical check (aos-C interface 1):** Static check verifies named refs/specs/judges exist, every branch arm is in the judge's declared `answers` set, and `cannot_tell` / `incomparable` has a defined path.
2. **`else` on `cannot_tell`:** Never silently fold `cannot_tell` into `else` (a failed safety check would fall through to `run`; a tie would silently discard a good change). Every partial/judged condition is 3-way: `matched | not_matched | cannot_tell`. If the text omits a `cannot_tell` arm, Bin 2 `on_unknown` applies (`default`: `stop` / ask; `chooser`: text author or kernel via `on_unknown: stop|ask|else`; `seen`: `calls.jsonl`; `test`: inject `cannot_tell` and verify branch).
3. **Repeatability & `calls.jsonl`:** Each condition writes a `calls.jsonl` row with `by`, `at`, `basis` hashes, `answer`, `evidence`, and `spent`. Replay reuses recorded answers; fresh runs re-evaluate and flag flips.

## Q5. The user as comparer

- **Cheapest question (§585, ruling 5):** One screen showing only differences (e.g. "41/41 functions identical; 9 changed lines"), 1-line gloss of unfamiliar words, and **4 tick boxes**: `[ ] A`, `[ ] B`, `[ ] Tie / either`, `[ ] Cannot tell`. Add key validation to `attention` `decide` (`attention_user.py`, `facts/existing.md` §5) so ticked keys are checked against `options`.
- **Reuse without re-asking (`preferences.jsonl`):** Cache `{a_sig, b_sig, criteria_hash, answer, at}` (using content/structure hashes, not run IDs). Exact match (or swapped `b_sig/a_sig` flipping `first <-> second`) reuses the verdict at zero attention cost. Repeated patterns can seed a candidate rule judge (his "review department", §585) tested on replay before deployment.
- **Expiry:** Invalidated whenever `a_sig`, `b_sig`, or `criteria_hash` changes, when optional TTL expires, or when the user marks an entry `revoked`/`bad`.
- **Trust (`ruling 3`, `trial-1` keeper):** Asking the user spends **attention** (`asks`, `seconds_review`), never `trust`. Letting a proxy judge decide unattended spends `trust` on adoption; user audit of proxy wins can `trust grant N`, while `trust bad` rolls back with no refund.

## Q6. Three worked test cases

**(a) Two aos-C Stage 1 refactorings (five readings, not merged):**
```json
// in: {"contract":"trial-1","question":"compare","items":[{"id":"r1#a1","readings":{"tokens":90000,"largest_file_pct":52,"coupling_edges":3,"review_chars":1800,"runs_passed":5,"runs_done":5,"usd":null}},{"id":"r2#b2","readings":{"tokens":140000,"largest_file_pct":61,"coupling_edges":1,"review_chars":1100,"runs_passed":5,"runs_done":5,"usd":null}}],"answers":{"first":"r1","second":"r2","tie":"same","cannot_tell":"trade-off"}}
// out (by: "program:dominance"):
{"answer":"cannot_tell","why":"r1 lower tokens/file%; r2 lower coupling/review_chars; usd null",
 "by":"program:dominance","basis":["r1#a1","r2#b2"],"diff":["tokens","largest_file_pct","coupling_edges","review_chars"],
 "spent":{"seconds":0.002,"asks":0},"evidence":{"kind":"deterministic"}}
```
No score invented; `cannot_tell` routes to a priority decider or a 1-screen user tick.

**(b) Two text descriptions of the same live tree (`tree-text-1223`):**
Step 1 (structural check, `by: "program:shape.py"`): compiles/loads both texts and compares `target/cwd/env/ext`:
```json
{"answer":"same","why":"identical shape on 3 procs","by":"program:shape.py",
 "basis":["descA#9f01","descB#4c12"],"diff":[],"gaps":["mail","timers"],
 "spent":{"seconds":0.04,"asks":0},"evidence":{"kind":"deterministic"}}
```
Step 2 (only if `same`: reader preference, `by: "model:luna"` with `swap_check: true`):
```json
{"answer":"first","why":"620 vs 1140 chars; puts running state first; glosses decl",
 "by":"model:luna","basis":["descA#9f01","descB#4c12","crit#e7a1"],"diff":[],
 "spent":{"model_calls":2,"tokens_in":1800,"tokens_out":90,"usd":null,"seconds":3.1,"asks":0},
 "evidence":{"kind":"empirical","trials":2,"agreed":2,"swapped_agreed":true}}
```

**(c) Which of two waiting questions the user sees first (`attention`):**
```json
// in: items = [q12#aa01 (level:normal, by:+10m, chars:240), q15#bb02 (level:normal, by:null, chars:90)]
// out (default, by: "program:attention_queue", spec/agent/attention/standard.md:69-78):
{"answer":"first","why":"q12 has deadline (+10m); q15 has none",
 "by":"program:attention_queue","basis":["q12#aa01","q15#bb02"],"diff":["by","chars"],
 "spent":{"seconds":0.001,"asks":0},"evidence":{"kind":"deterministic"}}
```
Swapping `--judge model:haiku --set focus=review` picks `"second"` (with `swapped_agreed: true`), making `attention/standard.md:71` settable via the same contract.

## Q7. Strongest objection, smallest week-one trial, and bins 3-4

**Strongest objection:** Pairwise judging either hides an implicit number (model logits, fixed tuple priorities) or returns `cannot_tell` and cycles so often that decisions bounce right back to the user -- spending the attention (§585) it aimed to save. **Changes my mind if** a 20-pair trial of real aos items shows: (1) model swap-consistency fails on >25% of clear pairs, OR (2) dominance + judging escalates >40% of routine pairs to user ticks where a 2-number rule (`tokens` + `pass`) agrees with the user >=90% of the time.

**Smallest runnable trial this week:** One ~120-line script in `thinking/2026-12/23/compare-noq-1223/try-compare.py` exposing widened `trial-1` `compare` with 3 swappable judges (`--judge dominance`, `--judge model:luna --swap-check`, `--judge user` 4-tick prompt) on 3 real pairs (two `aos-blueprint` diffs, two scratch-tree descriptions, two `attention` items), plus a 20-line probe checking `stage >= reviewed` via `aos_stat.py` `.compare` in a scratch limit table. Zero changes to `proto9/spec/` or `~/aos/run`.

**Bin 3 (Not yet):** Preference learner distilling `preferences.jsonl` into rules; multi-judge voting; transitivity checker for `.compare`; global reverse lookup. **Bin 4 (For him):** None. Every open choice fits Bins 1-3 until a new installed command name or spec edit is proposed.

*Unverified: Duet's full limit-table draft and mail #585 (not in repo); whether existing cost types besides the two probed pass `check-comparable`; exact `attention_user.py` answer-validation lines.*
