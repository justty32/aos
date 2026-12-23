Argon's stage-3 cross-reading for compare-noq-1223: replies to fable and astra, self-corrections, and final positions A-K.

# reply-argon

## Cross-reading

### On fable

- **Changed my mind (`pulls_apart` vs `cannot_tell`, `looked_at`, `addable`, `verdict`):** Fable's Q1 split between `incomparable` (both looked at, neither ahead -- a finding) and `cannot_tell` (could not judge -- ignorance) fixed a real blur in my draft. `looked_at` / `not_looked_at` (Q2) and the `verdict` key on `calls.jsonl` (W3) are leaner and sharper than my shapes; Q3's "comparing never needed a number; **adding** does (`addable`)" is exact.
- **Agree:** Widening `trial-1` with `prefer` (confirmed fail-safe by `facts/probes.md` 2), keeping `.compare` pure, never inferring A > C from user ticks (Q5), and keeping attention's `next` as a cheap rule rather than `O(n^2)` model pairs (Q6c).
- **Disagree (`shape.compare` `detail`, `recommend` steering, judge writing `by`, Bin 4):** (1) Fable Q6b puts `detail` on `.compare`'s reply, which breaks proto9: `proto9/lib/base/aos_stat.py:267` (`has_keys` in `aos_stat_type.py:52`) rejects any key other than `order` (`facts/probes.md` 1); diffs belong on the `prefer` wire. (2) Showing an earlier judge's answer as `recommend` on the user's tick (Q5) steers him and corrupts fable's own `agreed 7 of 8` count; *one interface (Bin 2):* default blind randomized A/B (`--show-rec` optional, marks `"steered": true`, chooser user, test compare steered vs blind rows). (3) Caller, not judge, writes `by` (astra is right). (4) Transitivity checks in `check-comparable` belong in Bin 3 (not step 1), and Chinese screen wording is Bin 2 (`language`), not Bin 4. (5) `./tree check` alone (Q7) already exists and tests shape only, not judged comparison.

### On astra

- **Changed my mind (caller owns metadata, strongest objection, snapshot grounding, async user):** Astra Q2 convinced me the **caller**, not the judge, must record `by`, `at`, `input` hashes, and `spent` in `calls.jsonl` (judges cannot self-certify spend or identity). Astra Q7 ("a word can hide arbitrary policy just as well as a score") was immediately proved by haiku inventing "spent tokens are sunk costs" (`facts/probes.md` 3) and replaces my objection. I also adopt Q5's async user-question rule (never hold a 10 s decider waiting on a person), reusing `cannot_tell` ticks, and Q6b's grounding of tree descriptions against a live snapshot before comparing readability.
- **Agree:** `same`/`tie` is positive evidence distinct from `cannot_tell` and `hold`; keep `better` out of `.compare` and `decl` binary; `incomparable`/`missing` never certify a typed limit; never hide paid calls in arithmetic.
- **Disagree (`pair-1` vs `trial-1`, nesting `a`/`b` under `readings`):** Astra avoided adding a question to `trial-1` fearing old deciders treat unknown questions as `winner`. `facts/probes.md` 2 disproved that: both shipped `trial-1` deciders return an unoffered word, which `trial-1` turns into failure -> `hold` (fail-safe). So widening `trial-1` avoids a second contract. Also keep `a`, `b`, and `criterion` top-level rather than stuffing them into `readings`/`settings`.

### Self-corrections

- Dropped `by`, `basis`, and `spent` from judge stdout (caller writes them into `calls.jsonl`).
- Split my `cannot_tell` into `pulls_apart` (trade-off) and `cannot_tell` (ignorance); deferred `enum_order` in `type.json` to Bin 3 (`.compare` handles pure labels today).
- `swapped_agreed: true` is necessary but insufficient: haiku passed 30/30 swap checks yet made up a priority and gave a false `why` (`facts/probes.md` 3).

## Positions

**A. The wire.** Add question **`prefer`** to **`trial-1`** (fails safe on old deciders per `facts/probes.md` 2). Top-level `a`, `b` (pairs only; tournament for `k>2`) and `criterion`. **Caller** writes `by`, `at`, `input` hashes, `spent`, and swap results in `calls.jsonl`; **judge** returns only its verdict and inspectable basis:
```json
// in:  {"contract":"trial-1","question":"prefer","criterion":"clearer tree text; do not invent weights","answers":{"first":"a","second":"b","same":"tie","pulls_apart":"trade-off","cannot_tell":"unsure"},"a":{"ref":"t1#a1b2c3d4"},"b":{"ref":"t2#e5f6a7b8"},"settings":{},"language":"zh"}
// out: {"answer":"first","why":"shorter and defines decl","looked_at":["chars","terms"],"not_looked_at":["style"],"used_priority":"none","diff":[]}
```

**B. The words (5 fixed meanings; crash/bad-word = `hold`, never an answer).**
- `first` (`a` ahead for `criterion`), `second` (`b` ahead), `same` (looked at, equivalent -- positive evidence), `pulls_apart` (looked at, sub-criteria conflict -- a finding), `cannot_tell` (missing facts, swap flipped, or ambiguous -- ignorance).
- Mapping from `.compare` (cost, smaller=better; flip `smaller<->bigger` when bigger=better): `smaller->first`, `bigger->second`, `equal->same`, `incomparable->pulls_apart`, exit 1 `missing->cannot_tell`. Caller may narrow `answers` (e.g. `same/different/cannot_tell` for equality).

