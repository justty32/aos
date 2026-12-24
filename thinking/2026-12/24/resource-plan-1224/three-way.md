Three-way reading of resource-plan-1224: where fable, astra and argon agree and differ on cost, resources and effects in aos, the final conclusion, and the decisions for the user.

# resource-plan-1224: three-way reading (fable, astra, argon)

**Process.** Fable (four drafts: model, golang, mechanism, wide), astra (a GPT-family model), argon (a Google model). The outside parties
answered one text without seeing any draft (62 s, 67 s), then answered the others' conclusions point by point (22 s, 36 s); a fable reader did
the same with both outside drafts. All answered. Limits: the outside parties saw fable's merged conclusions, not its drafts; both took part in
the 12-22 study of the same subject, and argon's draft reuses its words, so they are not fresh voices here; fable replied before seeing their
round 2. Every number is an estimate.

## 1. What all three agree on

- Keep the columns apart: the user's attention, agent work, money or quota, time. No single score; convert only at rates the user wrote.
- Three kinds of thing: what is spent, windows that refill or expire (weekly quota, his energy today), and what the work leaves behind.
- Understanding, cleanliness, coupling, habit fit and security are properties of the result. Look at them with checks, diffs, or "which of
  these two"; do not add them up.
- His attention is a fence: fit inside it first. But the least attention is not the goal, or he ends up not understanding his own system.
- Choose by limits first, then "better on every column", then one tick-box question. This is comparing without quantifying.
- A refused call is an ordinary answer with a reason, what is left and when it refills. The agent copes (smaller, cheaper, partial work)
  and does not wake the user for it.
- Goal card: one target, a few limits, what to do at a limit.
- For the Go program: he decides on a picture before there is code.

## 2. Real disagreements

**A. Reserve before a call is sent?**
- Astra: yes. Ten parallel agents can each see "enough left" and overshoot together.
- Argon: no; the size of an answer or of a review is not known beforehand. Fable: only check that the quote fits, hold nothing.
- Favoured: astra on the fact; a check without holding does not stop the parallel case, and nobody answered that. Argon's point is about how
  much to hold; for model calls a limit on output length gives a ceiling. Needed once a cap really blocks, not for a statement that only shows.

**B. May a call already sent be stopped?**
- Fable's drafts: never; the work is paid for and would be lost.
- Argon: then a runaway call cannot be stopped.
- Favoured: open. "Never as the automatic effect of a cap, always possible by hand" would satisfy both, but nobody proposed it in the rounds.

**C. Block only API dollars?**
- Fable: yes at first, show the rest.
- Argon: that misses an exhausted quota and calls without a price.
- Favoured: fable for the first step, if calls without a price are shown loudly and never counted as zero.

**D. How do we know he understands the code?**
- Fable: review by picture, note and a five-question quiz. Argon agrees, but wants real diffs for network, disk and secrets.
- Astra: a quiz tests recognition; let him make one small Go change unaided.
- Favoured: astra's is the more direct test and the dearer one; no data. Fable now calls its quiz an experiment.

**E. One common reading format for everything?**
- Argon: yes; separate books only cause border fights.
- Astra: not without saying where a value comes from (estimate, reservation, measurement, judgment). Fable: not yet, raw ledger lines do.
- Favoured: waiting; astra's "where from" mark is useful in any format.

## 3. What the outside parties saw that the fable drafts missed

- Astra: parallel agents overshoot a cap together (A).
- Astra: a paid request whose connection breaks has an **unknown** outcome, not a refusal. A blind retry can pay and act twice.
- Astra: a goal needs a least acceptable result, or doing nothing is the cheapest plan. Saving must never quietly weaken security or correctness.
- Astra: a leaked secret cannot be repaid in the user's minutes; "every debt is paid in his minutes" is not true of everything.
- Argon: tell "a real trade-off" from "cannot tell, data missing"; the first is his to decide, the second is not.
- Argon: a refusal should say whether the call was sent (is a retry safe?). Asking him to approve refusals saves cents and burns minutes.

## 4. The fable party's final conclusion

1. Two books: what was spent (four columns, raw units, never merged) and what the result is like (dated readings, "cannot tell" allowed).
2. His attention is a cap that is fitted first and never priced; the default goal is a result he can maintain.
3. Choose by caps, then dominance, then one tick-box question; rates exist only as rows he wrote.
4. A cap hit is an ordinary structured refusal; the agent degrades or hands in partial work.
5. Order: a read-only statement over the existing ledgers; one blocking daily cap on API dollars; then three readings that cost nothing
   extra (lines he has not read, share of AI lines he rewrote within 7 days, packages touched per change). The goal card waits.

## 5. Decisions for the user

1. What is built first?
   - [ ] A one-screen statement that only shows (recommended)
   - [ ] The statement and a daily cap on API dollars together
   - [ ] The goal card
   - [ ] Nothing until you have looked at the existing limits
2. What may really block?
   - [ ] Only API dollars per day (recommended)
   - [ ] Dollars and the weekly quota
   - [ ] Nothing, only warn
3. When your attention for today is used up, agents
   - [ ] go on with what can be undone, and queue the questions (recommended)
   - [ ] guess everything and mark the guesses
   - [ ] stop
4. The usual way for a new Go project
   - [ ] You tick decisions on a picture, the AI builds alone, you review picture and note (recommended)
   - [ ] You design, the AI types
   - [ ] Short rounds in turn
   - [ ] The AI does everything, you look at the end
5. How do we check that you still know the code?
   - [ ] Five short questions after a review, tried on three tasks
   - [ ] You make one small change yourself now and then
   - [ ] Only count what you did not read or rewrote; no test
