fable's round-2 answer on T2 of resource-futures-1222: point by point on astra's draft, then the merged types and forks.

# T2, round 2

Agreed already: the subject is an agent doing a kind of job, a network is a subject rated at its own boundary, member rows are never extra votes, forecasts are kept and scored against outcomes, probes weaken with familiarity, selection bends the evidence. No fact errors found.

## 1. On astra's draft

- **`agent.risk/v1`: adopt; I had no type for the forecast of one dispatch.** `p_late` apart from `p_wrong` is right: in astra's deadline scene the better agent loses within twenty minutes because of its queue.
- **`agent.rework/v1`: adopt; it absorbs my `task.failure/v1`.** Mine was the estimate, astra's the measurement, of one thing: measured in the ledger, predicted as an assessment. Add my `detect_sec` and `user_sec`.
- **`agent.outcome/v1`: combine.** Adopt `withdrawn`, first-time against repaired, and the labels `population` and `horizon`. Keep my `escaped`, `judge`, `said`. Reject the `pending` gauge: it is `assigned` minus the rest. Reject comparing by counts of bad outcomes: that needs equal exposure, which never holds; compare rate ranges.
- **`agent.rating/v1`: same type; adopt `coverage`.**
- **Keep my `task.size/v1`.** Astra's "difficulty band" needs a scale; seconds for a skilled person is one.
- **Common cause: adopt.** Two designers of one model family reading one source are close to one opinion. With my trio that beat the product of its members, it is one rule: no formula from members.
- **Calibration and ranking as two scores of a rating method: adopt.**
- **Astra's fork on human rescue: adopt as a fact, not a fork.** Record both (`human_returns`); the job says which matters.
- **Missing in astra, kept:** the agent's own "sure", scored; judge must differ from subject; decline with rounds and context; a silent model swap starts a new `epoch`.

## 2. Merged types

- `agent.outcome/v1`. Counters `assigned`, `passed_first`, `passed_repaired`, `rejected`, `unfinished`, `withdrawn`, `escaped`; labels `kind`, `judge`, `population` (probe, use, trial), `horizon`, `said`. Derived from an event log keyed by task id. Compare by rate ranges; overlap or unlike labels is `incomparable`. No hub.
- `agent.rating/v1`. Last `p`, `lo`, `hi`, `coverage`, `n`. Assessed by someone other than the subject, from outcomes plus a prior given as input. Disjoint ranges order. No hub; an input.
- `task.size/v1`. Estimates `human_sec` low and high, `files`, `lines`; labels `kind`, `checked_by`. To time.
- `agent.risk/v1`. Per dispatch: `p_fail`, `lo`, `hi`, `p_late`, `p_wrong`; label `deadline`. Unlike contracts are `incomparable`. To time or money by a rework estimate the caller supplies.
- `agent.rework/v1`. Counters `repairs`, `reassignments`, `human_returns`, `repair_sec`, `blocked_sec`, `detect_sec`, `user_sec`. To time by a named view (blocked or active), then money by an hourly reading.

## 3. Measured and estimated

Measured: assignment, delivery, exit state, test results before and after, a judge's dated verdict, rework events and seconds, the agent's stated confidence. Estimated: rating, size, risk, rework per failure, how far a probe carries to real work. A later verdict adds an event; it never rewrites the forecast. Withdrawn is not failed; pending at the cutoff is not passed. Work nothing checks has only sparse human verdicts, so an agent judge is itself a rated subject.

## 4. Forks

**F1. What counts as "passed" where no test exists?**
- Only his verdict.
- **Agent judges, rated against a sample of his verdicts (my pick).**
- Votes among peers.

**F2. Does the rating decide, or advise?**
- **A measured column beside his grade table; automatic only for jobs a test checks (my pick).**
- Automatic for everything under a cost limit.
- Advice only.

**F3. May dispatch spend to learn?**
- Nothing extra; learn from ordinary work.
- **Probes at each new model version, plus a small marked share of reversible jobs as trials, with an experienced fallback (my pick).**
- A scheduled standing benchmark.
