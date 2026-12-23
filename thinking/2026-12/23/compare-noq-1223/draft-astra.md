This draft proposes comparing by asking a named question about two things, without first giving either a score.

# draft-astra

## Q1. What is already there?

Yes. The missing interface is chiefly for **a judgement that belongs to a particular question, not to the type of either thing**.

Paths below: P = `proto9/`, T = `thinking/2026-12/23/`, facts = T `compare-noq-1223/facts/`.

| Kind | Example | What follows |
|---|---|---|
| Equality | Blueprint compares file bytes; T `aos-c2-1223/shape.py` compares node paths and five fields | Same under a named view, not necessarily identical objects |
| Order | Attention puts high before normal; a proposed stage type puts draft before reviewed | Direction, no distance |
| Dominance | Token input lower but output higher | Partial order; neither dominates |
| Preference | A reader prefers one explanation of a tree | One pair, one purpose, one reader; no order law implied |
| Membership | A decider answer is among the offered words | One value against a set |
| Satisfaction | Required decl checks pass; a refactoring passes its exam | One object against a statement |

Dominance is an order. Membership is a special condition. Equality can be tested as a condition with the other operand fixed. Fits is **not** equality: many different programs fit one spec. Returning a word does not make the act of picking it a membership test.

The window's reading overstates the problem. His §755 distinguished compare from scalar; §496 considered fits first (`facts/his-words.md`). Even entirely word-valued order works by program according to the host's probe. The real gaps are judged pairs, their evidence, and consumers which insist on numbers, notably limits (`facts/existing.md`, `facts/cost-limit.md`).

## Q2. Smallest interface

**Bin 1:** keep two existing promises distinct.

1. For a stable order on one cost type, use `comparable` without `scalar`. Discover it by the concept check, not a new descriptor flag. For a proposed `work.stage/v1` with a pure `.compare`:

```json
{"a":{"format":"work.stage/v1","value":{"stage":"draft"}},"b":{"format":"work.stage/v1","value":{"stage":"reviewed"}},"inputs":{}}
```
```json
{"order":"smaller"}
```

The declared rule takes numeric fields; the program need not. Preserve self, swap and transitivity laws, `incomparable` on success and `missing` on exit 1. The cycle probe passes the checker, not the law. See P `spec/cost/type/main.md`, `spec/cost/concept/comparable/readme.md`.

2. For a judgement widen the decider's **question** mechanism, not `.compare`. Proposed opt-in question `pair`, using the same executable, JSON and offered-word discipline as T `csv-decider-1223/contract.md`. Do not send this to an unmodified `trial-1` executable: some treat every other question as `winner`.

```json
{"contract":"pair-1","question":"pair","answers":{"first":"prefer a","second":"prefer b","same":"tie for this purpose","unknown":"cannot tell"},"readings":{"a":"retry automatically","b":"show pending"},"settings":{"criterion":"avoid sending an accepted request twice","state":"accepted, not done"},"language":"en"}
```
```json
{"answer":"second","why":"A retry could send the request twice."}
```

`a,b` are values or references to frozen evidence. `criterion` names the question, including its scope. The offered meanings fix direction; equality questions offer `same,different,unknown`. No universal list of capabilities: a caller binds a supported question to an executable; absence means no such judgement. Existing tests and equality programs can supply answers directly through adapters.

A tie is evidence, not ignorance. Failure to run is neither. `bigger` can mean further along a declared order; it does not mean desirable. Keep `better` out of cost order. A pair answer is a reading, not permission to act.

Who, when, inputs and spend belong in the caller's call row, not the judge's self-report. Record the reason and inspectable evidence instead of a confidence percentage. Show repeat and reversed-pair results when actually obtained.

**Bin 2:** caller selects judge within grants; default named local check, otherwise no judgement and no paid call. Print resolved judge/version, criterion and source beside answer. Replay the same pair with a selected reader and show both reasons. Preserve existing `winner` words; a pair-aware decider can read an extra flat `clean_pair` reading, older ones ignore it.

Duet's reported three shapes suffice: a verdict is one offered word, not a fourth shape. Keep numeric bounds; use `in` for words and the type's order for typed bounds. `by` can name the producer of a judgement; don't hide a paid call inside arithmetic. I have not seen Duet's draft.

## Q3. What we give up

No meaningful sum, mean, exchange rate or margin for “cleaner”. Counting votes measures votes, not cleanliness. Counting independent exam passes measures observed success, not how good a passing answer is. Keep measured seconds, money, tokens and rates where the units answer his question. A cleanliness score can reward splitting a coherent module just to reduce file size.

A limit on **total spend** needs an aggregation rule, not necessarily a scalar. A limit on **what may happen** may need no total: “publish only if review is in {approved}”. Name the subject, moment, evidence and action. For a typed maximum, only smaller/equal proves within; incomparable does not. Missing evidence does not certify compliance. Today's P `spec/impl/std/limit/main.md` and three judges are numeric; this is a proposed widening, not available enforcement. Check before publication, not after an irreversible effect.

Judged pairs can cycle. Never feed them to a sort as an order. Keep the actual edges; a cycle or disagreement is not a winner. All pairs cost n(n-1)/2 calls. **Bin 2:** run owner chooses comparison plan and caps; default challenger against incumbent only, keep incumbent on unresolved evidence. Show plan, remaining calls/asks and observed conflicts. Test a three-way cycle with all-pairs enabled and with a one-call cap; report unexamined pairs. Charge failures too. Version the judge and show drift on frozen examples; no inference from yesterday's votes to today's judge.

