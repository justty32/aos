The few interfaces the aos-C plan fixes, in their smallest form, with sample source texts, the five readings and what `cat` shows before, during and after a run; samples are invented, nothing was run.

# Interfaces

← [plan](plan.md)｜[agreed](agreed.md)

Fixed (bin 1) is only what two sides must read the same way. Everything else here is a sample or a default.

## 1. What any text must make determinable

Not a syntax. From the text, plus what the caller supplies, the translator must be able to write the claim below; each entry says where it came from: `text`, `default` or `assumed`. If something needed is missing it refuses and names it.

- what is wanted and which aos specs the result has to fit
- the names used, and what they point to
- what may be written, and what may be spent (the caller may only tighten this)
- how one can tell it worked

## 2. Claim: the outside of a node

`claim.json`, words from `spec/claim/function.md`. It stays the same while the inside grows.

```json
{"takes": {"schema": {"type": "string"}},
 "returns": {"fits": ["aos-spec/base/cmd"]},
 "touches": {"read": ["tool/blueprint/"], "write": ["tool/blueprint/"]},
 "limits": {"model_calls": 40, "seconds": 900},
 "exam": ["blueprint-cli.sh", "blueprint-link.sh", "guardian"]}
```

`limits` and `exam` are new words. What the result must fit is judged by `decl-check` where a spec has decl files, by the exam otherwise.

## 3. Call row: what every translator reports

One line in `calls.jsonl` per call, failed and refused ones too. Base: the CSV trial's record. A run is the row without a parent; a chain is rows whose input is another row's output (by hash).

```json
{"id": "17.2", "parent": "17", "by": "worker@1", "at": "2026-12-28T09:12:03Z",
 "input": ["job.md#a1b2"], "output": ["aos_blueprint_args.py#c3d4"],
 "outcome": "done", "assumed": ["module name taken from the text"], "refused": null,
 "touched": ["aos-blueprint", "aos_blueprint_args.py"],
 "spent": {"calls": 9, "tokens_in": 41200, "tokens_out": 2100, "usd": null, "seconds": 68, "asks": 0},
 "origins": [{"thing": "aos_blueprint_args.py:parse", "text": "job.md#a1b2", "lines": "2-6"}],
 "gaps": []}
```

`outcome`: `done`, `refused`, `failed`, `stopped`. Refusing rightly is counted apart from doing. `thing` is a file plus a top-level name, or a node path in a tree; never output line numbers, they go stale. `gaps` is what a reverse call could not read.

## 4. Decide

Contract `trial-1` of csv-decider-1223, unchanged: any program, one JSON in, one out, `null` for unknown, failure means `hold`.

## 5. Back from a tree

`read(root)` gives text, the nodes seen, and gaps, even on exit 0. **Promise:** building that text under a fresh root gives the same parent/id, target, cwd, env names and extension changes. **Not promised:** the same words, intent or behaviour. **Never in the text, always listed:** history, mail, goals in progress, running state, readings, env values, trust. Today's `aos-blueprint read` covers the promised fields; it does not give back `ref`, `src()` recipes, timers or a changed llm line, and it leaves out procs added by hand with `kernel add` (a comment says so).

## The five readings in stage 1

| His words | Measured as | Unknown |
|---|---|---|
| 「使用者要review」 | seconds from page shown to his tick; characters, unfamiliar terms, ticks on the page | not looked at yet: `null` |
| 「AI的金錢消耗」 | tokens from the ledger, failed calls too; USD with a price file | no price file: `null`, tokens still shown |
| 「運作時間」 | seconds in all; agent, exam and waiting apart | cut off: a lower bound |
| 「code clean」 | end-check findings; largest file as % of the cap; import cycles; module pairs and names (`code.coupling`); new re-exports | whether a file is one job and its name is right: only a reader |
| 「正確率」 | runs passed of runs done, with the 95% range; checks inside a run apart | exam did not run: `null`, not failed |

The shipped decider: unusable if the exam failed or anything outside was touched. `new` only if correctness is not lower, something is better and nothing known is worse. Otherwise `old`, or `ask` when they pull apart.

**The page he reviews**, one screen: what was asked, the verdict, the readings, what was assumed, then only what is not a plain move: "41 of 41 functions unchanged; 9 other lines, shown". Unfamiliar words get a clause. Answers are ticks.

## Two source texts

Stage 1, `parse.md`:

```text
Program: proto9/tool/blueprint. Its entry is aos-blueprint.
Other code should be able to use the entry's argument reader.
Offer it as parse(argv) in a module aos_blueprint_args.
It takes the words after the program name. It returns
  action, blueprint path or None, root, source folder or None, variables.
Bad input raises ValueError with today's words.
It starts nothing and reads no environment.
Keep the command's help, output and exit codes.
A blueprint file and load() keep seeing one state.
Update the list of files in docs/.
Tell me anything you could not keep.
```

Stage 2, `team.md`:

```text
A small team under one kernel called notes.
lead has no model; it asks and collects.
clerk is a cheap text agent. lead writes to it once:
list every line in today's READMEs that says something was not done.
```

## State in text

The compiler, `cat run/status`. Before:

```text
17  ready    split aos_blueprint.py (job.md, 11 lines)
who     1 agent: worker (luna); not grown
may     write tool/blueprint only; 40 calls, 15 min
assumed nothing yet
```

During:

```text
17  running  4 min; worker is moving 6 names
spent   12 of 40 calls, 81k tokens in, 2k out, money unknown (no price file)
```

After:

```text
17  done     9 min; usable (decider: shipped)
exam    passed; 1 run, too few for a rate
clean   largest file 89% -> 52% of the cap; import cycles 0 -> 0
spent   23 calls, 164k tokens in, 5k out, money unknown
assumed 1: load() stays beside var(), they share state
review  run/review.md, one screen; not looked at yet
```

The tree it compiled, `./tree show`:

```text
notes          running  team.md 1    kernel
notes/lead     running  team.md 2    no model
notes/clerk    running  team.md 3-4  7 calls, 55k tokens
since the last build: nothing changed
not in the text: mail, history, env values
```

Both are drawn from the rows, `kernel ls -j` and the ledger; the rows are the format, these screens are one view.

## His sentence of 758, piece by piece

| Piece | Smallest form |
|---|---|
| `agent-bob-def` | a names file beside the text: name to source folder |
| `.instance() == NULL` | no entry in one named kernel's `ls -j` started from that source; a kernel that does not answer is unknown, not NULL |
| `.cost<be_money>() > 100 USD` | the declared estimate or reading, converted by the cost type; no price: an error, never zero |
| `kernel-local-llm.req.exec` | `aos req <kernel> kernel exec`; an llm kernel cannot start agents: refused with that reason |
| `system="quickly do something"` | kept as Cathy's system text; `assumed` says it reads like a task |
| the two `if`s | read once, saved with the time of each value; the claim is "true then", not "true at the start". Test: replaying the saved values gives the same branch; changing Bob and reading again gives the other |

The five structures are conveniences: quantities from the cost types, include from the names file, new definitions and structures from blueprint's `src()` and `proc()`, functions from the claim. A text that uses none of them is still fine.
