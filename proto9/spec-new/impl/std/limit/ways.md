This file is the branch "Ways" of cost and limits: advice for any implementation, not rules; three ways to judge by cost (a limit table, a hook, a cost interface), using a declared cost, where each cost is measured, limits on running things, rules that keep judging predictable and visible, and stacked levels.

# limit: ways

← [limit](readme.md)

Reading, cost, the three kinds of readings, the manager, `limit`, `limits.json`: see main. hook, blocking hooks, "A hook cannot be called": see aos-spec/base/hook; kernel, `exec`, `start`, `wake`, `sleep`, `sleeping`: see aos-spec/proc/kernel; namespace, `mem`, `cpu`: see aos-spec/proc/ns. `.cost`, "The cost table", "One cost", "A .cost program", "A declared cost is a claim": see aos-spec/base. Everything in this file is advice. The standard implementation does not do all of it.

## Three ways

| Way | What it is | Fits |
|---|---|---|
| A limit table | Limits written as rows in a file; the manager judges by them in a fixed way. This is what main describes | Costs the manager measures itself |
| A hook | A blocking hook reads the numbers and decides | A rule a table cannot say |
| A cost interface | Objects report their own readings; programs can be attached as readings | Costs the manager cannot measure itself |

They can be mixed. An implementation may also have no limits at all.

## Blocking with a hook

A blocking hook on a `before_` event reads the numbers itself (from `llm tokens`, for example) and blocks or lets through.

A hook that cannot be called lets the call through (aos-spec/base/hook). So a hook is not a limit that always holds; a limit table is.

## A cost interface

An object can report its own readings: it answers `readings` with one line of JSON on stdout, each key the name of a reading, each value the number so far.

```
{"calls": 12, "in": 48000, "out": 3100}
```

- The cost between two moments is the difference of two answers. Numbers are subtracted; a reading that is not a number says how two of them differ.
- Reported readings are not verified. A manager that needs a number it can rely on measures it itself.
- A program can be attached as a reading: run without words, the last line of its stdout is one number. Costs nothing passes through (how long a text takes to read, the share of an account's quota used) come in this way.

## Using a declared cost

An object may declare what a call to it costs, in its `.cost`. A manager can read that before the call. It is a claim, so it is used beside the measured numbers, never in their place.

| Use | How |
|---|---|
| Show it | `limit check` prints what the call declares next to how much is left |
| A per-call reading | A declared number is known before the call, like the size of stdin. A limit on it blocks a call that is too big by its own claim |
| Compare afterwards | When what was measured is far from what was declared, one line goes in the log |

- The ledger holds only what was measured. A declared number is not counted as used, and a low claim does not loosen a limit on measured numbers.
- A manager reads tables only. Running a `.cost` program would run someone else's program as the manager, and its answer can differ from one moment to the next.
- From `[low, high]` the manager takes high. `null`, and a kind that is not written, give no number.
- A limit on a declared number says what happens to a call that declares none.

## Where each cost is measured

| Cost | Measured by | Why there |
|---|---|---|
| Tokens, calls, calls sent at once | The llm kernel | Every call passes through it |
| A human's attention | An llm kernel in front of the human | Asking a human is a call too |
| Procs running at once, times started, how long one has run, space its instance holds | The kernel | It starts and stops them |
| Memory, CPU | The system, through a namespace | A limit that must never be passed cannot wait for someone to look |
| What an object does out of everyone's sight | The object itself, reported | No one else can see it |

## Limits on running things

A kernel is passed through only when a proc starts or stops. While a proc runs, the kernel has to look.

- Before `exec`, `start`, and `wake`: over a limit, nothing is started, and the call returns 5.
- While procs run: look at a fixed interval. A proc over a used limit is put to sleep (`sleep`, state `sleeping`), and the reason is kept where `ls -j` can show it. A proc can pass a limit by at most one interval.
- A proc put to sleep by a limit is not woken when the window changes; someone calls `wake`. Nothing starts that no one expected.

## Rules for judging

These keep the outcome the same every time, and visible.

- Take as inputs only the limits, the readings, the words of the call, and the time.
- A rule may be written by anyone, an agent included. Once written it is a fixed rule: no model is asked while judging.
- Block by numbers already measured. Use estimates only to record. Say by how much a limit can be passed at most.
- Use windows with fixed edges, so anyone can tell when a limit starts over. A sliding window gives a different answer every moment.
- Do not quietly change what the caller asked for. A cheaper stand-in is used only where whoever set things up wrote it down.
- Every time a call is not let through, say which limit and the two numbers.
- Let people look before they call: `limit status` prints each limit with how much is used; `limit check` tells what would happen to a call now, without making it.

## Stacked levels

Managers can be stacked: one in front of another.

- Each level counts only what passes through it. A call must pass the limits of every level.
- A block from an upper level comes back down with its exit code unchanged.
- A name the caller gives itself is not verified. To hold a unit to a limit, give it a manager of its own, and use a namespace to keep the upper one out of its reach.
- A kernel sees a kernel under it as one proc. To count everything under it, the one below reports its readings, or the system enforces the limit.
