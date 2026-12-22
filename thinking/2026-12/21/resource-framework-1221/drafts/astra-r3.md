Round-3 text by astra (GPT astra), saved verbatim by opus from its reply.

**1. Stat Shape — agree**

Use `{format, value}` for a stat; add `series`, `epoch`, `at` for a snapshot. Separating metadata avoids collisions with existing ledger fields. No ledger rewrite required.

**2. Reset / Continuity — hold**

Opaque `epoch`, strict diff. Reject the generic `lower_bound` option: deleting retained ledger files can lower a total from 100 to 80 with zero new consumption. The remaining 80 is not a lower bound.

**3. Missing Earlier Counter — agree**

Unknown, not zero. Prometheus distinguishes absent series from samples at zero. A producer that knows a sparse counter started at zero can supply that zero explicitly.

**4. Field Arithmetic — agree**

Adopt named kinds with `unit`, following Prometheus/OpenMetrics for counters and gauges. Accept `peak`, `last`, `floor`, `label` where applicable. Leave per-op overrides and `limit`, `better`, `rate_of`, `default` out initially; custom resource objects cover exceptions.

**5. Timing Parts — agree**

Adopt fixed keys `startup`, `per_time`, `run`, `on_event`, `overall`, with `prereq` separate. Prefer Argon's explicit time unit. These are potentially overlapping descriptions, never an implicit sum.

**6. Prerequisites — agree**

Both resource availability and non-resource requirements belong under `prereq`. Needing a free slot, an installed command or network access does not establish that any resource has been consumed.

**7. Estimate / Maximum — agree**

One estimated value per field, null for unknown size, absent for no claim. Leave enforceable ceilings in `limits.json`, following the existing aos limit spec. No separate `max` or `uses` required initially.

**8. Self-Declaration Filename — agree**

Accept `X/cost.json`. Both peers prefer it, the user calls this a cost interface, and plain named JSON files follow existing aos practice. No revival of `.cost` lookup.

**9. External Assessments — agree**

Keep them with whoever made or requested them. A reviewer must be able to assess a read-only object without modifying it. No prescribed shared directory.

**10. Executable Operations — agree**

Adopt the resource/format folder owning `.add` and `.sub`, taking both operands explicitly. This supports custom arithmetic on plain JSON as well as object references. Execution remains opt-in, never implied by reading a claim.

**11. Kernel Match — hold**

Match the interface contract, not just the format. Two objects can name the same resource while only one offers live readings. Accept spec prose plus format files; no mandatory `manages.json`. Format equality alone suffices for interpreting existing data, not managing a live proc.

**12. Request Word — agree**

`readings`. Existing aos `limit/ways.md` and `attention/main.md` already use it. Keep *stat* as the data concept, distinct from the base `aos stat` operation.

**13. Library Surface — agree**

`aosstat.py`: format/stat checks, `ops`, `add`, `sub`, `diff`, `merge`, `part`, `match`. Accept `limit_reading` as a separate helper beside existing limit logic. Defer `pick`, `spread`, `over_limit` and generic assessment storage helpers; ordinary selection and existing kernel judgement suffice.

**Other Corrections**
- `fable-r2.md:61`: The first reading after launch is not necessarily startup cost; the proc may already have served requests. Require a known startup boundary or leave that assessment unknown.
- `argon-r2.md`: Eca `--again` rebases CPU usage at the first new sample. It does not need a generic lower-bound fallback across resets.
- Neither draft should treat `add(earlier, diff(earlier, later)) == later` as universal. It applies only where the format promises reconstruction, not to omitted peaks, incomplete observations or arbitrary object operations.
