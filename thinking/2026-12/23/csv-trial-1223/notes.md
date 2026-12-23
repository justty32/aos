What in today's aos made the CSV trial awkward, one gap per line with the file and what is missing; raw material for the starter set.

# Gaps

← [README](README.md)

Paths are under `proto9/` unless they start with `wf/`. All were met while building or running the trial on 2026-12-23.

## Calling an agent as a function

| Where | What is missing | What the trial does instead |
|---|---|---|
| `lib/agent/agent.py` `ask_once` (`S agent ask`) | The one-shot ask returns text only, runs outside the kernel, and takes no model, tools, cap or namespace | `agentcall.py`: `kernel exec`, wait, `llm set`, `tools add`, `ask`, `kernel rm --kill` |
| `spec/agent/main/main.md`, ask exit codes | A refused call (limit) and a failed model both end `ask` with 3 | Reads the ledger for `rc` 5 to tell them apart |
| `spec/agent/` | No "ready" wait after `kernel exec` | Polls `agent status` |
| `spec/agent/tokens.md` | Counts successful calls only, so a call cut by a kill disappears from it | Reads the llm ledger |
| nowhere | No record per agent call (outcome, spend, how it ended) | One JSON line per call, `calls.jsonl` |

## Cost and caps

| Where | What is missing | What the trial does instead |
|---|---|---|
| `spec/impl/std/limit/` | No command adds a row for one caller; `limit set` changes only an existing one | Rewrites `limits.json` under a lock, one row per agent, never removed |
| `spec/impl/std/limit/` | An aos from before commit `396233e1d` lets one call more through than `max` says; since then `max: N` is N. Nothing tells a caller which one it talks to | Measures it once per tree with the fake model (`max: 0`, one call), then writes N or N-1 |
| `spec/llm/kernel/tokens.md` | `llm tokens` groups by model and preset, `llm readings` by caller but without `rc`; no query for one caller's calls | Reads the ledger files |
| `spec/llm/kernel/tokens.md` | Nothing says when the call of a killed caller has been booked | Polls `llm queue` until the caller is gone, at most 5 s |
| `spec/llm/kernel/` | No money in the ledger, only tokens | The trial shows tokens, not money |

## Trees, models, tools

| Where | What is missing | What the trial does instead |
|---|---|---|
| `wf/tools/scratch` `up` | No llm kernel option, no machine-readable output | `tree.py` copies `src/llm`, swaps `conf.json`, starts it, polls |
| `wf/tools/scratch` `down` | Any process under `~/aos/` that ends meanwhile counts as a problem, and `--rm` then keeps the folder | `tree.py` removes the folder when that is the only complaint |
| `src/llm/llm/conf.json` | Ships the fake model only; every tree must write its own list | `llm.conf.json`: fake, luna, haiku |
| `src/fsm-text/agent/llm` | The model name is fixed to `smart-good` in the source; `exec` cannot choose another | `agent llm set` after the start |
| `tool/base/*` | A tool copied out of the install fails with `ModuleMissing`: it needs `lib/aos_tool` in a folder above | Points at the tool inside `$AOS_HOME` |
| `spec/proc/ns/` | No ready list for "a worker that sees only its folder and its model" | `agentcall.py` writes one: `rest` hidden, the llm kernel's `.sock` read only |

## Judging and tuning

Nothing in proto9 runs a source N times against cases, judges the result, shows a range, or keeps the better of two versions. `trial.py`, `table.py` and `check_rows.py` do this for CSV; only `check_rows.py` and `cases/` know about CSV.

`calls.jsonl` does not say which tools the worker used: the agent is removed with its history, so "did it use the shell it was given?" cannot be answered from the record. Keeping the history of failed runs is the first thing to add.
