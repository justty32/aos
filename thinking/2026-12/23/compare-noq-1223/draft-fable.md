Fable's independent first draft for compare-noq-1223 stage 2: can aos compare without first making a number, and what do the interfaces lack; design only, nothing was run.

# draft-fable

**Short answer.** Yes, and aos mostly does already. Comparing never needed a number; **adding** does. The cost concepts keep these apart: `comparable`, `addable`, `scalar` ("never replaces `compare`"). Really missing: (1) the limit table never calls `compare` (pack §2); (2) a judged comparison (model, person) has no place: `.compare` is pure, and `winner` mixes the verdict with the act; (3) "known to pull apart" and "could not judge" get merged or dropped; (4) the call record has no key for a verdict.

Readings I dispute: §758 says if/else needs 「可以量化的東西」, but an `if` needs something *decidable* (one of a fixed set of words), not a quantity; §496 put true/false first, the number second (my reading, not his words). And the brief's "first, second, same, cannot tell" merges two answers (Q1).

## Q1 Kinds

| Kind | Members | In aos today |
|---|---|---|
| **Relation** between two things | same / not same; order; dominance; judged preference | `differs`, `shape.py`; `comparable`; declared `compare`; decider `winner` |
| **Test** of one thing against a statement | fits a spec; one of a set of words; under a cap | decl `fits`; label `enum`; limit `max` |

- Same / not same is an order that only says `equal` or `incomparable`; dominance is the order over several fields. The `.compare` wire carries all three.
- Judged preference has the same answer shape but **no laws** (no swap, no transitivity promised) and needs a *purpose* (better for whom). An order belongs to a type; a preference to a purpose and a judge.
- A test is a relation with one side fixed (a reading against `max`).
- The axis is **who answers**: rule, program, model, user. It sets cost and repeatability, not the shape.

`incomparable` is not "cannot tell". `incomparable`: both were looked at, neither is ahead (a finding). Cannot tell: the judge could not judge (today: exit 1 `missing`). The c1 decider skips nulls (`aos-c1-1223/deciders/shipped:70`); decl has no third answer.

## Q2 Smallest interface: three widenings

**W1. Rule comparisons: `.compare` as it is.** A type with `compare` and no `scalar` is enough (`eca.load`; the `stage` probe, pack §3). In `{"a":..,"b":..,"inputs":{}}`, out `{"order":"smaller"}`. "Bigger" is about the type's own axis; its readme says which end is good. "Better" does not fit this slot: callers would assume the laws.

**W2. Judged comparisons: one more question, `prefer`, in contract `trial-1`**, which already gives: any program, a model or person behind it, words sent with meanings, failure = `hold`.

```json
{"contract":"trial-1","question":"prefer","purpose":"which refactoring to keep",
 "answers":{"a":"take a","b":"take b","same":"either will do","cannot_tell":"not enough to choose"},
 "a":{"thing":"run-17#a1b2c3d4"},"b":{"thing":"run-18#e5f6a7b8"},"settings":{},"language":"zh"}
```
```json
{"answer":"a","why":"shorter to review; 0.12 usd more","by":"user","looked_at":["review_chars","usd"],"not_looked_at":["names"]}
```

**W3. The record.** The call row gets an extra key `verdict`: `{"question","purpose","answer","why"}` plus the reply's optional `looked_at`, `not_looked_at`. `by`, `input` (the two hashes) and `spent` are there already; extra keys are allowed (`aos-c1-1223/record-format.md`), so the format does not change.