**C. How sure & catching made-up priority.** No confidence number. Caller logs factual `evidence: {"kind":"rule|model|user","trials":n,"agreed":k,"swap":"agreed|flipped|off"}`; judge returns `looked_at[]`, `not_looked_at[]`, and `used_priority` (`"none"` or explicit rule). Caller passes explicit `criterion` ("return `pulls_apart` on conflict; invent no weights") plus structured facts so picking `first`/`second` with `used_priority != "none"` or contradicting input facts is immediately visible.

**D. The record.** Add one key `verdict` to `calls.jsonl` (`aos-c1-1223/record-format.md`): `{"question","criterion","answer","why","looked_at","not_looked_at","used_priority","diff","evidence"}` (`by`, `at`, `input`, `spent` already exist; `outcome` is `"done"` for any valid word, `"failed"` on `hold`). `decisions.jsonl` is **not** needed for new callers (keep only for existing `csv-decider-1223` scripts).

**E. Limits.** Smallest widening (Duet's 3 shapes): `in` for word sets, `max`/`min` holding a cost-type stat checked by `.compare`, optional `by` program. On `incomparable` or `missing`: Bin 2 `on_incomparable`/`on_missing`, default **`refuse`** (chooser: kernel in `limits.json`; seen: `limit ls` + log; test: feed `stage` `incomparable` under `refuse` vs `warn`). Paid judge in a limit rule: default **no** (`spec/impl/std/limit/main.md:65` stays deterministic); opt-in only via an explicit blocking hook or `by` under its own cap/timeout, never hidden in arithmetic.

**F. If/else.** A comparer branch is a switch; `else` covers only the remaining **decided** words, never `cannot_tell` or `hold`. If the text omits a `cannot_tell` branch, Bin 2 `on_unknown` applies: default **`keep`** (keep what is in force, no irreversible act, visibly logged in `calls.jsonl`); other values `ask`, `fail` (chooser: author/kernel; seen: text + row; test: feed `cannot_tell` under `keep` and `ask`).

**G. The user's tick.** Four validated ticks via `attention` `decide`: `[A]`, `[B]`, `[Same/either]`, `[Cannot tell]`. Do **not** show a prior judge's answer as `recommend` by default (Bin 2: blind randomized A/B keeps ticks clean for calibration; `--show-rec` optional, sets `"steered": true`). Reuse default `this_job` (exact `criterion` + both hashes in either order, flipping `first<->second`; also reuse `cannot_tell`; chooser user `--reuse`; test swapped hashes); ends on hash/criterion change, scope change, or `bad`/revocation.

**H. First steps (3 max) & Bin 3.**
1. **S (0.5d):** `prefer` adapter on `trial-1` + `verdict` in `calls.jsonl` + swap wrapper + 2 judges (`dominance`, `haiku` with `looked_at`/`used_priority`).
2. **M (1-2d):** Blind 4-tick user prompt + exact-hash reuse cache (fixing `attention` key check) and run 20 real pairs (`aos-c` + `tree-text`).
3. **M (1-2d):** Wire `aos_stat.py` `.compare` + `in` into one scratch limit checker (`stage`, `eca.load`) with `on_incomparable=refuse`.
**Not yet (Bin 3):** `enum_order` in `type.json`, `check-comparable` transitivity test, multi-judge voting, preference learner, 3rd `decl` exit code, sorting by judged pairs.

**I. Smallest thing this week.** Run `thinking/2026-12/23/aos-c2-1223/tree check` *(exists)* then `thinking/2026-12/23/compare-noq-1223/try-prefer --a <d1> --b <d2> --criterion "clearer for terminal reader; no invented weights" --judge haiku --swap` *(proposed, ~80 lines)*. He sees `same shape` + gaps first (zero tokens), then `prefer` verdict, `swap`, `looked_at`, `used_priority`, `why`, and a blind 4-tick pick replayed swapped (reused, zero re-ask). Real work: it evaluates actual `tree-text-1223`/`aos-c2-1223` outputs and tests whether `haiku` invents priorities before `tree-text` trusts it.

**J. Strongest objection & test.** *A verdict word can hide an invented priority or false reason just as silently as a score -- as haiku did 5 of 6 times on a mixed pair while passing every swap check.* Settled on **20 real pairs** (blind user ticks vs rule + model): ban model judges on that job if `>= 4/20` (20%) invent priorities, give false `why`, or flip on swap; drop pairwise judging there if a 2-field rule (`tokens` + `pass`) matches `>= 18/20` (90%) of user ticks.

**K. Bin 4 (For him).** **None.** All wire keys are Bin 1 (`trial-1` + `calls.jsonl`), all policies/judges/defaults are Bin 2, and `enum_order`/transitivity are Bin 3; nothing needs his ruling until a permanent `proto9/spec/` edit or installed command name is proposed.
