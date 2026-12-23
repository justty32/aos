Argon's outsider review (stage 5) of compare-noq-1223 agreed.md: findings, proposals, readiness verdict, and one sentence for him.

# review-argon

## (A) Review

1. **Priority-invention guard misses prose pairs, and Probe 4 is overstated.**
   *Sentence:* `"With incomparable offered and the priority stated it was right 18 of 18 (probes 3, 4)."` and Open row 3: `"A model picks a side where the rule found incomparable and priority is null | recorded as incomparable | ... | probe 4"`.
   *Wrong/missing:* Probe 4 tested 1 easy invented pair on 1 model while bundling `incomparable`, `"do not make one up"`, and `priority` together (`probes.md` 4 notes it cannot tell which worked); `agreed.md`'s literal `answers` map dropped `"do not make one up"`; Probe 4 never triggered the caller override; and the override only works when a mechanical rule ran first, leaving prose pairs (Case (b)) unguarded.
   *Breaks:* He reads "18 of 18" as proven reliability, and on prose pairs a model silently invents priorities (e.g. brevity over clarity) with nothing catching it.
   *Change:* Qualify Probe 4 honestly (1 invented pair, 1 model, 3 bundled changes), keep `"do not make one up"` in `incomparable`'s meaning, and test the override with a fake always-`first` judge on a rule-`incomparable` pair.

2. **`prefer` contradicts `trial-1` on timeout, required `why`, and extra keys.**
   *Sentence:* `"2. A judged comparison: one more question, prefer, in the decider contract trial-1."` and Case (b): `{"answer": "different", "diff": ["~ team/bob target: /check -> /build"]}`.
   *Wrong/missing:* `trial-1` enforces a 10 s timeout, requires `"why"` on every reply, ignores extra keys, and defines `readings`/`old`/`change`/`comparable`/`next`. Case (b) omits `"why"`, `"diff"` is absent from `verdict` in #3, and `If built` Step 1 calls the user tick page a `trial-1` "tick judge" though a person cannot tick in 10 s.
   *Breaks:* A strict `trial-1` runner fails Case (b) with exit 3 (`hold`), silently drops `"diff"`, and times out every human tick (and slow swap-checked model calls).
   *Change:* Add `"why"` to Case (b) and `"diff"` to `verdict`; state how `prefer` widens `trial-1` (optional old keys, preserved `"diff"`), and specify that user ticks run asynchronously outside the 10 s timeout.

3. **The 20-pair test rejects an honest model judge when `priority` is `null`.**
   *Sentence:* `"Test: 20 real pairs with his unsteered ticks. Default bars, changeable: drop the model judge if it agrees on fewer than 18 or invents a priority (fable would allow 16); drop judging there altogether if a plain rule agrees on 18."`
   *Wrong/missing:* On mixed pairs with `priority: null`, an honest model answers `incomparable` while the user ticks `A` or `B` from preferences in his head; counting that as disagreement fails the honest model. Also `18/20` (70-97%) and `16/20` (58-92%) overlap at 95% Wilson.
   *Breaks:* Any real mixed batch kills a compliant model judge for obeying "do not invent a priority".
   *Change:* Split the test: require 0 invented priorities when `priority: null`, and score `>=18/20` agreement only on pairs where the criterion and priority given to the model match what he judges by (marking 18/20 a coarse screen).

4. **`Limits` conflicts with `limit main` on `missing` (exit 1 vs 5), `limit set`, and kernel freedom.**
   *Sentence:* `"Two widenings: in for a word reading (review in approved), and max holding a cost-type value, judged by that type's compare. ... No model inside a limit rule"` and Open row 7: `"incomparable or missing under a limit | refuse | table's owner | limit ls | a mixed vector"`.
   *Wrong/missing:* `limit main` treats an unmeasurable/`missing` reading as a broken table (exit 1, blocking ALL calls), not a single-call limit block (exit 5); it also rejects non-numeric `max` and unknown keys (`in`, or any `on_incomparable` key for `limit ls`) and fails `limit set` with exit 2. Banning models in limits flatly contradicts `limit main` ("What a kernel chooses" + blocking hooks) and ruling 1.
   *Breaks:* Putting `in` or typed `max` into `limits.json` breaks existing managers with exit 1; lumping `missing` with `incomparable` hides broken sensors or locks out unrelated calls.
   *Change:* Separate `missing` (exit 1 broken table vs per-call policy) from `incomparable` (exit 5 default `refuse`), note `limits.json`/`limit set` must widen in Step 3, and state "no model" as the shipped table's default (`limit/main.md:65`), leaving blocking hooks free.

