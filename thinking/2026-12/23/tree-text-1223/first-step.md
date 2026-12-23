The smallest first step he can run himself (a page made by a program, no model), what he would see, when to stop, and every open setting with its default.

# First step

← [README](README.md)｜[agreed](agreed.md)｜go-aheads: [forks](forks.md)

## Today, nothing to build

`proto9/tool/blueprint/aos-blueprint read ~/aos/run/root` already prints the shape as a blueprint. It only asks each running kernel for its list. It says nothing about purpose. (From its help and code; not run by this line.)

## Then: rung 1, one small script

Proposed name and output, invented numbers and nodes:

```text
$ ./tree-text ~/aos/mnt
45 nodes, 43 running. Depth 1: settings only. 0 tokens, 0 asked.   read 14:02
notes          kernel      3 children
notes/clerk    fsm agent   same instructions as 14 others; 6 tools; goal set; 0.7 MB of past
notes/lead     eca agent   own instructions (1.1 KB); 5 tools; own folder
...
Unclear? Mark the lines. Depth 2 for all: at most 53k-61k tokens, not run.
```

A local program opens each agent's file, which also holds its history and mail, and lets out only settings, sizes, counts and hashes. It never writes. Its exam: on a scratch tree with a planted sentence in a history, that sentence must not come out.

**Stop rule.** He marks the lines whose purpose he cannot tell. Fewer than 5: stop, the free page is enough. Otherwise only the marked ones go to depth 2.

## Open settings

| Point | Default | Who changes it | Seen in | Test that another value works |
|---|---|---|---|---|
| depth | 1 | caller, `--depth` | header | 0 against 1 on one scratch tree |
| view | his, one line per node | reader, `--view` | header | all three from the same rows |
| model (from depth 2) | luna, as in aos-C | caller, `--model` | call row | the local model; haiku |
| who does a step | the names file | caller | call row, `by` | a program in place of the model |
| live asks | 0, idle agents only | caller, `--asks` | header | one fake agent in a scratch tree |
| caps | the numbers in the text | caller, `--set` | header | a cap of 0 starts nothing |
| after a refusal | skip, mark, go on; retries 0 | whoever writes or calls the text | header, call rows | tiny limit, retries 0 and 1 |
| equal refusals before a step is dropped | 5 | caller, `--set` | header | 1 |
| history and mail per node | 8 KB, 2 KB | caller, `--set` | header | 2 KB |
| stop bar | 5 marked lines | him | first page | - (a number he uses, not the program) |

Models at hand: a local one (free, contents stay inside, one slot shared with a colleague); luna (a subscription through a proxy); haiku (paid per token).

## What aos-C stage 2 already gives

It turns a scratch tree of three nodes into text and back, with a list of what has no place in the text. Reuse that for the shape. It does not look at a live tree, purpose or past.