| Point | Bin | Default, chooser, where seen, test |
|---|---|---|
| `answer` is an offered word; `a`, `b` are the request's keys; `why`. `.compare` stays pure | 1 | already the contract; a limit replays (`limit/main.md:65`) |
| `check-comparable` tries triples of its samples | 1 | the page promises transitivity; `cycle` passes today |
| The word set | 2 | the four above; the caller; request and row; test: offer only `a`, `b` to a judge that cannot tell: `hold`, never a guess |
| Swap check | 2 | on for a model, off for a rule and the user; `settings.swap`; the row; test: a fake judge always saying `a` ends as `cannot_tell` |
| After `cannot_tell` | 2 | Q4 |
| `max` as a cost-type value, judged by `compare`; `in` for words (Duet's shapes, pack §5) | 2 | `incomparable` counts as over; the table's owner; `limit ls`; test with `stage` |
| Declared order for an `enum` label; ranking many by judged pairs; a third answer for decl checks | 3 | a `.compare` program does the first today; pairs only; the report is the runner's own |
| For him | 4 | none: every point has a working default. The Chinese words on his tick page are a name he sees: the window asks |

**"How sure"** as a number would be invented; I leave it out. Replacing it: `cannot_tell` is legal; `looked_at` / `not_looked_at` say what the answer rests on; the swap check is the `comparable` law run live (ask again with a and b exchanged; disagreement = `cannot_tell`). Repeats are counts ("3 of 3"): measured, as in §722.

## Q3 Lost and gained

- **Lost:** sum, average, "how much better", a threshold on a merged score. **Kept:** caps and totals wherever the type is `addable`: a total needs `add`, not a number. (`eca.load` and `addable`: not verified.)
- **Cannot be limited:** a judged quality. What can: the *count of judgments* (`asks`, `model_calls`). His 「要說清楚你要限制啥」: the limit names events, not goodness.
- **Cycles, n squared:** declared, not prevented. Nothing is sorted by judged pairs; `prefer` gets two candidates, after the rules.
- **Disagreeing judges, drift, cost:** every row names `by` as `name@version`; verdicts are never merged, and reused only for the same version; the caller's chain says who is asked next (rule, model, user); a judged comparison is a call with `spent`, under the caps.
- **Quantify when** something is added or budgeted (tokens, usd, seconds) or counted over many runs (pass rate with its range).
- **False precision that harms:** a "clean score" merging lint findings with "is this file one job" (`interfaces.md`: only a reader); weights, an exchange rate nobody chose (§756); "confidence 0.8"; an urgency score.

## Q4 If/else

A condition may be `compare(a,b)`, `fits(x, spec)` or `prefer(a,b,purpose)`: each returns one of a named set of words, so it is a switch, not a two-way if.

- **Mechanical check** (interface 1): can the translator name the comparer, the two things, the purpose and the word tested? If not it refuses and names what is missing. A word without a branch takes the default below. Shape only; no model.
- **Repeatability:** a rule is rerun. A judged condition is replayed from the record: same question, purpose, two hashes and `by` give the stored `verdict` (as `cost/type/main.md:121` asks). Without its record such a text is not repeatable.
- **On `cannot_tell`** (bin 2): default `keep`: what is in force stays, nothing is spent or adopted (as `hold`, but recorded as an answer). Others: `up` (the next judge in the chain; the user last), `refuse`. Chooser: who writes the condition. Seen in the text and the row. Test: a comparer always saying `cannot_tell`, under each value.

## Q5 The user as comparer

- **Cheapest question:** an attention `decide` item (2 to 4 options and a `recommend` exist): A, B, either, cannot tell. It shows only what differs; `recommend` is the earlier judge's answer, so one tick does. Gap: answers are free text, unchecked against the keys (pack §4); for `prefer` a non-key answer is `hold`.
- **Kept:** the row `by: "user"` with `verdict`. **Reused** only exactly: same purpose, the same two hashes in either order; the new row says `reused: <id>`. Never infer A over C from A over B and B over C: no law was promised.
- **Stops applying** when either thing or the purpose changes (the hash), or he says `bad` (the keeper has it). No expiry by time: bin 3.
- **Trust:** a judge answering in his place spends trust (ruling 3). His ticks that agree with a recorded model verdict are shown beside `grant` ("agreed 7 of 8"); granting stays his.

## Q6 Three cases

**(a) Two refactorings.** Rule first: five readings become five words, unmerged: `{"review":"a","money":"b","time":"same","clean":"same","correct":"same"}`, so dominance says `incomparable`. Today c1 answers `ask`, the CSV decider `old` (facts/existing §3). Then Q2's `prefer` request with those words under `"known"`, to the user; reply as in Q2. Row (shortened): `{"id":"19","by":"user","input":["run-17#a1b2c3d4","run-18#e5f6a7b8"],"spent":{"seconds":40,"asks":1},"verdict":{"question":"prefer","answer":"a"}}`. "Clean" got no score.

**(b) Two descriptions of one tree.**
1. Same tree? Rule: build both, `shape.compare` (`aos-c2-1223/shape.py`). In `{"a":"t1.txt#11aa22bb","b":"t2.txt#33cc44dd","inputs":{}}`; out `{"order":"equal"}`, or `{"order":"incomparable","detail":["~ root/chores env: ['A'] -> ['A', 'B']"]}`, or exit 1 `missing` when a promised field was not read.
2. What differs: the `detail` lines. (Whether a `.compare` reply may carry `detail`: not verified.)
3. Better for a reader: asked only after `equal`. `prefer`, purpose "a new agent must find which proc owns the mail", a cheap model, swap on: `{"answer":"b","why":"groups procs under their parent; a lists them flat","by":"haiku@1","swap":"agreed"}`. tree-text's own design: not read.

**(c) Which question first.** A rule, not a judge. Attention's order is already word by word (`attention/standard.md:69-82`). In `{"a":{"level":"normal","noted":false,"chars":180},"b":{"level":"high","noted":true,"chars":90},"inputs":{}}`, out `{"order":"bigger"}`: a goes later, level decides before noted. Asking him which to see first costs more than showing both; a model per pair on every `next` is n squared. The list of keys is "Not settable yet": bin 3.

## Q7 Objection

**Strongest:** a consistent judge has a number inside (a complete, transitive preference is a utility function); an inconsistent one is noise.

Answer: where the judge is consistent the number exists, but nobody has to produce it, and it is ordinal: written down, it invites sums and thresholds that mean nothing. Where the order is partial (dominance) no single number exists without an invented exchange rate. The swap check exposes noise.

**What would change my mind**, from about 20 recorded pairs with his ticks: a fixed weighted sum of the readings predicts his ticks as well as asking does (the number is then honest: use it); a model judge flips under swap in more than about 1 pair in 5 (no model judges); most real pairs come out `incomparable` (dominance buys nothing).

**Smallest thing this week** (I ran nothing; its flags are not verified): `tree check` of `aos-c2-1223/back.py` reads a scratch tree back to text, builds it again and prints `same shape: N nodes; M gaps` or `not the same: ...`: a yes/no that tests interface 5's promise, no number.
