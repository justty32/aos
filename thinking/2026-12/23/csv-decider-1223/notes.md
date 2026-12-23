What the decider and trust trial showed on 2026-12-23: the runs, the three points agreed.md left open, what it does not protect against, what is missing.

# Notes

← [README](README.md)｜[contract](contract.md)｜open points: [agreed.md](../unfix-1223/agreed.md), "Still different"

## Runs

Three real runs, luna, 12 agent runs each, 145 model calls in all (49 + 48 + 48). Everything else is replay or the fake model.

| Run | Worker | Decider | Right | Tokens | What happened |
|---|---|---|---|---|---|
| 20261223-123053 | plain | shipped | 8/12 | 178201 | first version, free, in use |
| 20261223-123157 | three rules added | shipped | 9/12 | 174224 | not adopted: the one more right try was in the unseen case, which the shipped rule does not count as a gain |
| 20261223-123301 | the same | cheapest, need=9 | 12/12 | 174752 | wins; price 1, balance 0: question put to the user, old version stays |

Runs 2 and 3 are the same worker: 9 and 12 right. With 12 tries a run says little; no decider here takes that into account, the question only says it may be luck.

On copies of that results folder: granting 6 for the waiting version adopted it and left 5; then `bad` went back to the old one in all three settings (below).

## The three open points

**Verdict words.** Both are built (`--words`); the default is one closed set per question. What it shows: with the shared set the trial still needs a table of what each word means for each question, because `wait` is "ask me again later" for `go_on` and "ask the user" for `winner`, and has no meaning for `result`. So a shared set saves no rule, and a decider that knows only the four words cannot tell the two waits apart. What made both sets work was something else: the question carries the words allowed, each with its meaning. Limit of the evidence: one manager with three questions, and deciders written by the same hands.

**Define the decider in the limit spec before or after a real use.** Cannot be a setting. The contract was written before any code. Building and running it then changed the message once (`language` and `why_user`, because the reason ends up before the user, who reads Chinese) and added rules nobody had thought of: `ask` when nothing changed, the order of refusals, `first` only while nothing is in use, a stale question. A cold read then found that an answer must name its question (`--for RUN`), and that a decider that failed once must not decide later in the same run; it also added the reading `trust_suspended`. The shape (one JSON in, one word and a reason out, failure held) did not change. This speaks for writing the shape early and the keys after a use. One use only.

**After a bad change.** `on_bad_change` in the keeper's `policy.json`. Starting from balance 5, after `bad` the same change tried again:

| Setting | Balance | The next change |
|---|---|---|
| `as-usual` (default) | 5 | adopted unasked, even the very change just called bad |
| `suspend` | 5 | refused until the user grants again |
| `zero` | 0 | the user is asked |

`as-usual` is the default because it adds nothing to the user's words (trust is spent, and when it runs out he is asked). Its weak side is the first row: a keeper meant for real use should at least remember the version called bad. Who calls a change bad is the user only; nothing detects it.

## What trust does not protect against

Every agent runs as the same Linux user. Any process outside the worker's shut-in folder can edit `state.json` or `policy.json`, or run `grant`. The keeper counts and asks; it does not prevent. The CSV worker itself is shut in and sees neither the keeper nor the wanted answers. The decider is run with the caller's full rights: whoever names it must trust it.

## Missing or awkward

- Nothing here proposes changes: the new `worker.toml` came from a person's hand. A program that writes one would go through the same price.
- The keeper does not remember refused or bad texts, so the same change is asked again after a new run.
- The seconds between question and answer are logged (`answered_after_s`), from printing, not from when he looked.
- A decider is started before every agent run: 0.03 s each on average, 0.07 at most, so a decider that asks a model would slow the run by its own time, one question at a time.
- `cheapest` counts right tries, so `need` must be set again when `--runs` changes.
- Versions are compared only when cases, `--runs` and caps are equal, as in csv-trial.
- `spec/impl/std/limit` rows know a number and an action; the readings here include a list per case and `null`. A named decider there needs the readings as an object, not one number.
- Any results folder under `/tmp` made every agent fail to start (seen with `--fake`); not looked into.

## For other lines

- **The calls cap.** Since commit `396233e1d`, `max: N` in the llm kernel's limits lets exactly N calls through; before, N+1. `agentcall.py` here (a copy) and the original in [csv-trial-1223](../csv-trial-1223/README.md) both measure it once per tree with the fake model, and write N or N-1. So an old install needs nothing. Only the new kernel was run; the old branch was not. The three real runs used this measurement.
- **Fields added to the record of one agent call**, for a cost ledger: `parent` (the run folder's name), `limits`, `source_version`, `check_version`, `cache_read`, `cache_write`. Left out: how many questions were put to the user (a fact of a run, not of a call: `asks_to_user` in the readings, and `keeper/log.jsonl`); the id of a parent agent (a person starts this trial, there is none).
