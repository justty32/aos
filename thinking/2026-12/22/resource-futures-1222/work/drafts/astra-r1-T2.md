This is a vision of how aos might learn which agents and agent networks to trust with which jobs, and put a price on the uncertainty that remains.

# T2. Will this agent get the job done?

## 1. Four scenes

**Monday, 08:40, a new worker arrives.** On the office desktop, the lead has a new model available through an existing agent. There is no work history for this combination. Before giving it a kernel review, the lead offers twelve short questions drawn from earlier incidents, with the original conclusions withheld. The worker finds seven of eight ordinary mistakes but only one of four involving concurrent state changes. Its predecessor found three of those four. The assessor reports promising reading ability, weak evidence about concurrency, and considerable uncertainty about both. The lead gives the newcomer an independent reading assignment, not sole responsibility for deciding whether a shutdown sequence is safe.

**Tuesday, 11:15, a deadline approaches.** On the laptop the user asks for a small change to an existing command. Agent A has completed 46 of 50 comparable jobs without correction; B has completed 29 of 35. But A has six jobs ahead of it. For delivery within twenty minutes the dispatcher estimates failure probabilities of 0.38 for A and 0.22 for B, including queue delay. For eventual correctness A still looks better. The dispatcher sends B the change and reserves a short review by A. It has a separate assessment of that arrangement; it does not pretend that adding A's review makes B infallible.

**Wednesday, 14:00, the lead divides a job.** On a workstation a lead sends three workers to investigate a discrepancy between an agent's usage, the LLM ledger and the provider's bill. Each worker usually answers its own kind of question correctly more than 90% of the time. The network has nevertheless delivered only six correct reconciliations in ten attempts. Twice the lead added two accounts of the same spend; once two workers interpreted `in` differently; once a worker never returned. A slower arrangement with one worker following a single call through all three accounts has succeeded nine times in eleven. The dispatcher chooses the latter for today's disputed bill. It also keeps the lead's strong individual reading score.

**Friday, 19:30, a design trio disagrees.** On the home desktop, three designers independently consider whether an accounting reset should invalidate a comparison. Two agree immediately. The third points out that deleting old history can change a total without resetting the underlying counter. The moderator sees that the agreeing pair share a model family and the same source digest. On previous design questions a minority objection from this third designer has survived final review seven times in twelve. The moderator spends another round on the objection rather than closing by majority. A month later the user still likes the design, but an overlooked case has required a revision. Both outcomes belong to the trio's record.

## 2. What gets rated

The subject of a rating is an agent doing a particular job, not a model name alone. Its revision includes the model, instructions, available tools and relevant experience. A network is also a subject: members, roles, handoffs, stopping rule and final decision maker. Changing the moderator can change the network even when all three designers stay.

**`agent.outcome/v1` — observed work.** Labels identify task class, difficulty band, acceptance criterion, evidence population (advance questions or live work), and observation horizon. Counters in tasks: `assigned`, `accepted_first`, `accepted_repaired`, `rejected`, `expired`, `withdrawn`. `pending` is a gauge in tasks. The dispatcher observes assignment and delivery; a checker, reviewer or human judges acceptance. Compare completed cohorts under matching labels and equal exposure by their adverse outcome counts, componentwise; mixed directions or unlike cohorts give `incomparable`. No hub: ten wrong answers do not specify ten equal losses.

**`agent.rating/v1` — ability under stated conditions.** For a task class and criterion, `success`, `lo`, `hi` are last estimates of probability and its interval in [0,1]; `coverage` is a last fraction, `evidence` a last count of relevant judged tasks. Labels identify difficulty scale, rating method and population. An independent assessor estimates these from outcomes; an agent's self-assessment remains a separate view. Compare like scales and coverage: disjoint intervals give `less` or `greater`, identical estimates and bounds `equal`, other overlaps `incomparable`. Higher means greater ability. No hub: ability alone says nothing about the consequences of failure.

