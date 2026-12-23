This is astra's cross-reading of fable and argon and final position on comparing without first making a number.

# reply-astra

## To fable

- **Kinds:** Agree on the distinction between a finding and an act. Changed my mind about the fifth word: the two deciders see the same trade-off and take different acts (`facts/probes.md:22`). Retaining that finding lets another policy use it without another comparison.
- **Wire:** Changed my mind from a separate `pair-1`. The host's unknown-question probe shows that extending `trial-1` fails safely with both shipped deciders. Prefer `prefer` to `compare`: it doesn't suggest the laws of `.compare`. But don't define its words as acts like "take a".
- **Details:** Your proposed `detail` on `.compare` breaks the reader (`proto9/lib/base/aos_stat.py:267`, `aos_stat_type.py:52`). Keep the diff as evidence outside the order reply. An equality-only order can encode unequal as incomparable; a direct equality test needn't introduce an order at all.
- **Reliability:** Agree on swap as a test, not a law of preference. Disagree that listing fields looked at suffices. The judge saw the right fields and invented their priority (`facts/probes.md:37`). We need the caller's rule for resolving conflicts, including "none".
- **Tick:** Disagree with recommending the earlier answer by default. A steered tick can resolve today's choice but cannot independently test the recommendation. Both modes fit one interface; see G.
- **Objection:** A consistent ranking over a finite set admits ordinal numbers; that doesn't establish meaningful distances. Even frequent incomparable results can be useful evidence that an adoption rule has no authority to settle the trade-offs.

## To argon

- **Families:** Agree, especially keeping magnitude separate from better. But lack of a scalar doesn't lose all budgets. A type can sum fields and compare the resulting vector directly (`proto9/spec/cost/concept/addable/readme.md:7`, `:21`). What disappears is a single exchange rate between unlike fields.
- **Wire:** Agree on extending `trial-1`, disagree on a list and a judge-supplied account. A pair has two named positions; no tournament contract yet. A timed-out judge cannot report its own cost. The caller already has a record for precisely that case (`aos-c1-1223/record-format.md:40`).
- **Evidence:** Keep your trial counts, derived from actual rows. "Deterministic" isn't evidence of correctness, nor does a user tick prove the facts. An empirical trial also needs the answer on each side after undoing the swap.
- **Dominance:** Your refactoring example needs `incomparable` if USD is outside the criterion; `cannot_tell` if USD is required and missing. Don't skip nulls silently. Don't ask a judge to rediscover mechanical dominance.
- **Cycles:** Agree not to sort. A champion tournament can pick different winners in different input orders without ever observing a cycle. Compare each challenger to the same incumbent; don't claim a global winner.
- **Limits and queue:** Reject a paid `by` inside a limit. A check could consume the resource it is checking and change on replay. A model picking the shorter question isn't a drop-in implementation of today's standard (`proto9/spec/agent/attention/standard.md:71`, `:82`); it changes the promise.
- **Reuse:** Agree on exact content and criterion, not a second preferences log. User review and trust to adopt remain separate. No evidence yet for a TTL or a learned judge.

## Positions

**A. Wire.** Add `prefer` to `trial-1`; `a,b` are evidence, not names of acts. Caller writes `by`, `at`, `spent`. Example with an explicit conflict rule:

```json
{"contract":"trial-1","question":"prefer","criterion":"Lower tokens and review chars; no priority","a":{"tokens":90000,"chars":1800},"b":{"tokens":140000,"chars":1100},"answers":{"first":"a ahead","second":"b ahead","same":"equal","incomparable":"pulls apart","cannot_tell":"insufficient evidence"},"settings":{},"language":"en"}
{"answer":"incomparable","why":"a uses fewer tokens; b needs less reading"}
```

**B. Words.** Five: `first` = a ahead; `second` = b ahead; `same` = equivalent under the criterion; `incomparable` = known conflict with no declared resolution; `cannot_tell` = insufficient basis to judge.  
Lower preferred: `smaller/equal/bigger/incomparable/missing` map respectively to `first/same/second/incomparable/cannot_tell`; reverse first and second for higher preferred. Broken execution has no answer.

**C. Evidence.** Frozen request names required fields, directions and permitted priorities; `why` names the decisive evidence and any priority used. Reject an unsupported priority, even on agreement.  
Caller records evidence references and shows actual repeat counts by answer. Model swap defaults on; caller changes `settings.swap`; test an always-first judge with swap on and off. Disagreement gives `cannot_tell`.

**D. Record.** One extra top-level key `verdict:{question,criterion,answer,why,evidence}`; optional `reused` inside it names the original row. `evidence` references the frozen inputs and any child trials. Failures use ordinary outcome and no verdict.  
No second authoritative log. Keep existing `decisions.jsonl` for its readers; generate that view from rows for new work.

**E. Limits.** Add `in` for words and typed `max` using the type's pure `.compare`; no general `by` yet. Missing or incomparable means the bound isn't established: refuse by default, distinguish causes. Table owner can select warning for advisory limits; show it in `limit ls` and replay a mixed vector. No paid judge.

**F. If/else.** An unhandled uncertain or incomparable result visibly holds the proposed change: stop that path, keep the incumbent, neither ask nor spend. Author can write an explicit branch; inject both words and inspect the branch record. A failed call is not a branch answer.

**G. Tick.** A / B / either / cannot tell. Show a known trade-off as evidence, not a fifth user option. Default blind, no recommendation; use a plain prompt because current `decide` requires one (`facts/existing.md:43`). Caller can request assisted mode; test both displays and exclude assisted ticks from judge evaluation.  
Reuse only the same user, evidence, criterion, option meanings and presentation mode; reverse positions correctly. Change, revocation or `bad` ends reuse. Never reuse as permission to adopt.

**H. First builds, proposed.** S: `pair replay A B` prints field comparisons, gaps and verdict. M: `pair judge A B --judge user` or `--judge haiku` records calls and swap results. M: `limit-test TABLE CASES` replays typed bounds offline.  
Neither enum declaration nor transitivity checking in step one. Add a sampled triple check separately before relying on new orders for enforcement. No learner, ranking service or live limit edits yet.

**I. This week, existing.** From `thinking/2026-12/23/aos-c2-1223`, with a scratch tree already built: `./tree check --as blueprint`  
He sees `same shape: N nodes; M gaps` or concrete differences. It rebuilds what the reader recovered and tests the actual reverse promise, not prose similarity (`back.py:97`). I didn't run it.

**J. Objection.** A cheap judge can consistently substitute its own policy for his while apparently saving attention.  
On 20 recorded real pairs with blind ticks, require no invented priority, agreement on at least 18, and fewer escalations than the fixed rule without more wrong choices; otherwise keep the rule and ask on conflicts.

**K. Bin 4.** None. A decision to spend on a live trial is a go-ahead, not a missing design choice.
