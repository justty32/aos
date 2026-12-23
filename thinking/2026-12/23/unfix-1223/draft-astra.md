Astra's independent first draft (stage 2) on not fixing policy in aos: keep promises stable and decisions local.

# draft-astra

## Q1. What hurts most

Ranked by cost of choosing differently. Paths under `proto9/` unless noted.

1. A4/C6 `lib/llm/kernel/llmklimit.py:11`: closed readings; let managers accept owner-supplied measurements and tests.
2. C3 `spec/agent/main/llm.md:34`: failed work joins the next request; let callers require independent results.
3. A18 `spec/impl/std/limit/main.md:69`: forecasts cannot block; each kernel chooses sufficient evidence.
4. A5 same page: three responses to excess; let managers choose supported responses including asking or stopping.
5. D inheritance: only env travels readily; let tree owners pass defaults down branches.
6. A16 `lib/llm/kernel/llmkused.py:57`: missing usage counts as zero; let payers price uncertainty.
7. B10/A19 `spec/proc/hook/main.md:94`: missing hook admits work; let installers declare it essential.
8. C1/D1 `lib/agent/agentbaseconst.py:18`: every tool gets 300 seconds; let agent owners set allowances.
9. A1/A10 `spec/llm/kernel/main.md:130`: one blocked caller stalls others; let kernels schedule.
10. E4 CSV `table.py:142`: one improvement test; let job owners supply the comparison.

**Test:** Would different choices cause misreading or break a promise someone relies on? Fix that meaning or promise, not the tradeoff.

- A20 keep exit 5 for blocked work; don't infer permanent failure or that nothing started (drop can cut a sent call).
- A6 keep refusal on broken tables in the standard manager. Never silently discard limits. Others could retain the last valid table and report its age.
- B10/B11 distinguish missing from crashed hooks without mandating opposite decisions.
- A17 keep the numeric judge deterministic; allow a separate adviser, never recursive model calls under the accounting lock.
- A5 close action names per interface, not across all managers.
- A15 keep `day` UTC and ledger dates unchanged; name other windows differently.
- A1 FIFO is a good default; advertise order before changing the promise.
- "who = path" is false for llm. `spec/llm/kernel/main.md:116` accepts self-reported names. Keep literal accounting labels, never proof of authority.

## Q2. The rule

Fix what others must understand and what we promise them. Leave decisions with whoever bears their consequences, within permission given. Ship a working default and name its owner. Show how to differ and see what won. Don't build settings for every imaginable difference.

"Mechanism in spec, policy in settings" misses replaceable programs. Unix fixes how pipes connect, not which filter runs; Plan 9 fixes file operations but lets processes arrange names for resources. Both constrain what success means. A spec can require a choice too: consent for irreversible loss (A23) is a promise, not merely a hook.

Use D8's overlay: shipped, explicitly passed branch defaults, node, permitted call overrides. Pass a defaults file reference through exec env; no ancestor search. Show effective value, source and reread time. Each resource owner enforces its conditions; callers may decline but cannot relax another's cap. Shared budgets need one accounting owner, not copies in children.

Test sibling kernels on one install and forecast. One admits, one refuses; both explain why. Remove the override and repeat. If that needs source edits, the default is fixed.

## Q3. Effects, including trust

One question fits: **given this evidence, may I do this, and why?** One arithmetic does not. Keep numeric differences in `spec/impl/std/limit/main.md:9` as a calculator, not a universal definition.

Record subject, observation or prediction, source, time/scope, value and meaning, including unknown. Name the test and decision point. Success needs passes, attempts, cases and judge; a failed unseen case can veto adoption without becoming a price. Allow nonnumeric tests. Report stoppability and possible excess.

Trust is a grant, not a claim about competence. The user grants an agent authority for a class of changes; his keeper prices them, initially one credit per qualifying adoption. The keeper checks the change, records grants and spending outside worker control, and commits spend and selected version together, once per adoption. Insufficient balance: leave pending, ask once for a scoped refill, resume only on his grant. No earning credits from successes, copying on fork or claiming another's `--from`. Shared writable accounts cannot enforce this alone. Trust doesn't buy unrelated consent.

C attention: shown-to-answer includes absence. Estimate reading from text and unfamiliar terms, thinking from alternatives, answering from ticks versus typing. Calibrate with optional active intervals and feedback; residual time isn't measured thought. Keep estimates separate, missing observations unknown, track per asker including forwarded work.

E4 proof: replay CSV summaries with today's comparator and one requiring every unseen case to pass. Show different recommendations. Give a simulated keeper one credit; try two qualifying changes, repeat the first request, then refill. Check version and balance each time. `trial.py:139` automatically keeps even the first usable version; separate comparison, storage and adoption.

## Q4. Why we keep doing it

E1's "Pick one", "your final position" and "a recommendation each" turn local differences into votes. `wf/workflows/common/user.md:20` reserves direction for him; we send him implementation differences. Even this request ranks fixings before asking who needs alternatives. E2's 1/20 doesn't mean all twenty should have been delegated.

Brief:

> Before proposing a fork, show two legitimate users wanting different behavior. Can both work under one promise? Name chooser, default, override, failure behavior and test. Without a second use, keep it simple and state what isn't promised.

In `wf/workflows/dispatch/aos-teams/08-誰做什麼.md` and `09-五件常做的事.md`:

> Review promise and default separately. Agreement on a default doesn't make it mandatory. Send only decisions that cannot coexist, need his authority or change his direction. Say why. Zero questions is normal.

Example: "This worker used its one allowed change. The next improves two cases; none got worse. □ Allow this change only □ Give three more like this □ Keep the old version." Explain unfamiliar terms first. No extra "configurable" tick on every question; no silent grants by recommendation.

## Q5. Order of change

1. **S** Brief and workflow: replace compulsory picks with the coexistence test. Prevent unnecessary forks.
2. **S** `spec/impl/std/limit/main.md` and `ways.md`: label current rules defaults; separate forecasts, unstoppable work and cap responses. Default measured admission, finish admitted work, judge next admission; declare overshoot. Don't claim unsupported choices.
3. **S** Duet `reports/2026-12-23/cost/`: drop the less/more split; retain six facts where applicable, add evidence, test and authority. Describe effects together.
4. **M** CSV `trial.py`, `table.py`: separate comparison and adoption; simulate trust. Label `trial.py:121` a start gate, not a hard total: parallel calls aren't booked until completion.
5. **M** `spec/agent/attention/standard.md`, `lib/agent/attention/`: plain descriptions, explain new concepts, short tickable consequences; record three estimates and answer method. Compare time without extra questions.
6. **L** `lib/base/aos_limit.py`, llm and attention managers: declared readers/tests and supported responses. Exercise sibling policies including stop, finish and pause where possible. Reject unsupported guarantees.
7. **L** Protect CSV grants and audit, extract proven call/check/decision parts into the starter set, then let the loose-text network assemble them. No universal winner.

Leave wire meanings, consent, ledger history, paths and unrelated kernel lifecycle alone. No mass conversion of constants.

Read-only; no tests. Duet, inheritance and inventory beyond source checks rely on the sheets.

**Needs him now: nothing.** A real trust grant later cannot come from a default; only he can give it.