**`agent.risk/v1` — forecast for this assignment.** Labels identify the task, success criterion, deadline and scenario. `p_fail`, `lo`, `hi` are last probability estimates and bounds at a stated coverage. `p_late` and `p_wrong` are last fractions for named failure modes, which may overlap. The dispatcher assesses each candidate, including whole networks, using ratings, task features and current readings. Compare `p_fail` intervals as for rating, with lower now preferable; unlike contracts are `incomparable`. A declared conversion to `cost.time/v1` takes an explicit estimate of recovery seconds conditional on failure: expected recovery time is `p_fail × recovery_sec`. No conversion for damage the caller cannot express that way.

**`agent.rework/v1` — consequences observed.** `repairs`, `reassignments` and `human_returns` are counters in events; `blocked_sec` and `repair_sec` are counters in seconds, with labels for the affected party and accounting boundary. The lead measures handoffs, a clock measures intervals, a human identifies work attributable to the failure. Compare like scopes componentwise; trade-offs are `incomparable`. Convert to time by a named accounting view, e.g. blocked elapsed time or active repair time. They can overlap. A supplied hourly value allows a subsequent money conversion.

For example, a 0.2 chance of needing 900 seconds of repair represents 180 expected seconds, not a reservation of three minutes and certainly not a guarantee. A caller concerned with a hard deadline may care more about the 0.2 than the 180.

## 3. How the forecasts improve

A successful model call, an agent finishing a round, a worker delivering a document and a user accepting its conclusion are four different observations. Today's call and usage records establish some of the first two. They do not establish the last two.

Advance questions give a newcomer a starting assessment. Familiar questions, leaked solutions and narrow coverage weaken it. Real work supplies different evidence: the task as assigned, help received, original forecast, delivered result, judgment and later correction. A task withdrawn because the user changed direction is not a failed answer. An unanswered task still pending at the observation cutoff is not a success.

Suppose a dispatcher predicted about 10% failure on forty comparable jobs and eleven failed. The forecasts were too optimistic for that group. Were eight failures on one newly introduced tool? Did the leads quietly rescue difficult jobs previously counted as solo successes? The next assessment can distinguish those conditions without rewriting the old predictions. Calibration asks whether stated probabilities come true; ranking asks whether the better candidate was identified. They are different achievements.

For a network, the final deliverable is one observation. The members' contributions are additional, linked observations, not extra independent votes for the network. A worker can correctly warn of a problem that the lead ignores. Conversely, a good moderator can rescue poor drafts. Both facts matter to the next dispatch.

## 4. Where today's design strains

- **A task needs an identity across attempts.** One assignment may span parked rounds, retries, a replacement worker and delayed human judgment. Per-call ledgers alone cannot say who finished it or at what cost.
- **Uncertainty has structure.** Three agents may fail together because they share a mistaken premise. The framework needs room for common causes, conditional estimates and evidence shared across assessments. Multiplying individual success rates assumes too much.
- **Dispatch changes the evidence.** The best-rated worker gets the hardest jobs; a newcomer gets easy ones or no work at all. A useful comparison needs difficulty and selection context, not just a lifetime win percentage.
- **Judgment can mature.** A design accepted today may prove awkward next month. Assessments need distinct horizons and attributable revisions. User preference, factual correctness and durability need not collapse into a single grade.

## 5. Two choices for the user

1. **Should dispatch spend resources learning about less familiar agents?** My pick: allow a small explicit exploration allowance on reversible work, with an experienced fallback. Alternatives: use newcomers only on advance questions, or always choose the current best estimate and learn from ordinary dispatch alone.
2. **What counts as a successful network when the user has to intervene?** My pick: retain two ratings, final quality and independence from human rescue, and let the assignment say which matters more. Alternatives: count any accepted result as success, or require acceptance without intervention. A network worth consulting may still be a poor choice to leave working overnight.
