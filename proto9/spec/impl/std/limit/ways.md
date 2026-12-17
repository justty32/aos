This file covers the branch "Ways" of cost and limits: advice, not rules, on limit tables, hooks, cost interfaces, declared costs, measurement, running things, predictable decisions, and stacked levels.

# limit: ways

← [limit](readme.md)

Reading, cost, the three kinds of readings, the manager, `limit`, `limits.json`: see main. hook, blocking hooks, "A hook cannot be called": see aos-spec/proc/hook; kernel, `exec`, `start`, `wake`, `sleep`, `sleeping`: see aos-spec/proc/kernel; namespace, `mem`, `cpu`: see aos-spec/proc/ns. `.cost`, "The cost table", "One cost", "A .cost program", "A declared cost is a claim": see aos-spec/base. Everything here is advice; the standard implementation does not do all of it.

## Three ways

| Way | What it is | Fits |
|---|---|---|
| A limit table | Limits in a file, applied predictably by the manager, as described in main | Costs the manager measures itself |
| A hook | A blocking hook reads numbers and decides | Rules a table cannot express |
| A cost interface | Objects report readings; programs can supply readings | Costs the manager cannot measure itself |

These can be combined. An implementation may also have no limits.

## Blocking with a hook

A blocking hook on a `before_` event reads numbers (from `llm tokens`, for example) and allows or blocks the call.

An uncallable hook lets the call through (aos-spec/proc/hook). A hook therefore cannot guarantee a limit; a limit table can.

## A cost interface

An object can report readings by answering `readings` with one JSON line on stdout: keys name readings; values give numbers so far.

```
{"calls": 12, "in": 48000, "out": 3100}
```

- Cost between two moments is the difference between two answers. Subtract numeric readings; a nonnumeric reading defines how to compare two values.
- Reported readings are unverified. A manager needing a reliable number measures it itself.
- A program can supply a reading: run it without words, taking one number from stdout's last line. This covers costs that pass through no manager (reading time for text, the share of an account's quota used).

## Using a declared cost

An object may declare call costs in `.cost`. A manager can read them before a call. Declarations are claims: use them alongside measured numbers, never instead.

| Use | How |
|---|---|
| Show it | `limit check` prints declared cost beside the amount remaining |
| A per-call reading | Like stdin size, a declared number is known before the call. A limit can block calls too large by their own claim |
| Compare afterwards | Log one line when measured and declared costs differ greatly |

- The ledger records only measurements. Do not count declarations as used or let low claims loosen measurement-based limits.
- A manager reads only tables. A `.cost` program would run someone else's code as the manager, and could give different answers at different moments.
- Use high from `[low, high]`. `null` and omitted kinds give no number.
- A limit on declarations states what happens when a call declares no number.

## Where each cost is measured

| Cost | Measured by | Why there |
|---|---|---|
| Tokens, calls, concurrent calls | The llm kernel | Every call passes through it |
| Human attention | The layer in front of the human: an llm kernel, or an extension of the node the human sits behind (aos-spec/agent/attention) | Asking a human is also a call |
| Concurrent procs, startup counts, runtime, instance space | The kernel | It starts and stops procs |
| Memory, CPU | The system, through a namespace | A strict limit cannot wait for polling |
| Activity hidden from everyone else | The object itself, reported | Nobody else can see it |

## Limits on running things

A proc passes through a kernel only at start or stop. While it runs, the kernel must poll.

- Before `exec`, `start`, and `wake`, an exceeded limit prevents startup and returns 5.
- While procs run, poll at a fixed interval. Put a proc exceeding a used limit to sleep (`sleep`, state `sleeping`) and retain the reason for `ls -j`. A proc can go over a limit by at most what it uses in one interval.
- Do not wake it automatically when the window changes; someone must call `wake`. Nothing starts unexpectedly.

## Rules for judging

Keep decisions predictable and visible.

- Use only limits, readings, call words, and time as inputs.
- Anyone, including an agent, may write a rule. Once written, it is fixed: ask no model during decisions.
- Block using measurements. Record estimates only. State the maximum possible overshoot.
- Use fixed window boundaries so anyone can tell when a limit resets. Sliding windows give different answers at each moment.
- Do not silently change the request. Use cheaper substitutes only where explicitly configured.
- For every blocked call, name the limit and give both numbers.
- Allow inspection before calling: `limit status` shows limits and usage; `limit check` predicts a call's outcome without making it.

## Stacked levels

Managers can be stacked, one before another.

- Each counts only what passes through it. A call must satisfy every level's limits.
- Return an upper level's block with its exit code unchanged.
- Caller-supplied names are unverified. To enforce a unit's limit, give it its own manager and use a namespace to prevent it reaching the upper manager.
- A kernel sees a child kernel as one proc. To count everything below it, obtain the child kernel's readings or enforce limits through the system.
