The resource types the four future scenarios need, merged from fable's and astra's round-2 answers (opus compiled, no new design), with what is measured and what is estimated.

# Resource types for the future scenarios

> **Note, 2026-12-23.** Superseded: Argon's addition below that "each type must say its direction" (bigger is better, or bigger is worse), and the words "better" and "worse" in the rule "Ranges, not points". A type only says which of two values is larger; whether to push it down or up is said by whoever decides (a kernel, a caller, the user). That is our reading of his ruling: 「成本是效果的一種。不用分那麼細。kernel或其他東西在決策時都可能會看，就是看它的影響(效果)。分這個幹嘛，不要訂死。」 (verbatim in [rulings.md](../../23/direction-1223/rulings.md)). The text below is left as it was written.

Vision, not a plan: names follow the agreed `domain.name/vN` style; nothing here is scheduled. Sources: `work/drafts/{fable,astra}-r2-T1..T4.md`, Argon's notes in `work/drafts/argon-review.md`. Where the two designers still differ, it is marked **differs**.

## Rules that hold across all four topics

- **Ranges, not points.** Almost every new type carries an estimate with bounds (`p`, `lo`, `hi`, coverage). `.compare` orders two estimates only when their ranges are disjoint under equal labels; identical readings are `equal`; overlapping ranges, mixed directions (one field better, another worse), or unlike labels (another criterion, pool, requirement, judge) are `incomparable`. A required unknown is `missing`, never `incomparable` and never 0.
- **Forecast and outcome are two records.** Each prediction is stored with its inputs and joined to the later outcome by id; the forecaster is itself rated (calibration and ranking scored separately). A later verdict adds an event; it never rewrites the forecast.
- **Permission is not a price.** No conversion turns "not now", "this account is only for eca", or "not this provider" into money. Rules are checked before prices are compared.
- **Hubs.** Time is the hub for most new types (reading seconds, rework seconds, change effort, waiting). Money comes after time, through an explicit hourly input, or directly through a price input (tokens, energy). Many types have no hub on purpose (grasp, rating, coupling, structure): they are inputs to other estimates, not spend.
- **Networks and projects are read at their own boundary.** A trio's rating is not computed from its members' ratings; a codebase's coupling is not the sum of its modules'. Two agents citing one observation are one piece of evidence.

## T1. The user's attention and understanding

- `user.attention/v1` (demand): counters `chars`, `terms`, `figures`, `options`, `decisions`, `typed`, `breaks` (astra adds `lines`). Measured by the attention ledger. To time with `user.pace/v1`.
- `user.pace/v1` (conversion input): seconds per reading unit, per choice, per typed answer, per interruption; labelled by device and medium. Estimated from his history.
- `user.window/v1` (capacity, never charged): `available_sec`, `until`, `focus_lo_sec`, `focus_hi_sec`, `coverage`; labels `medium`, `permission`. He declares; calendar and history add evidence. **Differs:** fable keeps a `depth` ladder (glance, tap, read, decide, learn); astra rejects a universal ladder (a tap can authorise a serious decision) and names it `user.focus/v1`.
- `user.concept/v1` (evidence): counters `shown`, `checks`, `passed`, `asked`, `used`; label `criterion` (recognise or apply). Measured. No hub.
- `user.grasp/v1` (estimate): `p`, `lo`, `hi`, `n` for fresh unaided use of one concept, with forgetting over time. No hub.
- `user.bridge/v1` (estimate of one teaching route): median and upper focus seconds, success chance. "Faster but less sure" is `incomparable`. To time by a named choice of median or upper.
- The gap itself is a walk over `needs` claims from the goal concept back to what he holds; no type.

## T2. Agent uncertainty and rating

- `agent.outcome/v1`: counters `assigned`, `passed_first`, `passed_repaired`, `rejected`, `unfinished`, `withdrawn`, `escaped`; labels `kind`, `judge`, `population` (probe, use, trial), `horizon`. From an event log keyed by task id. **Differs:** fable compares rate ranges only; astra also allows count comparison at equal exposure and keeps a `pending` gauge.
- `agent.rating/v1`: `p`, `lo`, `hi`, `coverage`, `n`; assessed by someone other than the subject. The same type rates a network named by its shape (roles, models, handoffs, decision rule). No hub.
- `task.size/v1`: skilled-human seconds (low, high), `files`, `lines`. To time.
- `agent.risk/v1`: per dispatch `p_fail` with bounds, `p_late`, `p_wrong`; label `deadline`. To time or money via a rework estimate supplied by the caller.
- `agent.rework/v1`: counters `repairs`, `reassignments`, `human_returns`, `repair_sec`, `blocked_sec`, `detect_sec`, `user_sec`. To time by one named view, then money.
- The agent's own "sure" is kept and scored; a silent model swap or changed instructions start a new subject revision (old evidence kept, not inherited as a score).

## T3. Cost across accounts, providers, local models

