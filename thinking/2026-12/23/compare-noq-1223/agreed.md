What fable, astra and argon agree on after stages 2 and 3 of compare-noq-1223: the proposed interface in its smallest form, three worked cases, and what the host settled; merged by the host, not a ruling of his.

# Agreed

← [README](README.md)｜[forks](forks.md)｜sources: draft-*.md, reply-*.md｜evidence: [probes](facts/probes.md)

Design only; samples are invented unless a probe is named.

## The two answers (all three)

1. **Can it be done without quantifying? Yes, and aos does it already.** Comparing needs an order; only adding needs numbers.
2. **Can the interfaces support it? Half do today.** A type's own order: yes, now (probe 1). A judged comparison: only by a small addition. Limits: no, they take numbers only.

An `if` needs an answer from a known set of words, not a quantity. That is our reading of 758 and 496, not his words.

## Kinds

| Kind | Two things or one | Today |
|---|---|---|
| Same or not | two | blueprint `differs`, `shape.py` |
| Order, no distance; also over several readings at once ("ahead somewhere, behind nowhere") | two | cost `compare`; attention's order |
| Judged preference, for a stated purpose | two | only the decider's `winner` |
| Fits a statement: a spec, a test, one of a set of words | one | decl, exams, guard words |

Who answers (rule, model, person) is a separate matter. It sets cost and repeatability, not the shape of the answer.

## The interface

**1. A type's own order: nothing new.** `.compare` stays as it is: pure, transitive, `smaller / equal / bigger / incomparable`; `missing` = could not. A type without `scalar` is complete. "Better" does not go here: more is good for passes, bad for money.

**2. A judged comparison: one more question, `prefer`, in the decider contract `trial-1`.**

```json
{"contract": "trial-1", "question": "prefer",
 "criterion": "which refactoring to keep", "priority": null,
 "a": {"tokens": 90000, "review_chars": 1800}, "b": {"tokens": 140000, "review_chars": 1100},
 "answers": {"first": "a is ahead", "second": "b is ahead", "same": "no difference that matters here",
             "incomparable": "each is ahead in some way, no priority settles it", "cannot_tell": "something needed is missing"},
 "settings": {}, "language": "en"}
```
```json
{"answer": "incomparable", "why": "a uses fewer tokens; b needs less reading"}
```

`a` and `b` are values or `name#hash`. An equality question offers `same`, `different`, `cannot_tell`; its reply may add `"diff": [...]`. The judge answers; it never acts.

**3. The record: one extra key, `verdict`, on the `calls.jsonl` row:** `{"question", "criterion", "priority", "answer", "why"}`; when used, `repeats` (`{"asked": 2, "agreed": 2}`) and `reused` (an earlier row's id). The caller writes `by`, `at`, `input`, `spent`, as today: a judge cannot vouch for itself.

**Fixed (bin 1):** the keys; an answer is an offered word; the meanings of the five words; a broken judge is `hold`, never an answer; `incomparable` (a finding: needs a priority) and `cannot_tell` (needs evidence) stay apart.

**No confidence number.** Instead: the two honest words, counts of real repeats, and a stated priority. Why: haiku was steady when sides were swapped, yet picked a side on a mixed pair 5 times of 6 by a priority it made up. With `incomparable` offered and the priority stated it was right 18 of 18 (probes 3, 4).

## Open, with defaults (bin 2)

| Point | Default | Chooser | Seen in | Test |
|---|---|---|---|---|
| Judge | a rule; no paid call | caller | row `by` | swap rule for model |
| Ask again with sides swapped | on for a model; disagreement = `cannot_tell` | caller, `settings.swap` | `repeats` | a judge that always says `first` |
| A model picks a side where the rule found `incomparable` and `priority` is null | recorded as `incomparable` | caller, by giving a priority | row | probe 4 |
| `if` without a branch for the two honest words | neither branch runs; what is in force stays; said openly | author of the text: `ask`, `else` | row | feed it `cannot_tell` |
| Tick page | A, B, either, cannot tell; no recommendation shown | asker; a tick after a shown recommendation is marked `steered` | row | both modes |
| Reuse of his answer | same job, same things, criterion and priority; sides turned back if shown reversed | user | `reused` | change one byte: asked again |
| `incomparable` or missing under a limit | refuse | table's owner | `limit ls` | a mixed vector |

## Limits

Two widenings: `in` for a word reading (`review` in `approved`), and `max` holding a cost-type value, judged by that type's `compare`. What can be limited: totals of anything addable, states, and the **number of judgements** (`asks`, `model_calls`). What cannot: a total of "goodness". No model inside a limit rule: a judgement is made earlier, has its own row, and enters as a word. This follows his 「可以限制，但要說清楚你要限制啥」.

## Lost and gained

- **Lost:** sums, budgets, averages, "how much better".
- **Gained:** no invented exchange rate; a trade-off shows as one.
- **Circles** (A over B over C over A): never sort by judged pairs; compare each challenger with the one in use; claim no overall winner. `check-comparable` does not catch circles today.
- **Drift, disagreement:** the judge is named with its version; verdicts are never merged.
- **Many pairs:** n(n-1)/2 calls for all; challenger against the one in use is n-1.
- **Still quantify** what is added or capped (money, tokens, seconds) and what is tried many times (passes, with the range).
- **A number harms** when it merges unlike things or dresses up an opinion: "cleanliness 7.4", "confidence 0.83".

## Three cases

**(a) Two refactorings, five readings.** Rule first: tokens a, clean mixed, review b, the rest equal: `incomparable`. Then a stated priority decides (`"priority": ["review_chars", "coupling_edges"]` gives `second`), or he ticks. Today the two shipped deciders do two different things with these facts, `ask` and `old`, and neither records that they pulled apart as a finding others can use (probe 2).

**(b) Two descriptions of one tree.** Three questions. *Each against the same frozen listing of the tree* (two texts agreeing with each other proves nothing about the tree): `{"answer": "different", "diff": ["~ team/bob target: /check -> /build"]}`. Something not read: `cannot_tell`. Only when both are `same`: `prefer`, criterion "a new agent finds which proc handles the mail": `second`, "full path on the line". Two versions of a process: the first question alone.

**(c) Which question he sees first.** A rule, no judge: `level: high` goes before `normal`, whatever else: `second`. That is attention's order today, already words more than numbers. Asking him which to see first costs more than showing both; a model per pair on each `next` is out.

## Where they differed, and what the host took

| Point | Positions | Taken |
|---|---|---|
| Name of the question | `pair` (fable), `prefer` (astra, argon) | `prefer` |
| Own contract | astra first `pair-1`; moved after probe 2: old deciders fail safe | in `trial-1` |
| Name of the fifth word | `apart`, `pulls_apart`, `incomparable` (astra) | `incomparable`: aos has the word |
| Judge reports `used_priority`, `looked_at` | argon yes; fable, astra no | no: `priority` in the request instead |
| A new optional `by` in limits | argon yes; fable, astra not yet | not yet |

## Strongest objection (all three)

**A word can hide a policy as well as a score can.** Test: 20 real pairs with his unsteered ticks. Default bars, changeable: drop the model judge if it agrees on fewer than 18 or invents a priority (fable would allow 16); drop judging there altogether if a plain rule agrees on 18.

## If built

1. **S:** `prefer` in a trial script, a rule judge and a tick judge, rows with `verdict`.
2. **M:** a model judge, swapped sides; the 20 pairs.
3. **M:** `in` and typed `max` in a trial limit table.

**Not yet:** sorting by judged pairs, voting, learning rules from ticks, `by` in limits, a declared order for word fields, a circle check (before any new order is used to block), a third answer for decl.
