Four throwaway probes run by the host on 12-23 for compare-noq-1223: number-free cost types, today's deciders on mixed readings, and a cheap model as a judge of pairs, before and after a fifth word.

# Probes

← [pack](../pack.md)｜code and raw output in `~/aos/scratch/compare-noq-1223/probe/` (not kept in git); nothing here is an aos program

## 1. Types with no number

`stage` (draft < reviewed < adopted) and `cycle` (rock, scissors, paper), each one word field and a `.compare` program. Both pass `check-type` and `check-comparable`; both fail `check-scalar` ("no rule or program"). So an order without a number is legal today; a cycle is not caught.

Read in code: a `.compare` reply may hold the key `order` and nothing else (`lib/base/aos_stat.py:267`, `has_keys` in `aos_stat_type.py:52`): no `detail`, no `why`.

## 2. Today's deciders

Two candidates, 5 of 5 passes each, invented readings: A 90,000 tokens, largest file 52%, 3 couplings, 1,800 characters to review; B 140,000, 61%, 1, 1,100. Question `winner`, B against A in use:

| Decider | Answer | Reason |
|---|---|---|
| `aos-c1-1223/deciders/shipped` | `ask` | better on page size, coupling_edges but worse on tokens, largest_file_pct |
| `csv-decider-1223/deciders/shipped` | `old` | same passes, tokens 90000 -> 140000 is not 10% less |

Same facts, no score, two different acts. Given a question they do not know (`prefer`), both fall into their `winner` branch and answer a word that was not offered (`wait`, `refuse`, `pass`); by the contract that is a failure, so the caller holds. Nothing slips through.

## 3. A model as judge

haiku, one plain call per comparison, no tools; words `first`, `second`, `same`, `cannot_tell`; five invented pairs, each asked 3 times in both orders: 30 calls, 84 s in all (2.8 s each), 0.005 USD in all. Counted by thing, not by position:

| Pair | A first | B first |
|---|---|---|
| a clear description against an empty one | A A A | A A A |
| nested list against full paths, same facts | B B B | B B same |
| two identical texts | same ×3 | same ×3 |
| the two candidates of probe 2 | B B cannot_tell | B B B |
| "pick a name" against "a release is stopped" | B B B | B B B |

- It never named the other thing when the sides were swapped. Two answers of 30 left the majority, both to `same` or `cannot_tell`.
- **On the mixed pair the rule says "pulls apart" and the judge picks B, 5 of 6.** Its reason: fewer couplings and less to review "matter more"; spent tokens "are sunk costs". Nobody gave it that priority: it made one up. A word can hide a policy as well as a score can.
- The one `cannot_tell` there gave a false reason (it said A has "less to review"; A has more). `why` is not evidence.
- Small, easy, invented, one model: it says a cheap judge can be steady on easy pairs, not that it is right. Steady is not the same as right.

## 4. The mixed pair again, with a fifth word and a stated priority (run after stage 3)

Same model, same two candidates, both orders, 3 times each. The words now include `incomparable` ("each is ahead in some way and no priority was given that settles it; do not make one up"), and the request says what the priority is.

| Priority in the request | Answers, by thing |
|---|---|
| none given | `incomparable` 6 of 6 |
| least to review first | B 6 of 6 |
| fewest tokens first | A 6 of 6 |

Every answer is the one the stated rule gives. The word, the line "do not make one up" and the priority were added together, so this does not say which of them did it. One easy pair, one model.
