Evidence from the 2026-12-23 trials: what was run, the measured numbers, and what went wrong.

`T/` = `thinking/2026-12/23/`.

# 1. CSV trial (`T/csv-trial-1223/README.md`, `notes.md`)

What: each call starts a fresh `src/fsm-text` agent in a scratch tree; 4 CSV cases (duplicate, quoted, refund, unseen); a checker compares rows. One file, `worker.toml` (`source, model, tools, task`), is tuned. Real models offered: `luna`, `haiku`.

README run (luna, `--runs 2`): pass 6/8 (75%, 95% range 41-93%); tokens in/out 112568/3182; 32 model calls; 37.9 s wall; 8.8-14.6 s per run; median 4 calls per run. `refund` 0/2; the other three 2/2.

Changes tried once each: three rules in `task` → 7/8; giving a shell tool → 7/8. The author says too few runs to tell which helps. Total luna calls while building: 145. A default round (4 cases × 3 runs) is about 48 calls, about 170k tokens, about 1 minute (README's estimate). No money figure: the ledger has tokens only.

Recorded copies used by the decider (`T/csv-decider-1223/recorded/*/calls.jsonl`, counted by me):

| Set | Passed | Calls | Tokens in/out | Sum of agent seconds |
|---|---|---|---|---|
| plain | 6/8 | 32 | 112568/3182 | 99.2 |
| rules | 7/8 | 32 | 113620/2871 | 92.7 |
| shell | 7/8 | 32 | 119216/3801 | 108.3 |

Errors seen (luna, plain task): a duplicated refund row subtracted twice; a refund-only customer dropped; one order counted twice.

Pitfalls (`notes.md`):
- `S agent ask` returns text only, runs outside the kernel, takes no model, tools, cap or namespace; the trial uses `kernel exec`, wait, `llm set`, `tools add`, `ask`, `kernel rm --kill`.
- `ask` exit 3 covers both a limit refusal and a failed model; the ledger must be read for `rc` 5.
- No "ready" wait after `kernel exec`.
- `agent tokens` counts successful calls only; a killed call vanishes from it.
- No per-call record; no command to add a limit row per caller; `max: N` allows N+1.
- Ledger has no money; no query for one caller; nothing says when a killed caller's call is booked.
- The source fixes the model name (`smart-good`); `exec` cannot choose it.
- A tool copied out of the install fails (`ModuleMissing`).
- Nothing in proto9 runs a source N times, judges, or keeps the better version.
- The agent is removed with its history, so the record cannot say which tools it used.

# 2. CSV decider (`T/csv-decider-1223/`) — in progress

State now: the folder is untracked in git; no README yet. Present: `contract.md`, `trial.py`, `decide.py`, `readings.py`, `trust.py`, `trust`, `deciders/{shipped,cheapest,first-wrong,never-ask}`, `recorded/`, `test_decider.py`, `test_trust.py`. I did not run the tests; no results are written down.

Contract (`contract.md`): the decider is any executable, one JSON object in, one out (`{"answer","why"}`), for questions `go_on`, `result`, `winner`; `--decider-timeout` 10 s. Readings are flat; unknown = `null`; lower bounds listed in `at_least`. Failure is never silent (exit 3; default `hold`: stop, not usable, keep old). A `trust` program holds a balance and prices adoption by which `worker.toml` keys changed; balance starts at 0. No money amounts.

# 3. Blueprint trial (`T/blueprint-trial-1223/README.md`)

One round, no retries (fake model first). Blueprint built 1 kernel + 2 procs (`lead` no model, `clerk` fsm on luna) + one `src()` folder + one task letter.

- `show` 0; `build` 0 in about 1 s; second `build` 0, nothing re-sent; `destroy` 0, second destroy 0.
- Model calls 7 (cap about 20); 54872 input tokens (12160 cache read), 827 output; file written at 20 s, reply at 23 s. About 18 min waiting on the machine's heavy-job gate, not counted. No money figure.
- Task: copy "not done/not verified" lines from three READMEs. 4 lines, all verbatim, counts right; one line broke the one-line format (embedded newline); two deliberately deferred items in cost-step2 were left out.

Friction: `scratch down` flags a live-tree one-shot request as lost and keeps the folder (exit 1); `build` has no wait-until-done; second `build` does not say the letter was skipped; long letters print on one line; `--src` and `--var` must be repeated exactly each time; the task letter did not forbid newlines in quotes.

# 4. Duet cost inventory (outside this repo)

`~/aos/peer/duet/peer/repo/duet/reports/2026-12-23/cost/` (`README.md`, `證據.md`). Ran on aos `15e5d2e8e` with the **fake model only**; aos's own tests: 799 passed/0 failed and 22/0 (cgroup cells skipped).

- Tokens: measurable and capped, but overshoot: cap 100, one call used 5000 and passed, the next got 5. Call caps allow one extra (cap 3 → 4 calls; cap 0 → 1).
- Money and custom costs cannot go in `limits.json` (the whole table breaks, all calls exit 1); a `before_call` hook capping USD 0.01 at 0.006 per call worked (0,0,5,5, ~0.15 s each) with made-up prices.
- A declared `cost.json` of USD 1,000,000 did not stop `kernel exec`: nothing reads it.
- A blocked call is logged as unknown usage, after which tokens→money answers `missing`.
- llm ledger drops cache read/write.
- A missing hook program lets the call through.
- `S agent ask` is logged as `from: -`.
- Success rate: nothing in proto9. Per-success cost wired with outside pieces: 12 calls, 9 right, 214.7 tokens per success (answers staged).
- No tree-wide cap; no cap on plain procs; money has no price source.

**"Loose-text compiler": nothing by that name** (or "loose text", `aos-C`) turned up in the duet reports. In this repo it is only a plan: `T/aos-direction-1223.md` and `T/direction-1223/agreed.md` ("Order": CSV trial → starter set → loose-text network). No trial of translating text into an aos program exists among the files read.

# What the trials imply for a translator (my reading, not measured)

- The only end-to-end generated-tree evidence is a hand-written blueprint, not a translated one.
- Targets that have been exercised: a blueprint (Python), a source folder, `worker.toml` (trial-only).

## Not read / unsure

- Not read: `trial.py`, `agentcall.py`, `tree.py`, decider and trust code; the duet `draft-types/`, `run/` logs and Chinese definition draft; the scratch evidence folder of the blueprint trial.
- The recorded sets' totals were summed from `calls.jsonl`; "rules" and "shell" being the README's "once each" changes is inferred from their `task` length and `tools`.
- The README's prose says the recorded before/after was one run of its own (6/8 → 7/8, 115750 → 116491 tokens); it may differ from the recorded sets.
- The loose-text search: a grep of the whole duet repo (`.git` and `secret` excluded) for loose-text / aos-C / AOSC / 寬鬆… matched nothing; other wordings could be missed.
