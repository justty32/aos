This file contains main of standard implementation cost and limits: readings, `limit`, `limits.json`, decisions, blocked calls, broken tables, and what a kernel chooses; details are at the end.

# limit: main

← [limit](readme.md)

Request, endpoint, exit code: see aos-spec/base/req; "Common exit codes", "Shared action words": see aos-spec/base. Below, the manager is the standard implementation component that manages a resource and judges calls by cost. R is its endpoint; D is the domain holding its limits: `R D limit …`.

## Cost is the difference of two readings

A reading is a number measured at a moment: tokens used, calls made, bytes held. Cost is a later reading minus an earlier one.

- Readings may measure anything: tokens, calls, seconds, bytes, requests for human attention.
- Each cost keeps its own unit; combine costs only through declared conversions with named inputs, and keep the raw readings.
- The measuring manager names each reading.
- Measure and enforce cost at the manager the call must pass through. Managers use only readings they can measure.

## Three kinds of readings

| Kind | What it is | Its limit says |
|---|---|---|
| used | Only grows. Examples: tokens, calls, seconds | Maximum in a time window |
| held | Current allocation, later returned. Example: concurrent outgoing calls | Maximum at once |
| per call | Known from one call before completion. Example: stdin size | Maximum per call |

## limit

Managers with limits accept `limit` under their domain:

```
R D limit ls
R D limit set <number> <max>
```

`ls` prints one limit per line in file order: its number (starting at 1), TAB, then single-line JSON.

`set` changes the `"max"` of limit `<number>` (numbered as `ls` numbers it) in `limits.json`. Every other limit and key keeps its value. Like any change to the file, it applies from the next judged call.

- Exit code 0: changed. 2: `<number>` or `<max>` is not a number, or the value is not allowed. 1: there is no such limit, or the file cannot be read or written. On a non-zero code nothing changes.
- A manager's spec may forbid some values for a reading. `set` then returns 2.

## limits.json

Store limits in `R/D/limits.json` as a JSON array, one object per limit.

```
[{"cost": "out", "who": "each", "per": "day", "max": 200000, "then": "refuse"}]
```

| Key | Value | Meaning |
|---|---|---|
| `"cost"` | A reading's name | Which cost |
| `"who"` | `"all"`, `"each"`, or one name | Everyone combined, each counted separately, or only the named one |
| `"per"` | `"now"`, `"call"`, `"day"`, `"run"`, `"total"` | Window |
| `"max"` | A number | Maximum allowed |
| `"then"` | `"wait"`, `"refuse"`, `"warn"` | Action at the limit |

- No file means no limits.
- File changes apply from the next judged call.

## Judging

The rules here are the shipped table's defaults: what our managers do today, except where a manager's own spec says otherwise (attention treats `wait` as `refuse`). Which of them a kernel may choose differently is in "What a kernel chooses".

The table judges calls one at a time. The default order is arrival order (first in, first out). It uses only limits, readings, call words, and time. It asks no model and uses no randomness: identical inputs give identical outcomes.

- Check every limit. If any limit over its `max` specifies `refuse`, block the call. Otherwise, if any specifies `wait`, wait. `warn` only logs a line.
- A held or per-call reading is over when its value including this call is over `max`; exactly `max` is allowed.
- A manager's spec may name used readings whose increase by a call is known beforehand. Those are judged including this call; exactly `max` is allowed. Every other used reading is over when its measured value is over `max`.
- The blocking action depends on the kind. Held readings allow `wait` or `refuse`. Used readings allow `refuse`, not `wait`: usage does not return until the window changes. Per-call readings allow `refuse`. Any kind allows `warn`.
- By default, block using measured numbers and increases known beforehand, not estimated future usage.

## Blocked by a limit

A limit-blocked call returns exit code 5 without doing the requested work.

- aos-spec/base leaves codes from 4 upward to domains. The standard implementation uses 5 for "blocked; sending the same call again will not help", as hook blocks already do in aos-spec/llm/kernel.
- The first stdout line names the limit, usage, and maximum in English.
- Log one line for each blocked call.

## A broken table lets nothing through

If `limits.json` is unreadable, has the wrong form per "limits.json", contains unknown keys or values, or names an unmeasurable reading, refuse all calls covered by limits until it is fixed.

- Exit code 1. Explain the file and reason in English on stdout.
- Do not silently skip invalid limits and apply the rest.
- Continue answering read-only calls (`limit ls`, `status`, `help`) and `limit set`.

## What a kernel chooses

The points below are choices of the kernel that judges, not rules for every kernel; the list is not complete. Each has a default, which is what our managers do today.

| Choice | Default, built today | Other choices, not built in the table |
|---|---|---|
| Order of judging | Arrival order; where there is `move_to`, any caller may move a waiting call | Another order |
| Whether a forecast may block | No: only measured numbers and increases known beforehand | Yes: an estimate of what the call will use may block it |
| Whether a call may run when its cost can be measured but not stopped | Yes: the table judges before the call starts and does not cut it afterwards | No; or only after someone approves it |
| What happens when a cap is reached while a call runs | The call runs to its end; the calls after it are judged with the new reading | Stop it at once; tell it to wrap up first; pause it and ask |

- Not settable yet: no key of `limits.json` selects another choice. A kernel that makes one says so in its implementation file.
- A blocking hook can already block on a forecast, or block a call whose cost cannot be stopped, in a manager that has such a hook, for example `before_call` of the llm kernel (see "Blocking with a hook" in ways).
- What can be set today without editing code is the table itself: whoever owns `R/D` writes `limits.json`, or calls `limit set` where the manager has it. `limit ls` shows what is in force.

## Details

### limit

- `set` replaces the whole file at once (a temporary file, then a rename), so a call is never judged on half a file. The file's layout may change; its values do not.
- `set` is answered on a broken table too, as long as the file is a JSON array: it can fix the broken limit. After the change it says whether the table is still broken.
- Lowering the `max` of a held reading below what is held now takes nothing back. What is held goes on; later calls follow the new `max`.

### limits.json

Time windows:

| `"per"` | For | Window |
|---|---|---|
| `"now"` | held | This moment |
| `"call"` | per call | One call |
| `"day"` | used | One UTC day, matching a ledger file |
| `"run"` | used | Since the manager last started |
| `"total"` | used | Since the beginning |

- Soft and hard limits are two entries for one cost: `warn` at 80%, `refuse` at the full amount.
- Managers may add keys, listed in their spec's `impl.md`.

### Judging

- If several limits block, name the first in file order.
- If limits change while calls wait, judge waiting calls again under the new limits.

### Blocked by a limit

For example:

```
over limit 3 (out all day): used 1000213, max 1000000, resets 2026-12-17T00:00:00Z
```

Include `resets` only for the `day` window.
