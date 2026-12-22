fable's round-1 vision for T3 of resource-futures-1222: what the resource framework sees when agents spend money, tokens, quota, cache and waiting time across many accounts, providers and a local model.

# T3. Cost: the combined picture

All figures below are made up for illustration. Price ratios follow today's public ones (cache read about 0.1x input, cache write 1.25x, batch about half).

## 1. Scenes

**Tuesday 10:00, quota.** The subscription account shows its 5-hour window at 64% and its week at 91%; the week resets Saturday 08:00. From the last three days' burn the framework forecasts the week runs out Thursday between 10:00 and 20:00. It tells him now, not Thursday, with three options: cut the design trio to one designer; move the test-fixing jobs to the API key for about $38; or stop Thursday and wait. It does not touch the second account: that one is allowed only for eca. A permission is a rule, not a price.

**Tuesday 11:20, cache.** A worker holding 140k tokens of context asks the lead a question and waits. Its cache lives 5 minutes. A next call inside that time costs about $0.04; after it, about $0.53. The lead is busy for 7 minutes. One keep-alive call at 4:30 costs $0.04 and saves $0.49. The same arithmetic says stop after about eleven pings: past an hour, letting the cache die is cheaper. The framework sees a state with an expiry, not a spend.

**Tuesday 23:00, the local model.** A job: translate 400 files, about 9M tokens in and 3M out. Cloud now: $14, done in 40 minutes. Cloud batch: $7, by tomorrow night. Local model: no token price, about 6 hours of the one GPU, 1.8 kWh, $0.25, done 05:10. Nobody reads the result before 09:00, so the waiting hour is priced near zero and local wins. The same job at 14:00, with a lead and two workers blocked and the GPU already serving the translator, goes to cloud. Same operations, different inputs.

**Wednesday 10:08, latency meets his window.** He opens the phone for 240 seconds (T1). The answer needs about 600 tokens. Model X starts in 4 s and writes 80 tokens a second: it lands in 12 s. Model Y is rated higher (T2) but thinks 70 to 150 s first; its slow case misses the window once his reading time is taken out. X answers now; Y's deeper answer is queued for the desk.

**Friday, one question's bill.** One decision brought to him cost: 2.1M tokens on two providers, 1.4% of a week's quota, 38 minutes of wall time, a share of a 12-task probe (T2), and 90 seconds of his reading (T1). The books hold five rows in five units and no total. A caller who supplies this week's prices gets one: $6.20 of agent work, $1.50 of his time.

## 2. Types

- **`llm.tokens/v1`**: spend. Counters `in`, `out`, `cache_read`, `cache_write`, `think`. Labels `model`, `tier` (now, batch, priority). The provider's reply is the measurer. Compare field by field; mixed directions or different labels are `incomparable`. To money with input `llm.price/v1`.
- **`llm.price/v1`**: an input, not a cost. Money per million tokens for each counter above, per model and tier, with the date it holds from. The provider publishes it; a person or a probe copies it. A flat-fee account has no row here.
- **`llm.quota/v1`**: the limit side. Last readings `used` and `cap` in the provider's own unit (often only a percent), `resets_at`, `window_sec`; label `window` (5 hours, week). One series per account. Read from the provider where it shows one, otherwise estimated from our own token ledger with a low and a high. Compare only inside one account and window. It is never spent as money; when it is gone it converts to time, the seconds until reset.
- **`llm.cache/v1`**: a state. Last readings `prefix_tokens`, `expires_at`; labels `model`, `ttl`. One series per account and agent. Assumed from our own last call, confirmed only by the next reply's `cache_read`. No hub and no compare: it is a condition on a prediction ("this price holds if called before 11:25").
- **`llm.latency/v1`**: waiting. Per call, measured: `queue_sec`, `first_sec`, `out_sec` beside the token count. As an assessment: each with a usual and a slow value (half and 95% of calls). To time directly. A model that starts fast but streams slowly against the reverse is `incomparable` until the caller gives the answer length.
- **`host.energy/v1`**: counter `joules`, peak `vram_bytes`, counter `busy_sec`. Measured by the machine. To money with an electricity price.

The local model needs no type of its own: a price row of zero, an energy row, and a queue that is usually the whole cost. An account is a series, not a type. Money and time stay the hubs.

## 3. Measured and estimated

Measured after the fact: tokens by class per call, the three latency parts, joules, the quota percent where the provider shows it, and, once a month, the invoice.

Estimated before: a task's tokens (from its size and past jobs of its kind, T2), whether the cache will still be warm, what one percent of quota is worth in tokens, how slow a model is at this hour, and what an hour of waiting is worth.

Correction: every forecast is stored with its inputs and joined to the ledger row of the call it was about. The invoice is the ground truth for money: ledger times price table should equal it, and the difference names what the table misses (a tool fee, a changed price, a class of token nobody counted). The quota unit is fitted the same way: tokens we burned against percent the meter moved.

## 4. Strains

- **A rate that depends on where you stand.** Flat-fee tokens cost nothing until the wall, then cost waiting. Cached tokens cost a tenth, if called in time. One declared hop with a supplied rate assumes a straight line; these are steps.
- **Three honest prices for one flat fee.** Marginal (zero), share of the fee, and what the API would have charged. Keeping raw units in the books is what saves the design here, but every assessment must say which view it used.
- **The cost lands on someone else.** Holding the GPU or eating shared quota delays other agents. An assessment has one subject; displacement has two.
- **Whose hour.** Time to money needs an hourly reading, and a job has several waiters: a blocked worker, a blocked lead, him. At night none; in his 240 seconds, a lot. The reading is a sum over waiters, and it moves.
- **Inputs with dates.** Prices, latency and quota rules change. Replaying an old decision needs the table as it was that day.
- **State we cannot see.** The provider's cache and quota are known only by their effects. The framework holds a belief about another party's state.
- **Rules before prices.** Which account may serve which job is settled before any comparison, and nothing converts it.
- **Spending to save.** Keep-alive pings, probes and teaching cost now and pay later, in another type.

## 5. Forks

**F1. What is a flat-fee token worth?**
- Nothing until the quota is near; treat it only as a limit.
- **What the API would have charged, shown beside the limit (my pick).** It makes waste visible and says what a week of quota is worth protecting.
- A share of the monthly fee.

**F2. When quota runs short, who acts?**
- Today's rule: stop at the wall and tell him.
- **Tell him early from the forecast, with priced options; he picks (my pick).**
- A standing order he writes once: fallbacks in order, under a money cap, taken without asking.

**F3. May the system go slower to pay less?**
- No; always the fastest route allowed.
- **Yes, up to a "needed by" time on each job; with none given, the next time he is at the desk (my pick).** This opens batch pricing, the night GPU, and letting caches die.
- Yes, and the system guesses urgency itself.
