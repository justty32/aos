The plan for aos-C: five small stages from one agent doing one real job in this repo to a compiler that grows and turns text into aos trees and back; design only, nothing built.

# Plan

← [README](README.md)｜the fixed interfaces: [interfaces](interfaces.md)｜source texts and screens: [samples](samples.md)｜[agreed](agreed.md)

S = under half a day, M = a day or two, L = longer. Commands are proposed names inside the trial folder, not installed. Everything runs in a scratch tree (`wf/tools/scratch`), behind the queue for heavy work, on luna or haiku. A result is a patch; nothing writes to the working tree, the install or the live tree.

## Stages

**1. One agent, one real job. M: about a day for the caller and the small job, another for the split. Can start this week.**
Proves the interfaces *claim*, *call row* and *readings* on one node.

- Subject: `proto9/tool/blueprint`. Job `parse`: pull `parse(argv)` out of the entry into a module others can import. Job `split`: get `aos_blueprint.py` to 70% of the size cap or less, every offered name and output unchanged; the agent chooses the cut.
- He runs `./one-job parse`, later `./one-job split --runs 5 --control`, and `cat run/status`. He sees one screen: verdict, five readings, what was assumed, agent against control.
- Reuses: from `csv-trial-1223/`: `agentcall.py`, `tree.py`, the range in `table.py`; the decider contract `trial-1`; `scratch`; `proto9/test/base/blueprint-{cli,link,tree}.sh`; `end-check`.
- New: the outer caller, which copies, runs the exam and writes the record; two small tools for the agent ([interfaces](interfaces.md), end).
- Exam: the candidate's files are put into a fresh copy of the repo and that copy's own tests are run (blueprint is not installed; the tests run the folder beside them). Plus guardian checks frozen before the first run: offered names and signatures; the entry uses the new `parse` and keeps no copy; the size bound, so that doing nothing fails; two loads in a row with different variables; the example blueprints still load. First, one broken candidate and one untouched one must fail.
- Control, once, since it always gives the same result: whoever leads the line (not the user) reads the file and picks the cut before seeing any agent result, then `move_defs` moves it. Its time and tokens count.
- Caps per run: 40 model calls, 15 minutes.
- **Stop rule**, on five runs of `split`: stop growing a Python network if three or fewer pass, or if the passing ones beat the control on none of total time, money or tokens, review time, clean. Four or five of five says only "not clearly bad" (4/5 is 38-96%). If it stops: `move_defs` stays as a tool, stage 2 goes on, and stages 3 and 4 use tree jobs instead.

**2. Text to an aos tree, and back. M.**
Proves *target* and *both directions*. The first thing that is aos-C by 761 without a footnote.

- Text, in prose: the small notes team of the blueprint trial (a kernel, a lead without a model, a clerk that lists the "not done" lines of the day's READMEs), with a small names file beside it. The hand-written blueprint of that trial is the control; copy it out of scratch first.
- He runs `./one-job team`, `./tree show`, `./tree back`; adds a node by hand (`kernel exec`); runs `./tree back` again. He sees the tree with each node's source lines, the text read back, and `+ notes/dana (in the tree, not in the text; origin unknown)`.
- Exam: the tree has the same shape as the control's (parent/id, target, cwd, env names, extension changes); `decl-check` on the kernel and the agent against their specs; the letter reached the clerk once, and it answered (about 7 model calls); the text read back builds the same shape under a fresh root. `read` does not give the letter back: it must appear in the gap list.
- Prose check: the same team as loose prose, as prose with key lines, and as a Python blueprint gives one tree. A child left out on purpose is noticed.
- Reuses `aos-blueprint build` and `read` unchanged; adds an origins list and a gap list around them.
- **Stop rule.** If the harness needs more special code for this job than the blueprint it replaces, the interfaces are wrong: fix them before stage 3.

**3. From one result to a rate. M.**
Proves *decide*. Past splits are replayed from the commits before them (five to ten of the 29 whose old tests still run, copied without git history: the answer is in it), at least two never used for tuning. He sees a range, where failures cluster, and two deciders judging the same runs.

**4. Growth behind an unchanged claim. L, in slices.**
The worst cluster of stage 3 becomes its own program or agent. Old and new run on the same cases. Adoption spends user trust through the keeper of csv-decider-1223 (starts at 0, so the first one asks him; its price list needs one more key, `children`). He runs `trust grant 1`, sees old against new, and one rollback. `./tree back` on the compiler itself shows how it grew. No cluster, no growth: that is a result too.

**5. His sentence of 758. M.** Depends on stage 2 only, so it can come earlier.
`if agent-bob-def.instance() == NULL then …` goes in; first he gets the error he predicted (Alice's cost has no conversion to money), found by the cost type and not by a model; he adds a price file; it compiles, and Cathy starts only when both conditions held at the recorded moment.

**After that**, not planned here: chained translators, and the first starter set: these interfaces, the one agent behind them, and what grew. The network that eats loose text is this compiler with more kinds of jobs; the starter set is what others get to start their own. One thing, two sides.

## Who does it: agent or program

Everything starts in the agent, except what is already a program (the exam, checks, moving named code, reading a tree, counting).

- **A step becomes a program** when a rule gives the agent's accepted result on 10 different recorded cases, refusals included, at no higher cost.
- **A part becomes its own agent** when 3 of 10 different jobs fail at the same separable judgement, and the grown version is not worse on paired cases, unseen ones included.
- **Too few cases**: keep what runs; status says "too few to tell (4 of 10)".
- A person may add a tool or child any time, marked "by hand, not measured".

## Left open, with defaults

| Point | Default | Who changes it, how | Where seen | Test that another value works |
|---|---|---|---|---|
| Form of the text | prose with optional `key: value` lines | whoever writes it | call row | stage 2, three forms, one tree |
| Translator | one agent from `src/fsm-text` | caller, `--by <path>` | call row | a program in its place |
| Model | luna | caller, `--model` | call row | haiku |
| Decider | `shipped` | caller or kernel, `--decider` | status, with the reason | `cheapest`, on the same runs |
| Which unknown reading holds things up | only correctness and "nothing outside touched" | caller, `--set required=…` | status | `usd` makes `result` answer `no`, with the reason |
| Prices | none; money is unknown | whoever pays, `--set prices=<file>` | status | the same run with a file |
| Caps | 40 calls, 15 minutes | caller, `--cap` | status | a cap of 0 starts nothing |
| The two thresholds above | 10, and 3 of 10 | node's owner, `--set` | status | replay with 2 of 10 |
| Look of `status` | one English screen (program output is English; the review page is in his language) | reader, `--view` | first line | a second view, same facts |
| Form of the text read back | a blueprint | reader, `--as prose` | first line | the prose builds the same tree |

## Not now

A grammar, a lint, a pipeline language, an installed command, a general optimiser, reverse lookup over all trees, prices built in, recovering goals and timers in `read`, refusing a call by a forecast of its cost (771; until stage 5 only caps are looked at beforehand), a debugger or live panel (778, wanted, but not needed to prove this).

## Never touched by the compiler

Tests, specs, `install/`, other programs, the live tree, git, its own exam and prices. Claims describe, they do not enforce: stage 1 finds a forbidden write afterwards, by comparing the copy.