## Q4. If/else

Yes: `if fits(X,S)` or `if pair(A,B,criterion) says first`. Branching needs a distinguishable answer, not a quantity (§§758,761).

**Bin 1:** T `aos-c-1223/interfaces.md` §1 can check names, operand schemas, supported question, offered answers, evidence access, spending grant and where each outcome goes. It cannot check that a reader will agree. For a pair, ordinary else covers known alternatives only; require an explicit unknown path or insert a visible hold. Broken call follows failure handling, never a fabricated answer. Do not change decl's binary pass rule to get this.

In `calls.jsonl` retain the §3 row including `by,at,input,output,outcome,spent,gaps`; hash the request with settings and evidence and the answer with reason. Add `verdict` as a readable copy and link the branch to the call id. A valid `unknown` is `done`; timeout is `failed`. Record actual model/user child calls. Replaying recorded evidence repeats the decision; asking again is a new call, possibly a different result.

## Q5. When only he can say

Show just the difference and consequence: “Which makes the missing worker clearer? [A] [B] [Both alike] [Can't tell]”. Show the two lines together. No required explanation. Use attention's four-option `decide`, recommend deferring when no preference is known; validate returned words since attention accepts free text. Don't keep a decider waiting ten seconds for him: put the question aside and resume on reply.

**Bin 1:** store the actual tick, reader, scope, criterion, evidence identities, display order and context in a user call. Reuse only an applicable answer, reversing first/second for reversed presentation of the same alternatives. Coalesce pending duplicates. Changed evidence, purpose, reader, revoked answer or relevant context invalidates reuse. Preserve “can't tell”; don't ask again merely because it wasn't useful.

**Bin 2:** user's reuse scope defaults to this job; show source tick and scope. Test explicit reuse across jobs on unchanged evidence, then change one alternative. A preference spends attention, earns no trust and grants no consent. Adoption still goes through the keeper's price and current-version check. Attention alone does not authenticate a grant.

## Q6. Three worked cases

Invented fixtures, not runs. Below are the literal `readings` and replies for Q2's pair envelope; criterion and offered meanings stated per case.

**a. Refactorings.** A incumbent, B challenger, identical exam and allowed writes. Reader judges single ownership of blueprint state, preference words.

```json
{"a":{"state":"load and blueprint share one owner"},"b":{"state":"load keeps a second copy of _vars"}}
```
```json
{"answer":"first","why":"B has two places to reset between loads."}
```

Then `winner`, using that reading, lower time and money preferred:

```json
{"old":{"seconds_review":43,"usd":0.12,"seconds_wall":80,"runs_passed":5,"runs_done":5},"readings":{"seconds_review":28,"usd":0.09,"seconds_wall":65,"clean_pair":"first","runs_passed":5,"runs_done":5}}
```
```json
{"answer":"old","why":"B saves review, money and time; A owns state once. Equal observed passes do not settle that risk."}
```

Proposed conservative decider, not T `aos-c1-1223/deciders/shipped`. Five passes each still give about 57–100% each at 95%. Add a consecutive-load test rather than score the concern.

**b. One frozen tree.** Criterion: same parent/id and target only, complete snapshot for that view. Extract both texts against it.

```json
{"a":"team has child bob running /check","b":"team/bob -> /check","snapshot":{"team/bob":"/check"}}
```
```json
{"answer":"same","why":"Both name the same child and target.","diff":[]}
```

Same input, preference for a reader finding the path to copy:

```json
{"answer":"second","why":"B gives the literal path; A makes me assemble it."}
```

Change B to `team/bob -> /build`:

```json
{"answer":"different","why":"B disagrees with the snapshot.","diff":["~ team/bob target: /check -> /build"]}
```

Missing descendants mean unknown for full shape, not equality of what remains. Matching both texts to each other alone cannot establish fidelity to live state.

**c. Attention.** Criterion: earlier in today's default `next`, two separate topics.

```json
{"a":{"title":"Choose a module name","level":"normal","noted":false},"b":{"title":"Stop a blocked release?","level":"high","noted":true}}
```
```json
{"answer":"second","why":"High precedes normal; notes break ties within a level."}
```

No urgency score, model or question to him. P `spec/agent/attention/standard.md:69` already does this; use its batch order, not repeated pair calls.

## Q7. Objection and trial

The strongest objection is not hidden numbers. It is that **a word can hide arbitrary policy just as well as a score**. If readers reverse their choice when sides swap, or a simple check predicts every useful choice with less review, drop the paid judge for that job. If consumers only need existing test results, don't standardize `pair-1` yet.

Smallest trial: with an existing scratch build in T `aos-c2-1223/`, run `./tree check`. It rebuilds the returned text, compares observed shapes and prints changes or same shape plus gaps (`back.py`). Then show two renderings of one difference, tick which identifies the repair, and replay with sides reversed without asking twice. The first part exists; the tick/reuse adapter is proposed. I ran neither and did not verify a ready scratch build.

**Bin 3:** name this trial `pair-1`; no permanent naming decision. **Bin 4:** none.
