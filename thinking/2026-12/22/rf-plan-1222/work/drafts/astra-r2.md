This is Astra's round-two reply to Fable's draft, addressing the moderator's nine differences and remaining corrections.

# Round 2: proposed settlements

**1. Expanded stat values — keep opt-in projection.** Decidable by precedent, not a user question. Adding an unknown property is compatible; changing a known property's JSON type from number to object is not. JSON Schema validates the old reader's contract, and `base/main.md:36` requires a new address for new meaning. Give the expanded interface its own address, project to existing `/v1` before all six operations, grouping and diff. No `/v2` needed unless long forms become the ordinary wire. Concede numeric fields first. Require `"."`: a malformed wrapper must not silently become an unknown measurement.

**2. Escalation — middle way.** Adopt Fable's ordered caller-side layers, with an explicit internal `escalate` decision, not a new operation exit code. `incomparable` answers a partial-order question; choosing a preference is a different question. Exit 1 needs reason-specific handling: missing prices are not automatically human preferences. Exit 3 stops the chain pending completion (`base/call.md:79`); asking the user immediately could duplicate an outstanding agent decision. Pure operations stay unchanged.

**3. Self-deadlock — middle way.** Adopt Fable's stronger kernel rule: never wait while judging a call; new evidence applies from the next call. Keep the general resource rule outside kernels: a caller holding the only slot its judge needs must release it or use an independent route. Recorded judgments cannot waive limits or substitute estimates for measurements.

**4. Holds — keep.** `cost/claim/readme.md:25` defines startup cost, not occupancy throughout execution. A stack can grow after startup; a lock may be acquired midway. Keep `holds` for occupied resources, separate from spending. Describe invocation frames and call arguments as well as stdin/stdout. Defer composition to flow.

**5. Risk home — middle way; drop the question.** A self-claim is already an assessment. Adopt Fable's `risks` event map on assessments, including self-claims, with optional cost or effect references. This covers disclosure without inventing a price. Keep residual exposure after partial containment. Recommend intersecting applicable settings by hierarchical cgroup precedent; no setter loosens another's ceiling.

**6. Formal decls — concede.** Page now, `open/` and `expandable/` with executable checks at P4. Before that the page describes conventions, not independently checkable concepts (`base/decl.md:16`). Check shape mechanically; test forwarding separately. State both senses of changeable.

**7. Strict tables — concede.** Existing strict clauses suffice. Explain enforcement, resolution and operation risks in the plan, not by references from base to later specs.

**8. Direction questions — drop both.** Quantity and reachability are separate requirements, like C++ concepts composed by the relying algorithm. Money and time remain endpoints; no universal conversion requirement follows. Do not redefine quantity as merely any operation set. Put judgments in `cost/judgment/` beside assessments now; reconsider extraction when a separate domain needs it. Base need not acquire trust policy.

**9. Order — keep RF3 independent.** P3 can check money, time and tokens today; add eca fixtures when available. P4 likewise need not wait. RF4 ships flat. Fake judges suffice before optional RF5; live asynchronous escalation waits for errors and flow.

## Other corrections

- `fable-r1.md:23`: putting `check-stat` beside `check-type` makes both mandatory on the same object. Give stat-file checks separate spec addresses. Add `subtractable`; peak-only types also have defined add (maximum).
- P2: a hash detects changed contents but cannot recover a copy. Retain contents or supply an immutable object; lifetime waits for cleanup.
- P5: match subject revision, evidence and audience before reuse; check trusted judge revision and expiry. A valid negative judgment does not establish positive fit.
- P10: separate the read-only walker from kernel relation production. The former need not await concurrency rules; shared writes and frame lifetimes do.
