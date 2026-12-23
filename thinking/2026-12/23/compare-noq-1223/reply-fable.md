Fable's stage 3 reply for compare-noq-1223: answers to draft-astra and draft-argon point by point, then final positions A to K; nothing was run.

# reply-fable

## To astra

- **`pair-1` as its own contract.** Disagree in part. Probe 2: an unknown question gets a word that was not offered, so the caller holds. That safety needs pair words other than `new`/`old`/`ask`; the default words below are. The `question` key tells them apart.
- **`a`, `b` inside `readings`, the criterion inside `settings`.** Disagree: both keys already mean something else (`csv-decider-1223/contract.md`, key table). Top-level keys.
- **"A pair answer is a reading, not permission to act."** Changed my mind. My case (a) sent the whole mixed pair to the judge; probe 3 shows a model then makes up the priority. A judge gets one criterion; the trade-off stays with the decider or with him.
- **Who, when, spend in the caller's row.** Agree; I drop `by`, `looked_at`, `not_looked_at` from the reply. Probe 3: a `why` was false; a self-reported list is no better.
- **`same` / `different` with `diff` in the reply.** Agree. Probe 1 ended my `detail` on `.compare`.
- **Both texts against a snapshot.** Agree; it corrects my (b): two texts agreeing with each other says nothing about the tree.
- **Recommend deferring; scope "this job"; store display order.** Changed my mind on `recommend` (G); agree on the rest.
- **No word for "pulls apart".** Disagree (B).
- **Strongest objection: a word hides a policy.** Agree; better than mine, and probe 3 is the case.

## To argon

- **Question named `compare`.** Disagree: `.compare` carries laws (`comparable/readme.md:15-17`); the same name on a lawless judge invites a sort.
- **`items` as a list.** Disagree: nobody needs k-way yet, and `first`/`second` would name list positions.
- **`by`, `basis`, `spent`, `evidence` required in the reply.** Disagree: that is the judge describing itself. The caller knows what it started, measures the time and makes the repeats; `kind` follows from who was called. Counts: agree, written by the caller. So my `settings.swap` changes too: the caller swaps.
- **A trade-off answered `cannot_tell`** (your case a). Disagree (B).
- **"Cannot limit totals without an addable number."** You are right; my draft was loose. `addable` needs a counter or gauge (`facts/cost-limit.md` §2): a total needs number fields, though not one merged number.
- **Duet's shapes with `by` as bin 1.** Disagree: the text is not in the repo (`facts/cost-limit.md` §5); a format nobody here has read cannot be fixed.
- **`on_incomparable: refuse`, `on_unknown: stop`.** Agree on both defaults; changed my mind on F. For limits, first a row in "What a kernel chooses" (`limit/main.md:89-100`), a key later.
- **`preferences.jsonl`, TTL.** Disagree: the `by: user` row is the store; a second file can drift from it. TTL: bin 3.
- **Case (c), `--judge model:haiku` reordering attention.** Disagree: a paid call per pair on every `next`; the page says the order "asks no model" (`attention/standard.md:82`).

## Positions

**A. Wire.** Question `pair`, added to `trial-1` (same envelope; fails safe). Top-level `a`, `b`, `criterion`.

```json
{"contract":"trial-1","question":"pair","criterion":"easier to find which proc owns the mail",
 "answers":{"first":"a is ahead","second":"b is ahead","same":"no difference that matters here",
  "apart":"each is ahead in some way","cannot_tell":"could not judge"},
 "a":"t1.txt#11aa22bb","b":"t2.txt#33cc44dd","settings":{},"language":"zh"}
```
```json
{"answer":"second","why":"b gives the literal path"}
```

An equality question offers `same`, `different`, `cannot_tell` and may add `"diff":[...]`. The caller writes `by`, `at`, `spent`.

**B. Words.** Five meanings; a question offers those that fit.
- `first` / `second`: that one is ahead on the criterion.
- `same`: both seen, no difference that matters (a finding).
- `apart`: both seen, each ahead in some way, no priority given (a finding; it needs a priority, not a better judge).
- `cannot_tell`: something needed was missing or unclear (needs evidence or another judge).

A broken judge is `hold`, not a word. From `.compare`: `smaller`/`bigger` → `first`/`second` once the caller says which end is good; `equal` → `same`; `incomparable` → `apart` (`different` on an equality question); exit 1 `missing` → `cannot_tell`. Folding `apart` into `cannot_tell` is what let haiku pick a side.

**C. How sure.** One caller-written key, only when it asked more than once: `"repeats":{"asked":2,"agreed":2}`, swapped orders included. To make a made-up priority visible: one criterion per question; the rule runs first and its finding is a row; a pair the rule calls `apart` goes to a model only with a `priority` in the request; a side picked without one is recorded as `apart`. The check is mechanical and needs no self-report.

**D. Record.** Extra keys on the row: `verdict` `{"question","criterion","answer","why"}`, `repeats`, `reused` (the earlier row's id). `input` holds both things and the request, by hash. A valid `cannot_tell` is `done`; a timeout is `failed`. `decisions.jsonl` stays the trial's own for its three questions; pairs do not need it.

**E. Limits.** Smallest: `in` for a word reading; `max` holding a cost-type value, within only on `smaller` or `equal`. `incomparable` counts as over; `missing` is an unmeasurable reading, so the table refuses as today (`limit/main.md:83`). No paid judge in a rule: the table "asks no model" (`:65`). A judgment enters as a reading made earlier, with its own row, and `in` tests it. `by`: not yet.

**F. If/else.** One rule: with no branch for `cannot_tell` or `apart`, neither branch runs; the step ends `stopped` with the verdict in its row, and what is in force stays. That is my "keep" and astra's visible hold in one. `on_unknown: ask|else` is the author's choice; test: inject `cannot_tell` under each.

**G. Tick.** A, B, either, cannot tell. `recommend` is "cannot tell" by default (the format demands one, `attention/standard.md:28`). Showing a judge's answer is the asker's choice; such a tick is marked `steered` and is no evidence about that judge. Reuse: this job by default, exact hashes and criterion, sides flipped when shown reversed. Ended by a changed thing, criterion or reader, or by his `bad`.

**H. First.**
1. S: `pair` in a trial script with a dominance judge and a tick judge, rows with `verdict`. He runs probe 2's pair, sees `apart`, ticks, runs again: reused.
2. M: one model judge, caller-side swap, the `apart` guard. He reruns probe 3; the mixed pair no longer gets a side.
3. M: `in` and typed `max` in one manager's table. He sees `limit ls` and a refused call.

Not yet: sorting by pairs, rules learnt from ticks, voting, `by` in limits, `enum_order`, a judged attention order. Transitivity check: not in step 1. I called it bin 1; the page says plainly that it is untested, and one compare against a fixed `max` cannot cycle.

**I. This week.** Exists: in `thinking/2026-12/23/aos-c2-1223/`, `./tree build <a text from texts/> --fake`, then `./tree check` (usage read at `tree:3-7`; not run by me). He sees `same shape: N nodes; M gaps`, or `not the same: ...` with `~` lines. Real work: "not the same" there is a bug in reading a tree back, found without a number.

**J. Objection.** "A word can hide a policy as well as a score can." Settled by 20 real pairs with his unsteered ticks: if a one-criterion model judge differs from him on more than 4, or a plain rule matches him on 18 or more, no paid judge.

**K. Bin 4.** None. The Chinese words on the tick page are a name he sees; the window asks.
