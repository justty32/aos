fable's round-1 draft for T2 of resource-futures-1222: agent failure and rating as resources, in five scenes, with the types they need.

# T2: agent uncertainty and rating

Today dispatch follows a grade table of the user's felt numbers, and one probe (one question, one run each, 2026-10-09). Outcomes exist only as prose in commit messages. The scenes assume they are recorded. All figures in the scenes are made up.

## 1. Scenes

**A new model, Monday 09:00.** `gpt-7-sol` appears in the proxy's list. The lead runs the house probe set on it: 12 read-only review tasks cut from this repo's own history, each with known findings (the 10-09 probe, grown). It finds 9 of 12 in 11 minutes for $0.80. With 12 samples the pass rate is 0.47–0.91: too wide to place. The model gets a provisional row marked `probe`, and for a week it is given only jobs a test can check.

**Two jobs, 10:15.** Job A: edit a spec page; decl tests will check it. Job B: design a file format; nothing checks it but the user.
- A: sonnet passes this kind 0.80–0.90 at $0.30; opus 0.93–0.98 at $2.10. A failure is caught by the test and costs one redo. Expected cost at the middle of each range: sonnet $0.35, opus $2.20. Sonnet goes.
- B: a failure escapes to the user and costs 20 minutes of his hour, far more than any redo. Fable goes. The rating did not decide; rating times failure price did.

**The record, Wednesday.** A worker reports "done, sure". The test run adds 0 new failures (measured). A reviewer finds two errors (another's assessment). On Saturday the user reverts the commit (a late outcome). Three rows, three judges, one task id. The worker's "sure" is kept beside them: over a month its "sure" was right 71% of the time, so its word is discounted to that.

**A network, Thursday.** The design trio with a moderator (this line's shape) has finished 9 lines; the user accepted 7 without rework. A single designer: 11 of 19. The trio costs 3.4 times as much. Its rate is not the product of its members' rates: members catch each other (12 errors found and fixed inside before the user saw any). A relay of five workers with no checker is the opposite: 0.9 each gives 0.59. So a network is rated at its own boundary, as one subject named by its shape: process file, roles, models.

**Drift, Friday 16:00.** A worker is at round 70 and 110k context. Records for this model show the pass rate falling from 0.88 under 60 rounds to 0.61 above. The lead hands off; the user's felt rule ("hand off at about 60 rounds") now has a measured column beside it. The same night the provider swaps the model behind an unchanged name; the probe's run time shifts by 40%, which starts a new `epoch`: old evidence is kept and no longer counted.

## 2. Resource types

- **`agent.outcome/v1`: what happened (the evidence).** One series per subject. Counters `tasks`, `passed`, `failed`, `unfinished` (parked, crashed, cut off), `escaped` (accepted, found wrong later), `redos`. Labels `kind` (review, spec edit, design…), `judge` (`test`, `reviewer`, `user`), `said` (the agent's own word: `sure`, `unsure`, none). All measured. Merge sums within equal labels; `merge_by` coarsens. Compare is a program: it compares the two pass-rate ranges and answers `incomparable` when they overlap, or when `kind` or `judge` differ. No hub: evidence is not spent.
- **`agent.rating/v1`: the estimate read off the evidence.** `p_low`, `p_high`, `n`; labels `kind`, `from` (`probe`, `use`). It is not stored as truth: it is derived from outcome counts plus a stated prior passed as an input, and carried as an assessment with `source.method` `probe`, `run`, `human` or `self`. To the hubs it behaves like a price table, not a cost: it is the *input* that turns a task into expected cost.
- **`task.size/v1`: what a job demands.** Estimates `human_sec` (how long a skilled person would take, low and high), `files`, `lines`; labels `kind`, `checked_by` (`test`, `reviewer`, `user`, `none`). Measured by the lead before dispatch, corrected after. Hub: time, directly. An agent's ability can be stated on the same axis (the task length it passes half the time, as METR does), so demand and supply compare in seconds.
- **`task.failure/v1`: the price of one failure.** `redo` (a cost in the agent's own types), `detect_sec`, `user_sec` (if it escapes). Hub: money, through tokens and through the user's hour. Expected cost of a dispatch = run cost + (1 − p) × this. It is `incomparable` whenever a needed price is missing.
- **A network needs no new type.** Its subject is a shape; outcome and rating apply as they are. Inner rows (a reviewer caught a member) are separate series and are never added to boundary rows: the same work seen at two levels.

## 3. Measured and estimated

- **Measured:** exit codes; rounds stopped, parked, retried; test failures before and after; a reviewer's error count; the user's verdict (accepted, rework, reverted); tokens and seconds; the agent's stated confidence.
- **Estimated:** the pass chance of the next task; a task's size; how far a probe score carries over to real work; a network's rate before it has run.
- **Hard to measure at all:** the quality of work nothing checks (design, writing). Only a human verdict, sparse and late. An agent judge is itself a subject with a rating: how often it agrees with the user.
- **Correction:** every dispatch records the rating reading it used. The outcome joins by task id. Two things are scored: the agent (new counts) and the rating method (was "0.85" right 85% of the time, a Brier score). Probe scores are checked against use scores for the same kind; a probe that stops predicting use is retired. A new model version or system text is a new `epoch`.

## 4. Strains on today's design

- **A benefit, not a cost.** The framework describes what is spent. A rating is never spent; it enters only as an input to a conversion. That fits, but an assessment today has `needs`, `traits` and `cost`, and none of them is the place for "passes 0.85 of the time".
- **Ranges.** `p_low`/`p_high` in a flat stat works only with a compare program per type; `.scalar` returns one number and loses the width. T1's focus needs the same thing, which suggests a shared kind.
- **Conditions multiply.** A rating depends on kind, size, context fill and who checks. Cells get sparse; `merge_by` can coarsen but nothing says how a thin cell borrows from its neighbours.
- **What is the subject.** `{object, op, rev}` assumes a thing with a revision. An agent is a model plus system text plus tools plus a growing history; a fork child starts with its parent's learning. Does it inherit the rating?
- **Who may write an outcome.** A self-claim is "a statement, not proof", but here the incentive is direct: an agent scored on outcomes it reports. Judge and subject must differ, and the framework has no notion of that.
- **Late and revised outcomes.** A revert three days later changes a `passed` into `escaped`. Counters only grow; the row needs to be an event log from which counts are derived.
- **Selection.** Dispatching by rating starves low-rated agents of tasks, so their rating never corrects. A record must be able to say "this dispatch was a trial".
- **Probes rot.** A fixed set leaks into context and training; the score climbs and means less.

## 5. Forks for the user

**F1. What counts as "passed" where no test exists?**
- Only his verdict: true, sparse, spends his attention.
- **Agent judges, rated against a sample of his verdicts (my pick).**
- Votes among peers: cheap, shares the peers' blind spots.

**F2. Does the rating decide, or advise?**
- **A measured column beside his grade table; the lead still decides; automatic only for jobs a test checks (my pick).**
- Automatic for everything under a cost limit.
- Advice only, everywhere.

**F3. How much may be spent on finding out?**
- Nothing extra: learn only from real work.
- **Probes at each new model version, plus a small share of checkable jobs given to cheaper models as trials (my pick).**
- A standing benchmark rerun on a schedule.
