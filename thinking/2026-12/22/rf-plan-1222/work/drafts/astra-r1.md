This is Astra's round-one plan for turning the rf-talk-1222 rulings into small, independently useful changes to proto9.

# Plan: concepts, claims and judgments

Paths are under `proto9/`. RF3–5 mean steps of `resource-framework-1222`, not steps below. Start with contracts and checks, not a new interpreter or scheduling policy.

For each step: update parent Contents, run speccheck, keep pages within 8 KB and readmes within 4 KB. Register new harnesses in `test/run` and `test/README.md`; check installed executable bits. Compare existing tests before and after. No live kernel or real judge needed.

## 1. Formal concepts — doc only

After shipped RF1–2. Add `spec/base/form/readme.md`, linked from `spec/base/readme.md`.

- Open objects accept unrelated keys. Ignore unknown keys when reading, preserve them when relaying, discard them when combining unless a rule says otherwise. New extensions use owner-prefixed names (`owner.key`). Precedents: JSON Schema additional properties, protobuf forwarding, aos mail.
- A spec may allow short `x` and long `{".":x,...}` forms (`.aosm`). Expansion adds no knowledge; collapse loses attachments. Only positions with a defined main value permit collapse. A collection need not have one.
- Shape may grow; values may change over time. Ignoring extensions does not permit changing a known key's meaning or accepted kind silently.

Base gives generic rules only, no references forward. Add local notes in `spec/impl/std/limit/main.md`, `spec/proc/ns/main.md`, `spec/cost/type/main.md`: those tables remain closed because ignored mistakes change enforcement, resolution or operations. Check examples against today's readers; change none.

## 2. Structural fit — behaviour

After 1. Add `open/` and `expandable/` under `spec/base/form/`, each with readme and executable decl checking JSON shape. Behavioural promises such as forwarding remain prose and relay tests.

Add `spec/cost/concept/` with separate folders and executable decls for `comparable`, `addable`, `subtractable`, `scalar`, `reaches-money`, `reaches-time`. Keep `cost/type` as the common contract; link to its rules rather than copy them. Use Go structural fit and C++ concepts: the relying algorithm checks its requirements, no list on the type.

Use `lib/base/aos_stat_fit.py` for shared checks. Require cost-type fit, then inspect rules or executable replacements; reaching a hub means identity or one declared hop with `.convert`. Missing prices affect a call, not fit. Add value-check specs beside individual types, using `aos_stat.check` plus type-specific constraints; do not repurpose their existing folder checks.

Test `test/misc/p-stat-fit.sh`: money, time, tokens, missing program, absent scalar, wrong value, conditional conversion. No RF1 meaning or version change.

**Direction Q1:** Define quantity by the operations an algorithm needs, with money/time as endpoints (recommended; accommodates resources with no conversion), or require a route to a hub (simpler membership, excludes some hard resources). Keep descriptions and readability outside numeric cost types either way.

## 3. Expanded fields — behaviour

After 1–2. Add `spec/cost/expanded/` with decl and samples, and `lib/base/aos_stat_expand.py`. Leave the full `aos_stat.py` and existing dot programs alone.

Allow a declared field's ordinary value or `{".":ordinary,...}`. Validate the main value with its original kind, including null; missing `.` is invalid. Project before all six existing operations, diff continuity checks and grouping; return ordinary results. Never collapse an entire composite to its scalar. Preserve original evidence separately. Extra information affects an operation only under a new explicit contract.

**Direction Q2:** Offer an opt-in expanded interface with explicit projection to existing formats first (recommended; old readers never receive long forms), or issue `/v2` formats for affected types now (one wire per type, more migration). Do not silently broaden `/v1`: today's programs reject objects. Version changed spec addresses separately per base.

Test `test/misc/p-stat-expand.sh`: mixed forms, labels, null, invalid boolean, decimal rounding, counter reset, attachments lost only in projection/results, existing samples unchanged. RF3 and RF4 can ship flat independently.

## 4. Functions and relations — doc only

After 1. Extend `spec/cost/claim/readme.md` with `function.md` and `relation.md`. Keep existing claim paths, call ABI, matching and timing.

Optional `takes`, `returns` describe the call's inputs and outputs; use spec addresses for objects and JSON Schema for JSON payloads (tooldef precedent). `touches` has `read` and `write` lists of external resources; `holds` maps resource formats to values occupied during the call, not spending. Missing means unknown. C model: invocation frame, inputs, execution, outputs, possible external accesses.

Optional `relations` is a list of `{kind,to,detail?}`; subject is the other endpoint. Give waits-for, shares-cache and delegation examples. Each assessment retains its own source, revision and time. Never merge self-claims with observations or infer costs by summing edges.

Check example pairs with conflicting sources and claims omitting all additions. No execution, validation of arbitrary schemas, permission or scheduler changes. RF5 may use these examples.

## 5. Risk — doc only

After 4. Add `spec/cost/claim/risk.md`. Describe bearer, possible event, likelihood or unknown, loss, discovery delay, recovery and residual exposure. Distinguish reversible, requires rework and irreversible. The last is an authorization gate, not a price. Propagate residual risks to callers; a sandbox, check or deadline removes only what it actually covers.

**Direction Q3:** Put `risk` on the assessment, optionally pointing to a cost or effect (recommended; covers disclosure without a price), or attach it to expanded cost fields (local, awkward for cross-resource events).

**Direction Q4:** Intersect applicable bearer, algorithm and kernel constraints like hierarchical cgroups (recommended; nobody can loosen another's ceiling), or allow explicit delegation to one decision maker (more flexible, needs authority rules). With no setting, ask before irreversible action or refuse it outright; first preserves a route forward.

Check examples of nested calls, unknown likelihood, partial containment and conflicting settings. No enforcement or new `limits.json` keys.

Continued in [astra-r1-b.md](astra-r1-b.md).
