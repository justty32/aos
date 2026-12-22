This is astra's round-2 synthesis of T3: comparing the full cost of answers across providers, accounts and shared local machines.

# T3. What does this answer cost?

## 1. Response to fable

- **Corrections.** Twelve $0.04 pings still cost less than $0.49 saved, assuming each renews the prefix. Today's LLM ledger measures completion including waits and hooks, not three latency stages. A pure conversion need not be linear.
- **Keep:** early quota warning with priced choices, permission before price, the phone reading window, the multi-unit receipt, dated inputs and uncertain provider state.
- **Cache:** combine expiry with my shared-prefix scene. A ping spends quota too; its benefit depends on another call actually arriving. Preserve the option of paying for an independent opinion.
- **Local translation:** adopt the batch alternative. Compare routes meeting the deadline and quality requirement, including expected repairs and displacement of interactive work.
- **Tokens and price:** adopt tier and explicit price readings. Reasoning tokens may already be in output; price disjoint classes only.
- **Quota:** combine as allowance per entitlement pool. Reject automatic conversion to reset time: multiple windows can bind and a rolling allowance may recover gradually.
- **Cache and energy:** distinguish remote cache predictions from local KV occupancy. Keep device energy and busy time together; device-wide VRAM peak is not KV size.
- **Latency and waiters:** keep milestones from submission. Value each affected party's additional delay separately; neither summed waits nor summed hourly rates necessarily describe delivery time.
- **Flat fees and spending to save:** keep distinct valuation views. Compare the future with and without a probe, ping or eviction; credit savings only once.

## 2. Merged types

Compare matching labels componentwise unless noted; mixed directions or unlike scopes are incomparable.

- `llm.tokens/v1`: adapter counters calls, in, out, fresh, cache_read, cache_write, think. Compare disjoint classes under like tokenizer and billing conventions. To money with `llm.price/v1`; missing required breakdown gives `missing`.
- `llm.price/v1`: provider's last rates per million by class and effective date; labels currency, provider, plan, model and tier. Compare like tariffs. Conversion input, not spend.
- `llm.allowance/v1`: provider or assessor's remaining gauge, last capacity and reset_at; labels pool, window and unit. Compare remaining within one pool and window. No general hub.
- `llm.cache/v1`: assessor's last prefix_tokens and expires_at by permitted sharing scope and model. Predictive condition only; no compare or hub.
- `llm.latency/v1`: probe's last queue_sec, first_sec, finish_sec from submission; labels workload, boundary and statistic. Convert one milestone to time.
- `llm.kv/v1`: engine gauges resident_bytes and reusable_tokens, peak_bytes peak, evicted_tokens counter. Compare burden at equal reuse benefit. Evictions to replacement time with prefill rate and reuse probability.
- `llm.accelerator/v1`: device counters busy_sec and energy_j, peak vram_bytes, waiting gauge. Busy time to device time; energy to money with electricity tariff.

## 3. Evidence and correction

Observed calls, reported usage, meter readings and invoices have different boundaries. Cache survival, task length, quota depletion and delay imposed on others are forecasts. Match predictions and dated inputs to later readings. Reconcile invoices by billing period; never add the invoice to its token estimate or a network total to its members.

## 4. User forks

1. **Subscription value:** marginal cash plus remaining allowance, fee shown separately (my pick); API replacement value; or allocated monthly fee.
2. **May work wait to save money?** Until an explicit needed-by time (my pick); always take the fastest eligible route; or infer urgency from activity.
3. **Shared GPU:** protect interactive responsiveness and use spare capacity for background work (my pick); standing shares; or compete by expected value.

Account switching is already settled: warn early, stop when quota is tight and let the user choose.
