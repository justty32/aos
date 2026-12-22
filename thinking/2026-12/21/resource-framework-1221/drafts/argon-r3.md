Argon's Round 3 convergence positions on the 13 open points of resource-framework-1221, plus four notes on peers' R2 texts.

# Resource Framework (Argon, R3)

## Open points

1. **Stat shape -- agree** (envelope `{format, series, epoch, at, value}`; `stat` = `{format, value}`, `snapshot` adds metadata). Majority (`astra`+`argon`);
   precedent: OpenMetrics separates metadata from samples, and aos `eca/usage.jsonl`/`eca/slot` already use `at`/`since` as domain fields.
2. **Reset / continuity -- agree** (opaque `epoch`; strict refusal/unknown on epoch change or counter drop). Precedent: OpenMetrics/Linux boot-id (`since` fails
   on sub-second restarts and scope IDs); `astra` is right that ledger retention shrinks totals with zero usage, so silent lower-bound guesses lie.
3. **Missing earlier counter -- agree** (unknown/`null`, never auto-`0`). Majority (`astra`+`argon`); precedent: aos `agent/tokens.md` tracks `known` separately
   so missing readings never fabricate spikes after upgrades or unmeasured gaps.
4. **Field arithmetic & extras -- agree** (named `kind`: `counter`, `gauge`, `max` [no `sub`], `last`, `floor`, `label`, plus `unit` only). Precedent: Prometheus
   metric kinds (majority `fable`+`argon`); drop my R1/R2 extras `limit`/`better`/`rate_of`/`default` (rates and polarity belong to the kernel/rule).
5. **Timing parts -- agree** (fixed keys `start`, `rate`, `run`, `after`, `about`, never auto-added). Majority (`fable`+`argon`); directly matches the user's
   five buckets and gives cross-assessor comparison one stable lookup shape (`fable`'s short names work cleanly).
6. **Prerequisites -- agree** (one open `needs` object covering non-resource needs like env/commands/net plus optional free-resource amounts). Majority
   (`astra`+`argon`) for non-resource prereqs, folding in `fable`'s `need` so there are not two near-identical keys (`need` vs `needs`).
7. **`est`/`max` in a claim -- agree** (single number or `null` = touched/unknown per field; drop my `est`/`max`/`uses`). Majority (`fable`+`astra`); keeps
   claims identical in shape to stats so `add`/`sub`/`spread` work uniformly, while ceilings live only in `limits.json`.
8. **Self-declaration file name -- user** (`X/cost.json` vs `X/exec.json` vs `X/profile.json`). User-visible filename; recommend `X/cost.json` (no new top-level
   noun; matches `limits.json`), though `X/exec.json` better reflects that it also carries `needs` and `traits`.
9. **Where others' assessments live -- agree** (with whoever made or collected them; `X` holds only its own claim). Majority (`fable`+`astra`); precedent:
   Unix/aos read-only `$AOS_HOME` sources (an assessor must not need write access to `X`). Drop my optional `S/assessments/`.
10. **Who owns `.add`/`.sub` -- user** (format folder `F/` taking both operands vs instance `R/` taking the other operand on stdin). Recommend `F/` (`fable`+`argon`:
    works on plain JSON without a folder per snapshot); `R/` (`astra`) fits aos `.aosm` metatables for opaque object values.
11. **Kernel side of match & shared name -- user** (resource format name vs interface contract; spec prose/`decl` vs `offers`/`manages` JSON). Recommend contract
    names in spec/`decl` first (no mandatory `K/manages.json`: formats match static claims, contracts match live proc endpoints).
12. **Request word -- agree** (`readings`). Settled by existing aos specs (`proto9/spec/impl/std/limit/ways.md`, `proto9/spec/agent/attention/main.md`), avoids
    clashing with base op `stat`, and majority (`fable`+`astra`).
13. **Lib surface & module name -- agree** (`proto9/lib/base/aosstat.py`, majority `fable`+`astra`). Core ops (`check`, `diff`/`sub`, `add`, `merge`, opt-in `ops`),
    thin `limit_reading` bridge (drop my `over_limit`), and small pure assessment helpers (`part`/`costs`, `pick`, `spread`, `match`).

## Other catches in peers' R2 texts

- `fable-r2.md:22 vs :98`: §2.1 keeps R1 `gauge` (`sub=later, add=b`) while §3 changes it to `sub=later-earlier, add=sum`, contradicting §2.1 and breaking last-value `ctx`.
- `fable-r2.md:61`: reading `start` as the first post-launch sample fails on resumed procs with persistent counters (needs `sub`); dividing gauges (`mem`) by seconds is invalid.
- `fable-r2.md:23-25`: transparent `ops(resource)` runs `.add`/`.sub` without an explicit opt-in guard, timeout, or exit-code contract, risking accidental untrusted execution.
- `astra-r2.md:57,80`: putting human scores only in untyped `traits` blocks revision diffs/limits; sync-only `req M measure` lacks an async pending path (exit 3) for slow runs/humans.
