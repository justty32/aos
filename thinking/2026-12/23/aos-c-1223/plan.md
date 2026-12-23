The plan for aos-C: five small stages from one agent doing one real job in this repo to a compiler that grows and turns text into aos trees and back; design only, nothing built.

# Plan

← [README](README.md)｜the fixed interfaces, sample texts and state screens: [interfaces](interfaces.md)｜[agreed](agreed.md)

S = under half a day, M = a day or two, L = longer. Commands are proposed names inside the trial folder, not installed. Everything runs in a scratch tree (`wf/tools/scratch`), through the heavy gate, on luna or haiku. Nothing writes to the working tree, the install or the live tree: a result is a patch he or a line may take.

## Stages

**1. One agent, one real job. S for the small job, then M for the split. Can start this week.**
Proves the interfaces *claim*, *call row* and *readings* on one node.

- Subject: `proto9/tool/blueprint`. Job `parse`: pull `parse(argv)` out of the entry into a module others can import. Job `split`: get `aos_blueprint.py` clearly below the size cap, every offered name and output unchanged; the agent chooses the cut.
- He runs `./one-job parse`, later `./one-job split --runs 5 --control`, and `cat run/status`. He sees one screen: verdict, five readings, what was assumed, agent against control.
- Reuses: the CSV trial's `call_agent`, `tree.py` and Wilson table; the decider contract `trial-1`; `scratch`; `blueprint-cli.sh`, `-link.sh`, `-tree.sh`; `end-check`; Duet's `measure.py`.
- New: the outer caller that copies, runs the exam and writes the record; an `ast` tool `move_defs` (source, target, names), given to the agent and to the control alike; a few guardian checks, frozen before the first run: offered names and signatures, `parse` importable, two loads in a row with different variables (the shared-state trap), blueprints in `proto9/blueprints/example/` still load.
- Caps per run: 40 model calls, 15 minutes.
- **Stop rule.** After five runs each: if the agent is behind the control on correctness, or ahead on none of the other four readings, stop growing a Python network. Keep `move_defs` as a tool and go on with stage 2. Five runs show only large differences; a near tie counts as "not shown".

**2. Text to an aos tree, and back. M.**
Proves *target* and *both directions*. This is the first thing that is aos-C by 761 without a footnote.

- Text, in prose: the small notes team of the blueprint trial (a kernel, a lead without a model, a clerk that lists the "not done" lines of the day's READMEs). The hand-written blueprint of that trial is the control.
- He runs `./one-job team`, `./tree show`, `./tree back`; adds a node by hand; runs `./tree back` again. He sees the tree with each node's source lines, the text read back, and `+ team/dana (in the tree, not in the text; origin unknown)`.
- Exam: the tree has the same shape as the control's (parent/id, target, cwd, env names, extension changes); `decl-check` on the kernel and the agent against their specs; the text read back builds the same shape under a fresh root.
- Prose check: the same team as loose prose, as prose with key lines, and as a Python blueprint gives one tree. A child left out on purpose must be noticed.
- Reuses `aos-blueprint build` and `read` unchanged; adds an origins list and a gap list around them.
- **Stop rule.** If the harness needs more special code for this job than the blueprint it replaces, the interfaces are wrong: fix them before stage 3.

**3. From one result to a rate. M.**
Proves *decide*. Past splits are replayed from the commits before them (29 commits moved code into 97 files; take five to ten, copied without git history so the answer is not in reach), at least two never used for tuning. He sees a range, where failures and tokens cluster, and the same runs judged by two deciders with different answers.

**4. Growth behind an unchanged claim. L, in slices.**
The worst cluster of stage 3 becomes its own program or agent. Old and new run on the same cases. Adoption spends user trust through the keeper of csv-decider-1223 (starts at 0, so the first one asks him). He runs `trust grant 1`, sees old against new, and one rollback. `./tree back` on the compiler itself shows how it grew. If stage 3 shows no cluster, nothing grows, and that is a result.

**5. His sentence of 758. M.** Depends on stage 2 only, so it can come earlier.
`if agent-bob-def.instance() == NULL then …` goes in; first he gets the error he predicted (Alice's cost has no conversion to money), found by the cost type and not by a model; he adds a price file; it compiles, and Cathy starts only when both conditions held at the recorded moment.

**After that**, not planned here: chaining two translators as a regular thing, and the first starter set: these interfaces, the one do-anything agent behind them, and what grew. The network that eats loose text is this compiler with more kinds of jobs; the starter set is what someone else gets to start their own. One thing, two sides.

## Who does it: agent or program

Everything starts in the agent, except what is already a program (the exam, checks, moving named code, reading a tree, counting).

- **A step becomes a program** when a rule gives the agent's accepted result on 10 different recorded cases, refusals included, at no higher cost. The program hands back what it refuses.
- **A part becomes its own agent** when 3 of 10 different jobs fail at the same separable judgement, and the grown version is not worse on paired cases, unseen ones included.
- **Too few cases**: keep what runs; status says "too few to tell (4 of 10)".
- A person may add a tool or a child at any time; it is marked "by hand, not measured".

## Left open, with defaults

| Point | Default | Who changes it, how | Where seen | Test that another value works |
|---|---|---|---|---|
| Form of the text | prose with optional `key: value` lines | whoever writes it | call row | stage 2, three forms, one tree |
| Translator | one agent from `src/fsm-text` | caller, `--by <path>` | call row | a program in its place |
| Model | luna | caller, `--model` | call row | haiku |
| Decider | `shipped` | caller or kernel, `--decider` | status, with the reason | `cheapest` picks another winner |
| Which unknown reading holds things up | only correctness and "nothing outside touched" | caller, `--set required=…` | status | `money` turns the run into `hold` |
| Prices | none; money is unknown | whoever pays, a price file | status | the same run with a file |
| Caps | 40 calls, 15 minutes | caller | status | a cap of 0 starts nothing |
| The two thresholds above | 10, and 3 of 10 | node's owner, `--set` | status | replay with 2 of 10 |
| Look of `status`, form of the text read back | one English screen; a blueprint | reader, `--view` | first line | a prose view with the same facts |

## Not now

A grammar, a lint, a pipeline language, an installed command, a general optimiser, reverse lookup over all trees, prices built in, recovering goals and timers in `read`, a debugger or live panel (778, wanted, but not needed to prove this).

## Never touched by the compiler

Tests, specs, `install/`, other programs, the live tree, git, its own exam and prices. Claims describe and do not enforce, and all agents share one Linux account: stage 1 finds a forbidden write afterwards by comparing the copy, it cannot prevent one outside the namespace it is given.
