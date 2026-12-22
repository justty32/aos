fable's round-2 answer on T3 of resource-futures-1222: point by point on astra's draft, then the merged types and forks.

# T3, round 2

Agreed already: books in raw units with no total, price as a dated input, the invoice corrects and is never added, balances of different owners are not one pot, permissions come before prices, a free local model still costs waiting.

## 1. On astra's draft

- **One condition missing in the cache scene.** The arithmetic is right ($1.62 against $0.369). But as I recall the provider's rule, a cache entry can be read only after the first reply has started. Three designers sent at once each pay the write: about $0.78. Reuse needs one call to go first and a prefix identical from the first byte. Worth checking.
- **`llm.kv/v1` and my `llm.cache/v1`: combine as `llm.cache/v1`.** Astra described the local cache (bytes, eviction), I the provider's (expiry, unseen). Adopt astra's conversion, widened: a cache is worth its rebuild cost times the chance of reuse, in time locally and money remotely. That replaces my "no hub".
- **Night GPU scene: adopt; it corrects mine.** I priced the night job at electricity plus queue. Evicting the coding agent's prefix is a third cost.
- **`llm.allowance/v1` is my `llm.quota/v1`.** Keep `quota` (the user's word); adopt the `pool` label: several credentials can draw on one pool.
- **`llm.latency/v1`: adopt astra's form:** milestones from submission and a `statistic` label. Keep mine: fast start against fast finish is `incomparable` until the caller gives the answer length.
- **`llm.accelerator/v1`: adopt over my `host.energy/v1`.**
- **Adopt:** `in` is not compared beside its parts; diversity over cache reuse; a dropped call may still be billed; one call reported by four parties is one event.
- **New strain from astra's first scene:** his background summary went to a cloud model. What leaves the machine has no unit here.
- **Missing in astra, kept:** keep-alive as spending to hold a state; a quota forecast days early; a "needed by" time; whose hour is waiting.

## 2. Merged types

- `llm.tokens/v1`. Counters `calls`, `fresh`, `cache_read`, `cache_write`, `out`, `think`; labels `model`, `tier`. Measured by the provider's reply. Mixed directions are `incomparable`. To money with `llm.price/v1`; a missing breakdown is `missing`.
- `llm.price/v1`. Input: money per token class, by provider, account, model, tier, dated.
- `llm.quota/v1`. Gauge `remaining`, last `cap`, `reset_at`; labels `pool`, `window`, `unit`. Read from the provider or fitted from our ledger, with a range. Compare inside one pool and window. Never money; to time as seconds until reset.
- `llm.cache/v1`. Last `prefix_tokens`, `expires_at`; gauge `resident_bytes`; counter `evicted_tokens`; labels `model`, `scope`. Local is measured; remote is a belief confirmed by the next `cache_read`. To time or money as rebuild cost times a supplied chance of reuse.
- `llm.latency/v1`. Last `queue_sec`, `first_sec`, `finish_sec`; labels `workload`, `statistic`. To time by a named milestone.
- `llm.accelerator/v1`. Counters `busy_sec`, `energy_j`; gauge `waiting`. To money by an electricity price.

## 3. Measured and estimated

Measured: tokens by class, the milestones, local cache and device readings, the quota meter where shown, the invoice. Estimated: turns and tokens of a whole job, cache hits, the quota unit in tokens, displacement of others, the worth of an hour. Forecast, usage, price reading and final charge are four records; a missed cache hit corrects the forecaster, a price change does not blame the agent.

## 4. Forks

**F1. How does flat-fee use appear?**
- Cash and remaining quota only.
- **Those two, plus what the API would have charged, never added to cash (my pick).**
- The fee shared across calls.

**F2. When quota runs short, who acts?**
- Stop at the wall and tell him.
- **Tell him early from the forecast, with priced options (my pick).**
- A standing order of fallbacks under a money cap.

**F3. May the system go slower to pay less?**
- No.
- **Yes, up to a "needed by" time on each job (my pick).**
- Yes, guessing urgency itself.

Dropped as settled: astra's shared-machine fork (interactive first, as schedulers do).
