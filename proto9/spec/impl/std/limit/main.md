This file contains main of cost and limits in the standard implementation: cost as the difference of two readings, the three kinds of readings, the word `limit`, `limits.json`, how a call is judged, blocked by a limit, and a broken table; details at the end of the file.

# limit: main

← [limit](readme.md)

Request, endpoint, exit code: see aos-spec/base/req; "Common exit codes", "Shared action words": see aos-spec/base. Below, "the manager" is a part of the standard implementation that manages a resource and judges calls by cost; R is its endpoint, and D is the domain name its limits are kept under: `R D limit …`.

## Cost is the difference of two readings

A reading is a number that can be read at one moment: tokens used so far, calls so far, bytes held now. A cost is a later reading minus an earlier one.

- A reading can be about anything: tokens, calls, seconds, bytes, times a human was asked.
- Each cost keeps its own unit. Costs are not converted into one number.
- A reading has a name. The manager that measures it names it.
- A cost is measured by the manager it must pass through, and blocked there. A manager takes only readings it can measure.

## Three kinds of readings

| Kind | What it is | Its limit says |
|---|---|---|
| used | Only grows. Examples: tokens, calls, seconds | At most this much in a window of time |
| held | How much is held now; it is given back. Example: calls being sent at once | At most this much at once |
| per call | A number one call brings with it, known before the call is done. Example: the size of its stdin | At most this much in one call |

## limit

A manager with limits accepts the word `limit` under its own domain name:

```
R D limit ls
```

One limit per line, in the order of the file: its number (from 1), a TAB, then the limit as one line of JSON.

## limits.json

The limits are kept in `R/D/limits.json`: a JSON array, one object per limit.

```
[{"cost": "out", "who": "each", "per": "day", "max": 200000, "then": "refuse"}]
```

| Key | Value | Meaning |
|---|---|---|
| `"cost"` | The name of a reading | Which cost |
| `"who"` | `"all"`, `"each"`, or one name | Everyone added together, each one counted alone, or only this one |
| `"per"` | `"now"`, `"call"`, `"day"`, `"run"`, `"total"` | The window |
| `"max"` | A number | The most allowed |
| `"then"` | `"wait"`, `"refuse"`, `"warn"` | What happens at the limit |

- No file means no limits.
- A change to the file counts from the next call judged.

## Judging

The manager judges one call at a time, in the order the calls arrive. Its inputs are only the limits, the readings, the words of the call, and the time. No model is asked and nothing is random: the same inputs give the same outcome.

- Every limit is looked at. If any limit over its `max` says `refuse`, the call is blocked. Otherwise, if any says `wait`, the call waits. `warn` only writes a line in the log.
- A held reading takes `wait` or `refuse`. A used reading takes `refuse`, not `wait`: what is used does not come back until the window changes. A per-call reading takes `refuse`.
- The manager blocks by numbers already measured, not by a guess of what the call will use.

## Blocked by a limit

A call blocked by a limit returns exit code 5. What it asked for is not done.

- aos-spec/base leaves codes from 4 up to each domain. The standard implementation uses 5 for "blocked; sending the same call again will not help", the number a hook's block already gives in aos-spec/llm/kernel.
- The first line of stdout says in English which limit, how much is used, and the most allowed.
- The manager writes one line in its log for each call it blocks.

## A broken table lets nothing through

When `limits.json` cannot be read, is not the form in "limits.json", has a key or value the manager does not know, or names a reading it cannot measure: every call the limits would judge is refused until the file is fixed.

- Exit code 1. stdout says in English which file and why.
- The manager does not quietly skip the bad limit and go on with the rest.
- Calls that only read (`limit ls`, `status`, `help`) are still answered.

## Details

### limits.json

The windows:

| `"per"` | For | The window |
|---|---|---|
| `"now"` | held | This moment |
| `"call"` | per call | One call |
| `"day"` | used | One UTC day, the same day as a ledger file |
| `"run"` | used | Since the manager last started |
| `"total"` | used | Since the beginning |

- Soft and hard are two limits on the same cost: one at 80% of the amount with `warn`, one at the full amount with `refuse`.
- A manager may add keys of its own; the `impl.md` of its own spec lists them.

### Judging

- When several limits block, the explanation names the first of them in the file.
- When the file changes while calls wait, the waiting calls are judged again by the new limits.

### Blocked by a limit

For example:

```
over limit 3 (out all day): used 1000213, max 1000000, resets 2026-12-17T00:00:00Z
```

`resets` is written for the window `day` only.
