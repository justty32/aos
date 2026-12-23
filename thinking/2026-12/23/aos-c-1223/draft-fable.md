Fable's independent first draft (stage 2 of aos-c-1223) of a plan for aos-C, organised by interface (his l); design only, nothing built or run; sample numbers are invented.

# draft-fable

Not verified: decider code, `fsm-text`'s tools, whether blueprint has a spec page or another line is editing it.

## The five interfaces

Bin 1 is this table and no more: keys explicit, defaults written out (user.md: interfaces for AI first). Model, language, prompt and syntax stay open.

| | Interface | Fixed | Checked today by |
|---|---|---|---|
| A | Target | the spec pages the result fits, named in the text or defaulted | `decl-check` (a test tool); blueprint's check |
| B | Node claim | `takes`, `returns`, `touches`, ceiling, exam (`claim/function.md`) | nothing yet |
| C | Inside the network | one JSON in, one out; one record line per call; report `outcome, spent, assumed, refused, touched` | only the CSV trial's `calls.jsonl` |
| D | Two directions | forward leaves a header and `built.jsonl`; reverse leaves text and "not in this text"; promise: same shape | `aos-blueprint read`, `load()` |
| E | Readings, state | flat readings, unknown `null`, `at_least`; `status` rendered from records | decider contract `trial-1` |

## Q1 What aos-C is

Layers (768): Unix and aos basics; interfaces; the classes kernel, proc, agent; their dealings (cost). The language is no layer: it is text that a chain of translators turns into something fitting A (761), a way to write a tree (774). Exec targets today: an executable file, a source folder, a blueprint.

**Python subject, honestly.** A changed module is not an exec target. A program with a spec page and decl (webchat, kernel) has an A; one without (blueprint, codemap) has only module interfaces: what each module offers and to whom, the CLI, the tests. So stage 1 is aos-C one level up: the job text compiles into an agent source folder plus a caller; the module that agent rewrites is what the running program produces (774).

**Against the reading of i.** 「他」 can be the compiler itself: grown, it is an aos tree (d). So the Python subject has an aos tree too. Nothing to ask him: D works on any tree, and that one exists first.

A translator is a node behind B: one temporary proc in stage 1, later a program, agent or subtree. Chaining: each leaves its output and a record naming its input by hash; a chain is a list of records, read with `cat`.

Minimum (bin 1) sits on the header, not the text: from any text the translator writes A and B, each field marked `text`, `default` or `assumed`, or refuses naming what is missing. Default form (bin 2): Markdown prose with optional `key: value` lines. Chooser: the caller. In force: `form` in the record. Test: one job as prose and with key lines gives the same header.

## Q2 The five structures

| Structure | Exists | Missing; smallest form |
|---|---|---|
| Quantities | stat types, `null`, `at`, conversions | no command, no prices: one program, thing + type in, `{value, at}` or `missing` out |
| Include | `$ref`, decl requires, blueprint `ref()` | name to definition: a names file beside the text |
| New definition, structures | blueprint `src()`, nested `proc()` | nothing yet (bin 3) |
| Functions | `aos req`, `agent ask`, claim keys | result is text only: a wrapper giving C's report |

The pseudo-code: `instance()` filters one kernel's `ls -j` (one named kernel: bin 3). `cost<be_money>()` answers `missing` today: his error in 758, found mechanically. `system="quickly…"` reads as a task: listed under `assumed`.

Conditions read a snapshot: each value used is recorded with its `at`; the claim is "true at `at`". Test: saved `ls -j` and stat files replayed give the same branch, a second fixture the other, an unknown an error. A silent kernel is unknown, not NULL.

## Q3 Errors

Mechanical, by interface. A: target missing or not runnable, does not fit, name not in the map, conversion `missing`. B: a write outside may-write, over the ceiling, exam failed; for code also end-check, `py_compile`, import cycles. C: report malformed or absent. D: forward translations of one text disagree.

Agent or him only: what a loose word means, where to cut, names, which repair. The agent proposes, a program judges; no agent declares its own pass. Report: C's five keys. Passing by refusing is counted apart from passing by doing.

## Q4 The path

1. **S. B, C, E for one node.** Q7's job, one cheap agent, one run, in a scratch copy. Reuses the CSV caller, decider contract, `scratch`. He runs one command and cats `status`. Proves whether one agent can do a real repo job behind a stated claim.
2. **M. E as a rate; A once.** Cases are past splits replayed from the parents of their commits, some unseen; one is a decl-pinned program. Proves a range and where failures and tokens cluster.
3. **M. Growth behind B.** The worst cluster splits off behind C; my guess: the mover, a program. No worse = same cases, paired, unseen included, B unchanged; adoption priced in trust.
4. **S. D** on the compiler's own grown tree (Q9).
5. **M. A as an aos tree:** his 758 sentence to a blueprint, same B, C, E.

Not yet: a grammar, a lint, an installed command, growth without a measured reason, writes to the working tree.

Agent or program: all starts in the agent; a step becomes a program when over the recorded cases its result equals a rule's. Both sit behind C; the program hands back what it refuses (774 allows both).

