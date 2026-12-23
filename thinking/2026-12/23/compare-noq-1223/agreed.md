What fable, astra and argon agree on in compare-noq-1223: the proposed interface in its smallest form, three worked cases, and what the host settled; merged by the host, corrected after argon's review, not a ruling of his.

# Agreed

← [README](README.md)｜[forks](forks.md)｜[adoption](adoption.md)｜evidence: [probes](facts/probes.md)｜design only, samples invented

## The two answers (all three)

1. **Can it be done without quantifying? Yes.** Comparing needs a clear question and a known set of answers. Only totals need numbers.
2. **Can the interfaces support it? In part today.** Same or not, "fits a spec", and a type's own order: yes, now (probe 1). A comparison by judgement: one small addition. Limits: no, numbers only.

An `if` needs an answer from a known set of words, not a quantity: our reading of 758 and 496, not his words.

## Kinds

| Kind | Compares | Today |
|---|---|---|
| Same or not | two things | blueprint `differs`, `shape.py` |
| Order without distance, over one reading or several ("ahead somewhere, behind nowhere") | two things | cost `compare`; attention's order |
| Judged preference, for a stated purpose | two things | only the decider's `winner` |
| Fits a statement: a spec, a test, one of a set of words | one thing | decl, exams, guard words |

Who answers (rule, model, person) sets cost and repeatability, not the shape of the answer.

## The interface

**1. A type's own order: nothing new.** `.compare` stays pure and transitive: `smaller / equal / bigger / incomparable`, or `missing`. A type without `scalar` is complete. "Better" does not go here: more is good for passes, bad for money.

**2. A judged comparison: one more question, `prefer`, in the decider contract `trial-1`.**

```json
{"contract": "trial-1", "question": "prefer", "criterion": "which refactoring to keep", "priority": null,
 "a": {"tokens": 90000, "review_chars": 1800}, "b": {"tokens": 140000, "review_chars": 1100},
 "answers": {"first": "a is ahead", "second": "b is ahead", "same": "no difference that matters here",
  "incomparable": "each is ahead in some way and no given priority settles it; do not make one up",
  "cannot_tell": "something the criterion needs is missing"}, "settings": {}, "language": "en"}
```
```json
{"answer": "incomparable", "why": "a uses fewer tokens; b needs less reading"}
```

`a`, `b`: values or `name#hash`. An equality question offers `same`, `different`, `cannot_tell` and may add `"diff": [...]`. The other questions' keys (`readings`, `old`, ...) are absent. The judge answers; it never acts. A person is asked outside the decider's time limit: the question waits and the caller goes on when the tick comes.

