Argon's brief review of fable's and astra's round-2 drafts on T1-T4 of resource-futures-1222.

# Resource Futures R2 Review (argon)

## T1. Human attention, focus, understanding

- Framework error: both put non-numeric fields (`until`/`expiry`, fable's `depth`) in `last` (`cost/type` requires numbers);
  fable's `user.window/v1` also converts to time without naming which field.
- Missing scenario: deep-focus resumption cost (working-memory loss scales with interrupted task depth, not a flat per-break rate) and late-session decision-fatigue error drift.
- Keep fable F1 over astra Sensing: sensing is settled; pre-authorized break-through classes (never priced) is the real safety boundary.
- Keep Memory/Teaching forks (fable F2, F3); prefer astra's `permitted activities` over fable's `depth` ladder (one tap can carry high stakes).

## T2. Agent uncertainty and rating

- Framework error: fable's `agent.outcome/v1` rate-range compare needs a `coverage` input; `agent.rating/v1` inverts cost polarity
  (`bigger` = better vs `agent.risk/v1`); drop astra's derived `pending` gauge.
- Missing scenario: irreversible failures (bad push, data loss, leaked secret) cannot price as rework time/money; need a hard gate or tail-loss class.
- Missing resource: verification cost -- agent judges and calibration samples spend tokens, latency, and attention dispatch must price beside worker cost.
- Keep fable F1-F3 (same as astra's 3): rated judges sampled vs user, automate only checkable reversible jobs, probes + fallback trials; keep `human_returns` as a fact.

## T3. Full answer cost

- Framework error: fable's `llm.quota/v1` to-time breaks purity (needs `now`) and fails on rolling/multi-window quotas;
  `reset_at`/`expires_at` must be numeric or labels; drop astra's overlapping `in`.
- Missing gate: data-egress / privacy boundary (cloud vs local GPU) is a hard `claim` trait like T1 permission, not a price tradeoff.
- Missing resource: short-window RPM/TPM/concurrency limits cause 429 retries and backoff even when daily quota is ample.
- Forks: keep fable F1 (API-equivalent beside cash/quota, never summed), F3 (`needed_by`), and astra Fork 3 (shared GPU policy); drop fable F2 (already settled).

## T4. Code and C maintenance cost

- Framework error: drop fable's count-to-cost conversions on `code.size/v1` and `code.tidy/v1` (exposure != spend);
  split run-dependent `confirmed_faults` counters out of astra's static `code.safety/v1` gauges.
- Missing resource: build/test cycle cost (`#include` fan-out inflates incremental compile/test time on every edit, measurable in `cost.time/v1`).
- Missing scenario: persisted-state/wire compatibility (`save.json`, `registry.json`, `.sock` edits break live instances outside the source tree).
- Forks: keep astra Fork 1 (block on rules + confirmed faults, review rest -- less gameable than a ratchet) and fable F2 + F3 (bounded trials; payback cleanup); drop astra Fork 3 (T2's job).