- `llm.tokens/v1`: counters `calls`, `fresh`, `cache_read`, `cache_write`, `out`, `think`; labels `model`, `tier`. To money with `llm.price/v1`.
- `llm.price/v1`: dated rates per token class by provider, account, model, tier. Input, not spend.
- `llm.quota/v1` (astra: `llm.allowance/v1`): gauge `remaining`, `cap`, `reset_at`; labels `pool`, `window`, `unit`; several credentials may draw on one pool. Never money. **Differs:** fable converts to time as seconds until reset; astra rejects that (several windows can bind, rolling windows recover gradually).
- `llm.cache/v1`: `prefix_tokens`, `expires_at`; local engines add `resident_bytes`, `evicted_tokens`. Worth = rebuild cost times a supplied chance of reuse. **Differs:** fable merges remote and local cache into one type; astra keeps remote cache (a prediction) apart from local `llm.kv/v1` (a measurement).
- `llm.latency/v1`: `queue_sec`, `first_sec`, `finish_sec` from submission; labels `workload`, `statistic`. Fast start against fast finish is `incomparable` until the answer length is given.
- `llm.accelerator/v1`: counters `busy_sec`, `energy_j`; gauge `waiting`. To money by an electricity price. Evicting another agent's warm prefix is a cost too.
- New strain, no type yet: what leaves the machine (his background sent to a cloud model).

## T4. Code impact of an agent's C change

- `code.size/v1`: `lines`, `functions`, `longest_fn`, `branch_depth_max`. Counted.
- `code.safety/v1`: `unresolved_lifetimes`, `escaping_borrows`, `unbounded_calls`, `casts`, `warnings`; counters `sanitizer_faults`, `fuzz_crashes`. Both agree pointer **count** is description only: one pointer outliving a buffer it borrows matters more than seven new ones. No hub; evidence for `agent.risk`.
- `code.tidy/v1`: `unused_vars`, `dead_stores`, `unreachable_stmts`, `unused_fns`, `dup_lines`; labels suspected or confirmed, and the build configurations checked (a function dead in one build may be live in another).
- `code.coupling/v1`: `uses`, `used_by`, `reach`, `public_symbols`, `layout_clients` (who embeds, copies or writes the struct to disk), `private_uses`, `cycle_members`, `globals`. No hub: wide use costs nothing until a change.
- `code.structure/v1`: `mixed_roles`, `shared_mutators`, `order_constraints`, judged under a named rubric (nine short helpers sharing one mutable state are not stronger than one long function).
- `code.change/v1`: the price of a named next requirement: `modules`, `interfaces_changed`, `work_sec`, `upper_sec`, `p_break`; labels `requirement`, `compat`. A trial change in a scratch copy gives a measured row before the requirement arrives. To time, then money. **Structural strength is the price of named changes, not a property of the text.**
- `code.history/v1`: counters `changes`, `fix_changes`, `cochanged_files`, `rewritten_lines`. A module's weight is the difference in project effort against an alternative design, not the sum of what touched it.
- Each measure is itself scored on whether it predicted later fixes here; a new analyser version starts a new epoch.

## Measured vs estimated (all topics)

- **Measured:** item sizes and shown/answered times; his stated modes and words; scored checks; assignments, deliveries, test results, judges' dated verdicts, rework seconds; tokens by class, latency milestones, local cache and device readings, quota meters where shown, invoices; source counts, graph edges, compiler and sanitizer findings, history, trial changes.
- **Estimated:** his focus, pace, grasp and a teaching route's cost; agent rating, task size, risk, rework per failure, how far a probe carries; whole-job tokens, cache hits, quota depletion, delay imposed on others, the worth of an hour; lifetimes on unseen paths, roles, the next requirement's cost and break chance.
- **Never observable:** the design not taken; the explanation not given. Those stay assessments.

## Strains on today's design (what would have to grow)

- Estimates with ranges and coverage as a normal field kind, and `.compare` rules for overlapping ranges.
- A forecast-outcome link (by id) and a way to rate forecasters and measures.
- Subject revisions and epochs for agents, networks and analysers (same name, different thing).
- Per-person, private types (what he knows) with read and erase by him.
- Rules (permission, "only for eca", data leaving the machine) as a layer checked before any price.

## Argon's additions (short review, `work/drafts/argon-review.md`)

- **Framework fit:** non-numeric fields (`until`, `expires_at`, `reset_at`, `depth`) cannot sit in numeric `last` fields: make them numbers (epoch seconds) or labels. A conversion that needs `now` (quota to seconds-until-reset) must take `now` as an input to stay pure. Ratings (bigger is better) and risks (bigger is worse) point opposite ways: each type must say its direction. Count-to-time conversions on `code.size` and `code.tidy` drop: exposure is not spend.
- **Missing kinds:** irreversible failures (bad push, data loss, leaked secret) cannot be priced as rework; they need a hard gate or a tail-loss class. Verification itself costs tokens, latency and his attention and must be priced beside the worker. Short-window limits (requests or tokens per minute, concurrency) cause retries even with ample quota. Build and test time grows with `#include` fan-out on every edit. Changes to persisted state (`save.json`, registry, sockets) break live instances outside the source tree.
- **Data leaving the machine** is a rule (a claim trait, like permission in T1), not a price trade-off.
- **Missing user scenes:** resuming deep focus costs more the deeper the interrupted task; decision quality drifts late in a session.