Starter set and loose-text network are one thing from two sides: the interfaces with one do-anything source behind them, and what grows there.

## Q5 The five readings

| Reading | Stage 1, unit |
|---|---|
| His review | bytes of the review page; asks; seconds to his answer |
| Money | ledger tokens × one price file, USD (no price row today: `null`) |
| Time | wall, agent, exam seconds |
| Clean | end-check findings, % of cap, cycles, new re-exports |
| Correct | exam checks passed/total; over runs a range |

Unknown is `null`, never zero; not-judged differs from failed.

Review page, one screen: the interfaces stated, verdict, readings, `assumed`, and "41 of 41 function bodies identical; 9 lines not moved, shown". Questions are tick boxes. Only a reviewer judges whether a grouping is one job.

Exam guard: tests are outside may-write; the caller runs them from an untouched copy. Default decider (bin 2): usable only when the exam passed and nothing outside was touched; `new` only when paired correctness is not lower and no known reading is worse; a needed `null` gives `ask`; failure gives `hold`. Chooser: caller or kernel, `--decider <program>`. In force: in the record. Test: csv-decider's other three deciders.

## Q6 What would make this fail

Too few cases for a rate (75% against 90% needs about 100 runs each). Tests pin behaviour, not structure, and patch module attributes, so a moved function can pass wrongly. Growth on 7/8 against 6/8 is luck.

**Strongest.** The Python subject exercises B, C, E but hardly A or D. Its honest end state is one conventional tool plus one small judgement call; a network would grow because the plan says grow. What would change my mind: stage 2 clusters in steps no program can do; stage 5 passes with B, C, E unchanged; his minutes plus USD per accepted split fall below the hand figure.

## Q7 The first subject

"Reshape a program behind its stated interfaces", first job a split near the cap: 29 commits, 97 files so far, 7 files above 80% now; the move is mechanical, the cut is judgement, exact-output tests exist. Not renames (a script is better), argv handling (changes behaviour, refused 12-21) or spec to check (nothing judges a generated check).

Source text, prose with key lines (`impl/main.md` already asks for such a plan):

```text
Program: proto9/tool/blueprint (entry aos-blueprint).
Job: aos_blueprint.py is at 89% of the size cap. Split it.
Offers, to blueprint files: blueprint, proc, src, ref, var.
Offers, to siblings and tests: load, walk, expand, root_of, the classes.
Keep: each reachable as aos_blueprint.<name>, same arguments;
  aos-blueprint's output and exit codes.
Files after: aos_blueprint.py (the words and their checks),
  aos_blueprint_load.py (loads one file), aos_blueprint_path.py.
Exam: blueprint-cli.sh, blueprint-link.sh, py_compile, end-check.
May write: tool/blueprint/*.py, README.md, docs/. Nothing else.
Ceiling: 40 model calls, 15 minutes.
```

Emits a patch, the record, the review page. Equal: exam on old and new; a probe of every offered name and signature; `--help` and `show` byte-equal. Never: tests, spec, other programs, install, live tree, git, working tree.

A stdlib `ast` mover (about 200 lines) moves better than any agent; the agent is for the cut, names, `__file__`, patched attributes.

## Q8 State in text

`cat run/status`, before:

```text
job    split aos_blueprint.py; text job.md, 13 lines; not started
tree   1 node: worker (agent, luna); grown: never
claim  keeps offered names + CLI; cap 40 calls
assumed 1: aos_blueprint_path.py gets expand, unexpand, root_of
```

During: `state  running 4 min; 12 of 40 calls, 81k/2k tokens, money unknown`. After:

```text
state  done 9 min; usable (decider shipped); nothing outside touched
exam   cli 28/28, link ok, compile ok
clean  aos_blueprint.py 89% -> 52% of cap; cycles 0 -> 0
spent  23 calls, 164k/5k tokens, money unknown
sure   1 run: says nothing about a rate
```

Output tree today: `aos-top`, `kernel ls -j`, proc folders, `aos-blueprint read`. Missing: node to source lines, spend per tree, difference from the last build. The link is D's `built.jsonl`: one line per thing made (node or file, text, lines, record). Format (bin 1): that and C's records. Presentation (bin 2): `status`; default one English screen; chooser the reader, `--view <program>`; test: a second view from the same records.

So: Python first, a tree-output subject also (stage 5).

## Q9 Tree back to text

Promised: the text read back builds a tree of the same shape (ids, nesting, targets, cwd, env names, ext) with the same claims. Not promised: equal words. No place in the text: history, mail, running state, readings, env values, pids; the reverse side lists them. `read` stops before `ref`, `src()` changes, goals, timers, `kernel add` procs.

A grown tree comes back as the last text plus a change list from `built.jsonl`: "worker has a child mover (program) since run 14; claim unchanged".

The reverse translator is a program for the shape; a model may not guess facts. An agent only turns shape into prose, judged by translating it forward and comparing two `load()` results (trees, not texts): no kernel, one model call. If k forward translations disagree, the text does not determine a tree: an error.

Stage 1 proves the code-side trip by programs: text → code → `codemap` plus an import probe → files and offered names equal the text's.

For him: only the name of the command he runs.
