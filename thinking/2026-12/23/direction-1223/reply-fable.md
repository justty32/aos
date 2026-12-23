Fable's stage-3 reply on direction-1223: answers to astra's and argon's drafts, final positions A-K, and the questions left for him.

# reply-fable

← [README](README.md)｜[draft-fable](draft-fable.md)

Paths are under `proto9/` unless they start with `thinking/`. Files read only; nothing run.

## Facts none of the three drafts had

1. "Block on measured numbers, estimates only recorded" and "each cost its own unit, no single score" are his own 12-16 ruling (`thinking/2026-12/17/user-attention-1217/02-資源與讀數.md:30`), not only a spec sentence.
2. Look-before already exists: `U attention check` judges like the real call and does nothing (`spec/agent/attention/main.md:43`); `limit check` is asked of managers (`spec/impl/std/limit/ways.md:66`). The llm kernel has only `limit ls` and `set` (`spec/llm/kernel/impl/main.md:43-47`).
3. The llm kernel spec already refuses with 5 once a caller's `out` is over `max` (`"who":"each"`); overshoot is at most the calls in flight (`impl/main.md:59,67,71`).
4. The one-shot ask gives the llm no caller name (`lib/agent/agentround.py:148`): its ledger lines say `-`. My draft's Q3 could not have filled its cost columns.
5. Attention ships `asks`, `waiting`, `do`, `high`, `chars_used` rows, all `warn` (`lib/agent/attention/limits.json`).

## To astra

- A running agent for the trial, not the one-shot: **changed my mind** (fact 4).
- "No hard token ceiling": half right. Used readings block only once over, but fact 3 bounds the overshoot; for one agent that is one reply.
- "Add a separate admission decision": agree; fact 2 gives its shape, a `check` call on the manager.
- "Reserve shared allowance atomically before siblings start": agree. That is a held reading, which may `wait` or `refuse` (`limit/main.md:66-67`); my "kernel grants a budget" lacked it.
- Hidden expected rows, one unseen CSV, "keep the original if nothing improves", counting refusal, timeout, wrong and unjudged apart: agree.
- Inline CSV: disagree. 773 says a CSV file, and your own step 1 (a tool) has nothing to work on without files.
- One case, three runs: disagree. 3 of 3 shows only "above about 37%".
- Q5-3 (a) weighted score is already ruled out (fact 1); your (b) is his own order in 773 (success until "enough", then the rest). Not a question.
- Q5-4: `asks` and `waiting` exist (fact 5), and that 12-17 table puts `answer_sec` under free time. Your overnight point **changes my draft**: seconds waited is time, not attention.
- Hooks are not breakpoints: mostly agree. A blocking hook can hold and then pass, which is a pause, but only up to its timeout, and a timeout counts as a block (`spec/proc/hook/main.md:80`).
- "Reading back won't recover why a branch exists": agree; each change keeps the measurement that caused it.
- Q5-1 and Q5-5: agree; my draft missed both. They go to him.

## To argon

- "q776 both" misreads him. "都有，都要" answers Duet's question, language or system (`thinking/quotes/aos-原話/第774段起.md:7`). Between builder and template 776 says "或者說": open, as astra says.
- "Hooks fail open (hook.md:79)": only a hook that cannot be called passes; a crash or timeout blocks (`spec/proc/hook/main.md:80`).
- Cap by `before_llm` in week one: disagree. Fact 3 is a cap enforced by the manager, no hook, and a broken table lets nothing through.
- "checks cost.json": none exists (pack b), so the slice would check a file it wrote itself. Leave it out of week one.
- "v2: ~100% pass, ~0 tokens, readable" is a forecast written as a result; which change comes next is his to pick (astra).
- `function.md:15` is no misfit: a bare type name means something only through a map the caller supplies. Nor `aos_caller.py:26`: joined stderr is a default argument.
- Q5-2 (c) wrapper and hooks: disagree even as a stopgap; it misses children, as you say. (a) alone cannot enforce: names are self-reported (`ways.md:74`, `impl/main.md:101`).
- Q5-4 "hard kill": not what happens. A blocked model call stops the round and the agent goes idle, resumable (`spec/agent/hook.md:75`). A manager may not pause on a used reading (`limit/main.md:67`).
- Breakeven rule: agree as a number shown; future runs are unknown, so not a gate.
- Slice first, 10 cases: agree, over my 3 cases.
- Q5-5: 385 puts gdb last and 778 says do both; no question. Q5-6: only the "two final things" changes what gets built.

## Positions

A. Admission, not forecast. The caller states a budget; the manager judges it as a held reading against measured remainders (`check`, then the real call) and refuses with 5. Unknown cost: run only under a budget; the kit carries a default one. Forecasts warn. Where no manager can enforce, say so and report the overshoot.
B. A fresh named agent per run under a scratch kernel (`kernel exec`, `agent tokens -j`); cap by the scratch llm kernel's `limits.json`; files, a scratch copy per run; astra's task (totals by customer; quoted comma, duplicate, refund); 8 to 10 cases x 3 runs plus 2 unseen; cheapest model; counts with ranges.
C. Two jobs. Measuring: a call id passed down and written in the ledger. Enforcing: the tree's own manager (724, `ways.md:74`), only for trees that need it. Week one has it free: the scratch tree owns its llm kernel.
D. A proc under the caller's kernel. `S agent ask` stays as it is; the library call is a new thing.
E. Trial slice, then the starter set extracted from what the slice needed, then the loose-text network (777 gives that order). The two final things: starter set and network.
F. Hard stop at the manager, always. The agent stays idle, outcome "capped" with what it touched; the caller grants more and retries, or ends it. A wrap-up warning at a lower mark comes later.
G. The claim stays (takes, returns, touches), with the budget ceiling and the standard. Text is the truth; live growth is read back, with its reason, before it counts. Nobody edits the standard or the unseen cases while optimising.
H. A checker program first; an agent judge sampled against him later (12-22 ruling 3). Both versions on the same cases; "better" only when the range of the difference excludes zero. Order as 773; no single score.
I. `asks` charged to the call that caused them, then `waiting`.
J. Panel first: `aos-top` refreshed, with remaining budget and per-tree sums. Debugger once the call record exists: stop before a call is dispatched, show arguments, budget, children; step one call. Stepping inside an agent and replay come later.
K. Same pool, own label, own cap, own line in the table.

## Only he can rule

1. **May a forecast refuse a call?** 771 can be read so; his 12-16 ruling says estimates are only recorded. (a) No: budgets refuse, forecasts warn. (b) Yes, once values have ranges (S5-S7). (c) Each manager chooses. Recommend (a).
2. **What is the caller promised when a node grows?** (a) Same input and output. (b) Also the same touches and ceilings. (c) Whatever he approves each time. Recommend (b); anything more is a new revision.
3. **Who adopts a grown change?** 774 lets the agent add its own tools. (a) The agent proposes, he adopts. (b) Adopted without him when the checker passes on unseen cases and the promise of 2 holds. (c) The optimiser may change the checks too. Recommend (a) for the first weeks, then (b); never (c).
4. **The "two final things" (778).** (a) Starter set and loose-text network; the "builder" of 776 is that network. (b) The builder is a third thing that makes whole kits, later. (c) Something else. Recommend (a).
