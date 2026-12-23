Sample source texts for stages 1 and 2 of the aos-C plan, what `cat` shows before, during and after a run, and his sentence of 758 piece by piece; all samples are invented.

# Samples

← [plan](plan.md)｜[interfaces](interfaces.md)

## Source texts

Stage 1, `parse.md`:

```text
Program: proto9/tool/blueprint. Its entry is aos-blueprint.
Other code should be able to use the entry's argument reader.
Offer it as parse(argv) in a module aos_blueprint_args.
It takes the words after the program name. It returns
  action, blueprint path or None, root, source folder or None, variables.
Bad input raises ValueError with today's words.
It starts nothing and reads no environment.
The command itself uses that module; no second copy stays.
Keep the command's help, output and exit codes.
A blueprint file and load() keep seeing one state.
Update the list of files in proto9/tool/blueprint/docs/.
Tell me anything you could not keep.
```

The module's name is part of what others will use, so the text gives it; how the code is cut is not in it.

Stage 1, `split.md`:

```text
Program: proto9/tool/blueprint. aos_blueprint.py is near the size cap.
Bring it to 70% of the cap or less; no new file above 70%.
You choose the cut: each file one job, said in its first line.
Every name it offers today stays reachable as aos_blueprint.<name>.
Same arguments, output, errors and exit codes.
A blueprint file and load() keep seeing one state.
Update the list of files in proto9/tool/blueprint/docs/.
Tell me why you cut there, and anything you could not keep.
```

Stage 2, `team.md`, with a names file beside it (`kernel`, `person without a model`, `cheap text agent` each to a source folder; the working folder):

```text
A small team under one kernel called notes.
lead has no model; it asks and collects.
clerk is a cheap text agent. lead writes to it once:
list every line in today's READMEs that says something was not done.
```

## State in text

The compiler, `cat run/status`. Before:

```text
17  ready    split aos_blueprint.py (split.md, 8 lines); all settings shipped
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
since the last build: + notes/dana (in the tree, not in the text; origin unknown)
not in the text: mail, history, env values
```

A setting that is not the shipped one is named in the first line. Both are drawn from the rows, `kernel ls -j` and the ledger; the rows are the format, these screens are one view.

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
