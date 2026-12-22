This is a vision of how aos might account for the full cost of getting an answer from a network of agents, including the resources that appear free until somebody else needs them.

# T3. What does this answer really cost?

## 1. Four scenes

**Monday, 08:55, five minutes before a meeting.** On the office laptop, the user's butler wants to turn three technical reports into one explanation the user can understand. A local model has no provider charge but an estimated 95 seconds of queueing and 80 seconds of generation. A cloud model estimates 18 seconds and USD 0.14. An agent familiar with the user's background has a warm conversation on a subscription account, with 6% of its current allowance left. The butler chooses the cloud model with a short, authorised summary of the user's background. The explanation takes 42 seconds to read instead of an estimated six minutes for the original reports. The user sees the conclusion before leaving; the subscription allowance remains available for work that needs the longer conversation.

**11:20, three designers receive a common brief.** On the workstation, the moderator has 60,000 input tokens of background and expects three rounds of discussion. Provider A charges USD 3 per million fresh input tokens, USD 3.75 for cache writes and USD 0.30 for reads. Its three designers can reuse the same prefix within one permitted cache scope. Nine fresh readings would cost USD 1.62; one write and eight reads would cost USD 0.369, excluding changing material and output. But the moderator also wants an independent opinion from provider B. It sends two designers through A and one through B, accepting a second cold start. The network's earlier reviews suggest that diversity is worth more than the last few cents of reuse.

**15:45, the accounts disagree.** A lead on the desktop sees a company account with USD 22 remaining this month, a personal prepaid account with USD 8, a subscription approaching its five-hour limit, and a second subscription reserved for a particular CLI. The first subscription reports that the next long turn may exhaust its allowance. A worker estimates another 40,000 input tokens and two exploratory rounds. The lead cannot add these balances into a pot or silently change credentials. It finishes the independent local analysis, holds the subscription work and presents one choice: wait until 17:10, or authorise an estimated USD 0.65 on the eligible paid route. The user's personal balance does not become company capacity.

**23:30, the home GPU is apparently free.** A background assessor wants to give a new agent fifty questions to improve tomorrow's dispatch ratings. On the home server, a local model is already resident; its KV cache occupies 11 GiB, including a warm prefix belonging to an interactive coding agent. The assessor predicts 48 minutes of generation and eviction of that prefix. Tomorrow's first coding turn would then need another 35 seconds of prefill. A smaller batch fits beside it. The assessor takes twelve questions that best distinguish the uncertain skills and leaves the rest. At 23:38 the user returns unexpectedly; the coding agent answers without rebuilding its context. The night's provider bill is still zero.

## 2. What the framework sees

**`llm.tokens/v1` — work requested and billed.** Counters: `calls` in calls and `in`, `out`, `fresh`, `cache_read`, `cache_write` in tokens. Labels identify model revision, tokenizer and accounting convention. Provider usage or an adapter measures a call; an agent estimates its next turn. Compare like conventions componentwise over disjoint token classes, not `in` alongside its constituents. Different tokenizers or opposing movements give `incomparable`. Convert to `cost.money/v1` using an explicit `llm.price/v1` reading for the applicable provider, account, model, tier and cache terms. Missing breakdown under differentiated pricing means `missing`, not an assumed cache hit.

**`llm.allowance/v1` — access still available.** Labels identify an opaque account, provider, entitlement pool, window and unit (request, token, credit or provider-defined point). `remaining` is a gauge in that unit; `capacity` and `reset_at` are last readings in the same unit and UTC seconds respectively. An account endpoint measures them; a human may supply a dated estimate. Compare remaining quantities only within the same pool and window. Separate credentials may draw from one pool. No general hub conversion: a subscription point is not a refundable fraction of the monthly fee. A caller can separately assess the time until usable capacity returns.

