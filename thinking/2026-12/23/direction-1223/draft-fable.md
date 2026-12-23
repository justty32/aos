Fable's independent first draft (stage 2) on his 12-23 direction: answers to Q1-Q5; thinking, not a plan.

# draft-fable

← [README](README.md)｜[pack](pack.md)

Main point: every element needs one missing object, **a call with a record** (caller, tree, standard, spend, how it ended). Caps, measuring, debugger and panel are views of it.

## Q1. The direction

1. Everything so far prepares aos-C: a way to develop, not a fixed syntax.
2. Ordinary Python or C keeps the sequence; special functions run an agent from a source to its end, ask a running one, or wait for the user.
3. These spend what Linux cannot see: tokens, uncertainty, his attention. Kernel and cost manage that.
4. All go through aos layer one; a Python library on top reads costs the same way.
5. A cost is anything that fits the interface (coupling, cleanliness, his time).
6. Control: look before the call and do not open what cannot be afforded; cap it while it runs.
7. Measure: write loosely, run, read the spend during and in total, and the effect per unit of time, money or attention.
8. Develop from one do-anything agent: measure it on the task, then improve success rate, uncertainty, consumption, understandability. First aids: attention, tokens, success rate.
9. That is meta programming: the node grows children (tools, agents, a hand-written sequence); the tree is the program, expanded like a Lisp expression.
10. To build: cost definitions, object behaviour as a starter set others extend, an agent network turning loose text into an aos program, a debugger, a cost panel.

Where I read him differently:
- **"Look before" (771) is admission, not prediction.** His analogy is a syscall refused because the resource cannot be granted. The pack's conflict 1 (`limit/main.md` forbids estimates) goes away if the caller states a budget and the kernel grants it out of what measurably remains (Q5-1).
- **"看整個函數結束的狀態" (771)**: the function returns an end state, not only text; with 502 and 722 (cost and effect are state differences) that means outcome and spend.
- **The template (776-777) is behaviour, not source folders**: a working tree with kernel, limits, measuring and an optimiser; nearer `blueprints/example/team.py` than `src/`.
- Words: 生成助力 may be 「升成功率」那些優化者; 訓動 may be 驅動.

## Q2. Elements

| Element | Exists | Missing | Wrong-shaped |
|---|---|---|---|
| Agent as function | `S agent ask`, `X agent ask` | public Python library; result with spend | one-shot is in-process: no proc, no kernel, usage dropped |
| User as function | `attention ask`, queue, `meweb` | a blocking call with timeout and default | |
| Check before | claim `cost.start`, `cost.run` | a reader of claims; a budget per call | limits are per caller name and window |
| Cap during | `limits.json` wait, refuse (exit 5), warn | a cap on one call or tree; a "capped" outcome | attention rows only `warn` |
| Measure cost | llm ledger (`from`), `agent tokens`, `readings` | grouping by call and by tree | |
| Measure effect | nothing | standard, judge, repeated runs, ranges (rf-plan S5, S6) | |
| Optimise loop | goal, hooks, tools added live | compare two versions under one standard | |
| Node to tree | agent as kernel, `aos-fork`, `aos-blueprint` | "replace this node by a subtree, keep its interface" | |
| Starter set | `src/*`, `blueprints/example/` | kernel, limits, measurer, optimiser as one set | |
| Loose text to program | nothing | all; it needs a target, so the starter set is first | |
| Debugger | history, logs, `before_tool`, `before_llm` | stop, step, inspect, map live node to source | |
| Panel | `aos-top` (prints once) | refresh, money, per-tree sums, remaining budget | |

## Q3. Smallest thing this week

He writes `csv_task.py`:

```python
from aos import agent, measure
clean = agent('$AOS_HOME/src/fsm-text')     # the do-anything function
def ok(case, r):                            # his standard: a checker
    return open(case/'out.csv').read() == open(case/'want.csv').read()
measure(clean, 'Remove duplicate rows of in.csv into out.csv',
        cases='cases/', check=ok, runs=5, cap={'out': 20000, 'sec': 120})
```

