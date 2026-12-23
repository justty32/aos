The contract between the trial, its decider program and the trust keeper: what is given, what is answered, what happens on failure.

# Contract

← [README](README.md)｜what the trial showed: [notes](notes.md)

## The decider

Any executable. The trial starts it once per question, writes one JSON object to its stdin and closes it, and reads one JSON object from its stdout. Exit 0. It may ask a model or a person as long as it answers within `--decider-timeout` (10 s). It never changes anything itself.

```json
{"contract": "trial-1", "question": "winner",
 "answers": {"new": "adopt the new version", "old": "...", "ask": "..."},
 "readings": {}, "old": null, "change": null, "comparable": null, "next": null, "settings": {}, "language": "zh"}
```

| Key | What |
|---|---|
| `question` | `go_on`: may one more agent call start? `result`: may this run's result be used at all? `winner`: which version is used from now on? |
| `answers` | The words allowed for this question, each with its meaning. Only these are accepted |
| `readings` | This run so far, below |
| `old` | `winner` only: the readings of the version in use, `null` when there is none |
| `change` | `winner` only: `{"changed": ["task"], "price": 1}`; `price` is what adopting costs in trust, `null` = the keeper could not say |
| `comparable` | `winner` only: `null`, or one line saying why the two runs cannot be compared |
| `next` | `go_on` only: `{"case": "refund", "run": 2}` |
| `settings` | What the caller gave with `--set KEY=VALUE` (JSON when it parses, else text) |
| `language` | The language of anything shown to the user: `zh` (default) or `en` |

Answer: `{"answer": "new", "why": "one short line in English"}`. Both required. Optional: `why_user`, the same reason in `language`, put into the question to the user; without it the question shows `why`. Further keys are ignored.

### Readings

One flat object. Nothing in it is marked as cost or as effect: the decider weighs what it likes. A decider must ignore names it does not know. A number nobody knows is `null`; one that is only a lower bound is given and its name is listed in `at_least`.

`runs_planned`, `runs_done`, `runs_running`, `runs_passed` (no wrong row), `runs_failed` (the agent did not start or its model failed), `rows_right`, `rows_wrong` (together: the rows wanted in the runs done), `rows_extra`, `model_calls`, `tokens_in`, `tokens_out`, `tokens`, `seconds_wall`, `seconds_agents` (sum), `interrupted`, `asks_to_user` (questions this worker has put to the user so far), `trust_balance`, `trust_suspended` (true/false), `cap_total_calls`, `cap_model_calls`, `cap_deadline`, `at_least` (list of names), `cases` (list of `{name, unseen, planned, done, passed, rows_right, rows_wrong, tokens, seconds}`).

`old` has the same names, as they were when that run ended.

### Words

`--words per-question` (default):

| Question | Words |
|---|---|
| `go_on` | `go`, `wait` (start nothing until a running call has ended, then ask again), `stop` |
| `result` | `yes`, `no` |
| `winner` | `new`, `old`, `ask` (put it to the user, even if the balance would do) |

`--words one` offers one closed set instead: `pass`, `wait`, `refuse`, `warn` (= pass, and the reason is printed as a warning). `wait` is not offered for `result`. `wait` means "ask again when a call has ended" for `go_on` and "ask the user" for `winner`.

`wait` while no call is running counts as `stop`. `ask` when no setting changed counts as `old`: there is nothing to ask.

### When the decider is missing or fails

Failure: no such program, not executable, non-zero exit, too slow, not one JSON object, no `why`, an empty `why_user`, a word that was not offered. Each is printed, written to `decisions.jsonl`, and the trial ends with exit 3. What it does meanwhile is chosen with `--on-decider-failure`:

- `hold` (default): `go_on` = stop, `result` = no, `winner` = old. Nothing new is spent or adopted.
- `shipped`: that question goes to the shipped decider, and the output says so. If that fails too: `hold`.

Under `hold`, once any question of a run was held, `result` is not asked any more and counts as no: nothing is adopted.

There is no setting that lets a failure through silently.

### What a decider cannot do

`--max-total-calls` belongs to whoever starts the run: the trial starts no call once that many were sent, even if the decider says `go`; calls already in flight can go past it. `new` does not adopt by itself: the keeper must take the price first.

## The trust keeper

A program, `trust`, and one folder, `<results>/keeper/`: `policy.json` (the user's: prices and what follows a bad change), `state.json` (per worker: balance, version in use, versions before it, pending question, number of questions), `log.jsonl` (every act). The balance starts at 0. The version in use and the balance are in one file, replaced in one rename, so paying and adopting cannot come apart.

`policy.json`, written with these values when missing:

```json
{"prices": {"first": 0, "task": 1, "model": 1, "tools": 1, "source": 1},
 "on_bad_change": "as-usual"}
```

The price of a version is the sum over the `worker.toml` keys it changes; `first` is the price of a worker's first version; no key changed = 0. A key without a price: the keeper refuses to price it, and nothing is adopted.

`on_bad_change`: `as-usual` (only roll back; the next change is priced as always), `suspend` (nothing is adopted, whatever the balance, until the user grants again; `grant 0` lifts it), `zero` (the balance goes to 0). Never a refund.

Commands: `trust [--dir D] [--who W] COMMAND`; one JSON object on stdout.

| Command | Does | Exit |
|---|---|---|
| `show` | balance, version in use, pending question, asks | 0 |
| `price KEY...` | `{"price": n}`; `price first` for a first version | 0, 2 unknown key |
| `adopt RUN --price-of KEY... [--over RUN]` | pays and puts RUN in use, both or neither; `--over` = the version in use when it was judged | 0 done, 4 too little trust, 5 suspended, 6 another version is in use by now |
| `ask RUN --price-of KEY... [--over RUN]` | notes the question as pending, counts one ask | 0, 6 stale `--over` (nothing counted) |
| `grant N` | N ≥ 0: adds N and lifts a suspension. Never adopts; a pending question stays | 0 |
| `grant N --for RUN` | only if RUN is pending, its `over` is still in use and price ≤ balance + N: adds N, lifts, pays and adopts, in one write. Else nothing changes | 0, 6 |
| `refuse [--for RUN]` | drops the pending question (with `--for`: only that one); the old version stays | 0, 1 nothing pending, or RUN is not it |
| `bad` | the version in use was a bad change: back to the one before, then `on_bad_change` | 0, 1 nothing before it |

Any command: exit 3 when `policy.json`, `state.json` or the folder is broken or cannot be read or written; nothing changes then, and an error is `{"error": "..."}`. `adopt` checks in this order: 6, 5, 4. The log is opened before the state is replaced, so a log that cannot be written changes nothing; a write that fails after that is a warning on stderr. `first` is accepted only while no version is in use. Adopting with no changed key only swaps in newer numbers: it is free, a suspension does not block it, and `bad` skips it, and a pending question stays, its `over` moved to the new run.

## What the user sees

- The question prints `grant N --for RUN` and `refuse --for RUN`: a line pasted twice changes nothing the second time.
- Its facts are in `<run>/question.json`, not in `table.txt`. `show` prints the last table, then any pending question (from whichever run), built anew with the present price and account. A run that asks nothing while one is pending ends with a line saying so.
- `grant`, `refuse`, `bad`, `trust` and their errors answer in Chinese, or English with `--language en`.
- Printed commands carry `--results` unless it is the built-in default (the environment variable does not count), `--who` and `--language en` likewise.
- A restore hint is a full command that can be pasted; none on `--replay` or `--fake`.
- Ctrl-C or SIGTERM while judging: exit 130, `table.txt` and `last` are still written, and what the keeper already did is shown.