**`llm.latency/v1` — when the answer arrives.** `queue_sec`, `first_sec` and `finish_sec` are last readings in seconds from submission to admission, first useful output and completion. Labels give workload class, observation boundary and statistic (observed, median or p95). A request probe measures; a dispatcher predicts from comparable traffic. Compare matching workloads and statistics componentwise; earlier first output but later completion is `incomparable`. Convert directly to `cost.time/v1` with an explicit choice of milestone. These clocks overlap; a streaming explanation and a final design document care about different milestones.

**`llm.kv/v1` — reusable computation in residence.** Labels identify model, execution scope, cache representation and permitted sharing domain. `resident_bytes` and `reusable_tokens` are gauges; `peak_bytes` is a peak; `evicted_tokens` a counter. A serving engine measures local occupancy and prefix matches; a remote provider may expose only billed reads. Compare like scopes by footprint and eviction burden for equal reuse benefit; otherwise `incomparable`. Convert an eviction to estimated replacement time using supplied prefill throughput and a probability of reuse before natural expiry. Occupancy alone has no universal cash value.

**`llm.accelerator/v1` — shared local service.** Device and service class are labels; `busy_sec` and `energy_j` are counters in device-seconds and joules, `waiting` a gauge in requests. Device probes measure the machine; attribution to one of several batched requests is an assessment. Compare like devices and scopes componentwise. Energy converts to money with an explicit electricity tariff; busy seconds convert to device time, not automatically to somebody else's waiting time. A zero provider tariff says nothing about either.

A provider's invoice line is already `cost.money/v1`. It can correct a token-based estimate; it is not another purchase to add to it.

## 3. From estimate to receipt

Before dispatch, the candidate is an entire way to finish the job: explanation, designers, moderator, possible repair and final delivery. A self-claim might describe one turn. Another assessor predicts the number of turns, likely output length, cache reuse and probability of needing a second opinion. The caller selects the relevant assessment rather than summing a network total with its members' claims.

Afterwards, the LLM ledger can establish calls and elapsed time; agent usage can distinguish known token reports and some cache classes. An ECA slot's holding time also includes time when no model is generating. None alone establishes the provider's final charge. A disconnected request may still have been billed.

Suppose the moderator predicted eight cache reads but observed five. The other three requests arrived after expiry. Keep the original forecast, the actual usage, the price reading used and the eventual charge. Future assessments of a discussion with long human pauses should expect fewer hits. A provider's price change should not be mistaken for a decline in the agent's efficiency.

For the user, a useful receipt might read: **USD 0.84 paid, 12 subscription points consumed, 9 local GPU minutes, 74 seconds until delivery, 51 seconds of human reading.** The figures answer different questions. Ten workers running for a minute each need not make the user wait ten minutes.

## 4. Where today's design strains

- **Overlapping accounts of one event.** A worker, its lead, the LLM kernel and the provider may all report the same call. A network needs attributable work and a way to recognise repeated observations without losing independent evidence.
- **Prices depend on history.** Tier boundaries, prepaid commitments, rolling allowances and shared cache writes make the next call's price depend on other calls. A pure conversion needs a sufficiently rich, dated account state, not just a constant rate.
- **One user's saving can be another's loss.** Batching, cache eviction and GPU contention couple otherwise independent jobs. The cost of accepting a job includes a forecast of what would have happened without it.
- **Quality changes the bill.** A cheap first answer followed by three repairs can cost more than a reliable first answer. Comparing dispatch alternatives needs the outcome forecasts from T2 and the human effort from T1, while retaining their uncertainty and separate units.

## 5. Two choices for the user

1. **How should prepaid access appear in everyday decisions?** My pick: show marginal cash charge and remaining entitlement separately, with subscription fees visible in a period account. Alternatives: allocate the fee across calls, or assign scarce allowance a user-chosen replacement price. Each makes a different route look cheap near renewal.
2. **Who gets the benefit of a shared machine's spare capacity?** My pick: protect interactive responsiveness and let background learning use the remainder. Alternatives: divide capacity into standing shares, or let all work compete by expected value. The last may finish more work overall but makes an unexpected return to the keyboard less predictable.