He types `python3 csv_task.py` and sees:

```
clean = src/fsm-text   standard: ok@3f2a   3 cases x 5 runs
case     pass  in/out median (max)      sec  money  asked you
dupes    5/5   4.1k/0.6k (5.0k/0.9k)    11   $0.02  0
quoted   2/5   4.3k/0.7k (6.2k/1.4k)    14   $0.03  0
big      0/5   capped: out 20000 x3, 120 s x2
total    7/15  47% (95%: 21-73%)   $0.41 spent measuring
```

Each run gets a scratch copy of its case folder (`fsm-text` has `read_file`, `write_file`). Cost columns can come from the llm ledger; whether a one-shot can name itself there (`from`) I did not check. He changes one thing (tool, prompt, model), reruns, sees the difference from the last table: the loop of 773.

Three steps after:
1. **Budget**: the call becomes a proc under a kernel; `clean(..., budget=...)` is refused before start (exit 5) if the kernel cannot grant it, and ends "capped" when spent.
2. **Grow**: swap `clean` for a blueprint (kernel, splitter, worker) or a hand-written sequence of two agents; same standard and table, costs summed over the tree like a profiler (self, total).
3. **The user**: `ask_user(...)` through `attention ask` with timeout and default fills "asked you" and seconds waited; `aos-top` in a refresh loop is the first panel.

## Q4. Edge cases

- **Who judges.** Success exists only against a standard (427); the call names none for the CSV task. Checker program (free), agent judge (12-22 ruling 3), him (attention). A judge has its own cost and error. Each measurement names its standard; when that changes, old numbers do not compare.
- **How many runs.** 5 of 5 shows only "above about 55%"; telling 80% from 90% takes about 200 runs each. Show ranges, never a bare percentage. More cases beat more runs. Record model and date: providers change silently.
- **Attention units.** Count of asks, seconds from shown to answered; no money rate until he sets one.
- **Cost of measuring.** Cases x runs x cost; it can eat the day cap. What `touches` real files or mail is repeatable only if `traits.idempotent` or on a scratch copy.
- **Nested tree.** The ledger groups by caller name, not by call: a call id must pass down. Stacked kernels (724) may count twice. Tokens of two models add only as money. When the tree budget ends, a child in mid-call is refused.
- **Unknown estimate.** A first run has none. Allow it only under an explicit cap; the measured upper range becomes its claim.
- **Cap on a half-done task.** Money spent, files half-written. Needs a "capped" outcome, a note of what was touched, and a choice: keep the agent to resume, or end it.
- **User as function.** Absent: timeout and default. Slow: what the waiting agent holds. Wrong: he is the standard yet may answer differently twice. He cannot be capped mid-answer.

## Q5. Only he can rule

1. **What "look before" means.** (a) Caller states a budget, kernel grants or refuses from measured remainders: fits the limit spec, needs no estimate. (b) Kernel predicts from claims and history: needs S5-S7; bad guesses refuse good calls. (c) a as the rule, b as a warning. **Recommend c, a first.**
2. **Who judges the first trials.** (a) A checker program: checkable tasks only, no attention. (b) Agent judge sampled against him. (c) Him. **Recommend a now, b next.**
3. **Is a one-shot call a proc under the caller's kernel?** (a) Yes: visible, capped, slower, folders to clean. (b) In-process: fast, invisible, uncapped. **Recommend a.**
4. **When a node grows, which is the truth?** (a) Text (source, blueprint): versions compare cleanly. (b) The live tree, read back with `aos-blueprint read`. **Recommend a; live growth is read back before measuring.**
5. **The "two final things" and their order.** Starter set and loose-text network? Then starter first (the network needs a target), network first, or together. **Recommend starter first.**
6. **Budget for measuring.** (a) A separate account with its own cap, 5 runs by default. (b) The same account as real work. **Recommend a.**