**3. The record: one extra key on the `calls.jsonl` row,** `verdict`: `{"question", "criterion", "priority", "answer", "why"}`, plus `diff` if given; and, when used, `repeats` (`{"asked": 2, "agreed": 2, "swapped": true}`) and `reused` (an earlier row's id). Any of the five words is `outcome: done`; a broken judge is `failed`, no verdict, and the caller holds. The caller writes `by`, `at`, `input`, `spent`: a judge cannot vouch for itself.

**Fixed (bin 1):** the keys; an answer is an offered word; the meaning of the words. `incomparable` is a finding and needs a priority; `cannot_tell` needs evidence. A `null` that the criterion needs gives `cannot_tell`, never a silent skip.

**No confidence number.** Instead: the two honest words, counts of real repeats, a stated priority. Why: haiku never reversed when sides were swapped, yet on a mixed pair it chose by a priority it made up, 5 times of 6. With the fifth word, "do not make one up" and a stated priority it answered by the rule 18 of 18. One easy invented pair, one model: a hint, not proof.

## Open, with defaults (bin 2)

| Point | Default | Chooser | Seen in | Test |
|---|---|---|---|---|
| Judge | a rule; no paid call | caller, `--judge` | row `by` | swap rule for model |
| Ask again, sides swapped | on for a model; disagreement = `cannot_tell` | caller, `settings.swap` | `repeats` | a judge that always says `first` |
| Rule found `incomparable`, no priority, model picks a side | recorded as `incomparable` | caller, by giving a priority | row | the same fake judge |
| `if` with no branch for `incomparable` / for `cannot_tell` (two settings) | neither branch runs; what is in force stays; said openly | author of the text: `ask`, `else` | row | feed it each word |
| Tick page | A, B, either, cannot tell; no recommendation | asker; else the tick is marked `steered` | row | both modes |
| Reuse of his answer, "cannot tell" too | same job, things, criterion, priority; turned round if shown reversed | user, `--reuse` | `reused` | swap sides: not asked; change a byte: asked |
| `incomparable` under a limit | that call is refused (exit 5) | table's owner | `limit ls` | a mixed vector |

**Known hole:** on prose no rule runs first, so nothing catches a made-up priority there except his ticks.

## Limits

Two widenings of the table's format: `in` for a word reading (`review` in `approved`), and `max` holding a cost-type value, judged by its `compare`. A reading that cannot be had stays what it is today: a broken table, exit 1. The shipped table asks no model: a judgement is made earlier, has its own row, and enters as a word; a kernel's blocking hook stays free to do otherwise. Can be limited: totals of what adds up, states, the **number of judgements**. Cannot: a total of "goodness". (His 「可以限制，但要說清楚你要限制啥」.)

## Lost and gained

- **Lost:** sums, budgets, averages, "how much better". **Gained:** no invented exchange rate; a trade-off shows as one.
- **Circles** (A over B over C over A): never sort by judged pairs; compare each challenger with the one in use (n-1 calls, not n(n-1)/2) and claim no overall winner.
- **Drift, disagreement:** the judge is named with its version; verdicts are not merged.
- **Still quantify** what is added or capped, and what is tried many times (passes, with the range). **A number harms** when it merges unlike things or dresses up an opinion: "cleanliness 7.4".

## Three cases

**(a) Two refactorings, five readings.** Rule: fewer tokens a, review b, clean mixed, time and correctness equal, money `null` and not asked for: `incomparable`. A stated priority settles it (`["review_chars"]` gives `second`), or he ticks. Today the two shipped deciders act differently on these facts, `ask` and `old` (probe 2).

**(b) Two descriptions of one tree.** First each against one frozen listing of the tree; two texts agreeing proves nothing about the tree: `{"answer": "different", "why": "one target differs", "diff": ["~ team/bob target: /check -> /build"]}`. Something not read: `cannot_tell`. Both `same`: then `prefer`, "a new agent finds which proc handles the mail": `{"answer": "second", "why": "full path on the line"}`. Two versions of a tree: the first question alone.

**(c) Which question he sees first.** A rule, no judge: `high` before `normal`: `{"answer": "second", "why": "level decides first"}`. Attention does this today. Asking him which to see first costs more than showing both.

## Settled by the host

`prefer`, not `pair` (two of three). `incomparable`, not `apart`: aos has the word. No separate contract: old deciders fail safe on it (probe 2). No `by` in limits yet (two of three).

## Strongest objection (all three)

**A word can hide a policy as well as a score can.** Screen: 20 real pairs with his unsteered ticks. With no priority given, the model may not choose a side of a mixed pair, not once. Where criterion and priority are given, below 18 of 20 the model judge is dropped; if a plain rule reaches 18, judging is dropped. Bars are defaults; 18 of 20 is still 70-97%.

## If built

Runs today: `tree check` in `aos-c2-1223`. **1 (S)** `prefer` in a trial script: rule judge, tick prompt, rows. **2 (M)** a model judge, the 20 pairs. **3 (M)** `in` and typed `max` in a trial limit table. **Not yet:** sorting by judged pairs, voting, learning from ticks, a declared order for word fields, a circle check.