5. **`incomparable` and `cannot_tell` still blur on `null` fields, `if` fallback, and Case (b).**
   *Sentence:* Case (a): `"Rule first: tokens a, clean mixed, review b, the rest equal: incomparable."`; Open row 4: `"if without a branch for the two honest words | neither branch runs ... | feed it cannot_tell"`; Case (b): `"Two versions of a process: the first question alone."`
   *Wrong/missing:* Case (a) ignores how `usd: null` is handled (if required, it must be `cannot_tell`, not skipped into `incomparable`); Open row 4 tests only `cannot_tell` and forces one knob for two distinct acts (trade-off -> `ask` vs missing -> `stop`); Case (b)'s last line treats comparing two versions of a *process* as shape-only, ignoring spend and clarity.
   *Breaks:* Skipping required `null`s mislabels ignorance as a trade-off; one `if` knob cannot separate missing evidence from conflicts; comparing two `tree-text` process versions by shape alone misses a 35x token regression.
   *Change:* Rule that any `null` field named in `criterion` gives `cannot_tell`; separate `on_incomparable` and `on_cannot_tell` defaults (testing both); change Case (b)'s last line to "Two versions of a tree" (two process versions use Case (a) + Case (b)).

6. **Four-bin gaps: invisible swap, `attention decide` incompatibility, missing `outcome` and chooser flags.**
   *Sentence:* Open rows 1, 2, 5, 6: `Seen in: repeats` (`{"asked": 2, "agreed": 2}`), `Tick page | ... no recommendation shown`, `Reuse | same job ... | user | reused | change one byte`.
   *Wrong/missing:* `repeats` does not show whether sides were swapped vs repeated in one order; current `attention decide` *requires* a `recommend` and does not check keys (`attention/standard.md:28`); rows 1 and 6 omit chooser flags, row 6 omits tests for swapped reuse and reusing `cannot_tell`; #3 never states `calls.jsonl` `outcome` for `incomparable`/`cannot_tell` (`done`) vs `hold` (`failed`).
   *Breaks:* Readers cannot verify swap ran; Step 1 breaks if wired to `attention decide`; builders map `cannot_tell` to `refused`/`failed` or re-ask after a `cannot_tell` tick.
   *Change:* Add `"swapped": true|false` to `repeats`; build Step 1's tick judge as a plain validated prompt (not current `attention decide`); state `outcome: "done"` for all five valid words and `"failed"` (no `verdict`) for `hold`; add `--judge`/`--reuse` flags and test swapped + `cannot_tell` reuse.

7. **Opening claim overstates both what comparing needs and what aos does today.**
   *Sentence:* `"1. Can it be done without quantifying? Yes, and aos does it already. Comparing needs an order; only adding needs numbers."`
   *Wrong/missing:* Equality and `fits` need no order, and `prefer` explicitly promises no order laws (cycles happen). Leading with "aos does it already" hides that limits and judged pairs do not work without numbers today.
   *Breaks:* A tired reader assumes nothing is missing or tries to sort `prefer` results as an order.
   *Change:* Rewrite to: *"Yes: comparing needs a clear question and answer set, not a number (only totals need addable numbers). Today aos does fixed checks and pure type orders, not non-numeric limits or judged pairs."*

## (B) Proposals

8. **Keep lightweight `"cited"` evidence on prose pairs where no rule exists.**
   *Sentence:* `Where they differed` row 4: `"Judge reports used_priority, looked_at | argon yes; fable, astra no | no: priority in the request instead"`.
   *Missing/breaks:* Without a rule running first on prose pairs (Case (b)), a false `why` (like Probe 3's false claim that A had less to review) goes unnoticed unless the user re-reads both texts.
   *Change:* Keep `priority` in the request and allow an optional `"cited"` list of short quotes or field names in `prefer` replies so false claims are spot-checked quickly.

9. **Fix canonical hashing for inline `a`/`b` values in `calls.jsonl` `input`.**
   *Sentence:* `"a and b are values or name#hash."` and `"The caller writes by, at, input, spent, as today"`.
   *Missing/breaks:* Inline JSON objects serialized with different key orders yield different hashes, breaking `reused` lookups and `record-format.md`'s `name#hash` rule.
   *Change:* Specify canonical JSON (sorted keys, 8-hex sha256) for hashing inline `a`, `b`, `criterion`, and `priority` into `input`.

10. **Include the runnable week-one command in `agreed.md`.**
    *Sentence:* `If built` Step 1: `"1. S: prefer in a trial script, a rule judge and a tick judge, rows with verdict."`
    *Missing/breaks:* `agreed.md` omits the existing number-free comparison he can run immediately (`aos-c2-1223/tree check`), leaving no runnable anchor before he approves Step 1.
    *Change:* Add one line above `If built`: *"Runnable today with no build: `thinking/2026-12/23/aos-c2-1223/tree check` (shape equality + gaps, zero numbers); Step 1 adds `prefer` beside it."*

**Ready to show him?** No: fix points 1-7 first (short text edits only) so he is not shown an overstated 18/18 probe, a broken `trial-1` Case (b), or a 20-pair test that rejects honest models.

**One sentence for him:** AOS already checks spec fit and pure partial orders without numbers; adding one five-word `prefer` question (keeping trade-offs apart from missing facts) lets rules, models, or your ticks compare anything else, as long as priorities are stated explicitly and non-numeric limits stay separate from paid judges.
