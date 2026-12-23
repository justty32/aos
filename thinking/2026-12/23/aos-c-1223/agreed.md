What fable, astra and argon agree on after stages 2 and 3 of aos-c-1223, what the host settled where they differed, and what stays different; merged by the host, not a ruling of his.

# Agreed

← [README](README.md)｜[plan](plan.md)｜[forks](forks.md)｜sources: draft-*.md, reply-*.md｜his words by letter (a to l): [pack](pack.md)

## All three

1. **What it is.** Any UTF-8 text, prose included, that a chain of translators turns into something fitting a named set of aos interfaces (761). There is no single C, no grammar, no lint. The language is not one more layer: it sits on top of the paths, the interfaces, the classes (kernel, proc, agent) and their costs (768), as a way to write trees (774).
2. **Interfaces first (l).** What is fixed is the interfaces; model, prompt, language, syntax and layout are open, with defaults.
3. **A translator is a callable thing behind a claim**: what it takes, returns, may touch and may spend, and by which exam it is judged. It starts as one agent and may become a program or a tree; the claim stays. Children share the parent's allowance.
4. **The text states interfaces and limits, not the solution.** fable gave up the list of destination files: it handed away the only judgement the agent had.
5. **First subject:** `proto9/tool/blueprint` in this repo. Two jobs: a small one (`parse(argv)` out of the entry), then a split of `aos_blueprint.py` (89% of the size cap).
6. **A control beside the split:** a plain `ast` mover plus a cut chosen by hand (by the line's leader, not by him). Without it nobody can say the agent earned its place.
7. **Honest about 761.** The Python job is not the real thing yet: it gives a program `aos exec` can start, not an aos tree. So **the tree comes second**, before any rate or growth work, or the plan turns into a refactoring tool.
8. **Growth only on measured evidence**, compared on paired cases with the exam and the claim unchanged; too few runs means no change.
9. **Tree to text is a plain program for the facts**; an agent may turn it into prose. Trees are compared, never texts. The promise is about recorded structure, not about words, intent or behaviour; everything left out is listed.
10. **Five readings, no score.** Unknown is `null`, never zero. Checks inside one run are not runs: 1 of 1 is 21-100%, 5 of 5 is 57-100% (95% Wilson).
11. **The starter set is the inside of this compiler**, one thing seen from two sides (his 「甲就是乙的一種」).
12. **Nothing needs him now.** An installed command name would, later.

## The strongest objection

All three ended on the same one: **the agent may never beat a script plus a person's choice of where to cut, and a network would then grow only because the plan says so.** It has a stop rule in stage 1 ([plan](plan.md)).

## Where they differed, and what the host took

| Point | Positions | Taken | Why |
|---|---|---|---|
| Files that are fixed | fable three; astra a run record plus call rows; argon four contracts | two: `claim.json`, `calls.jsonl`, origins inside the call row | two of three keep origins in the call; one place to look |
| Step to program | exact match on 10 cases (astra, argon) or 20 (fable) | 10, refusals included | a default, changeable |
| Part to own agent | 3 of 10 jobs fail at one judgement (astra); 30% (argon); half (fable) | 3 of 10 | two of three are at about 30% |
| Money unknown | hold always (argon's draft); compare tokens (fable); keep the old version (astra) | the exam still counts; tokens are compared; the reason says money is unknown | money is always unknown today, so holding would stop everything |
| Is the Python job aos-C | no (fable); not yet (argon); a runnable program qualifies (astra) | "half": it runs through aos, it is not a tree | 758 allows 「普通.py原始碼」, 761 asks for something the specs can exec; the host's reading |
| `system="quickly do something"` | keep as a source setting (astra); a task by default (fable) | keep what he wrote; say under `assumed` that it reads like a task | do not rewrite his words silently |
| Conditions | one frozen snapshot (astra); values with their own times (fable) | one frozen listing; each value shows its `at`; the text may ask for a tighter spread | both under one record |
| 「他」 in h | the compiler too, once grown (fable); output only (astra) | both views | his i adds the output |

## Corrected on the way

- `aos_blueprint.py` holds shared state: `load()` rebinds `_vars`, which `var()` reads. The host tried a naive split in miniature: it breaks. This is a good exam question.
- `fsm-text` has no edit tool and no shell; its caller must run the exam, and it needs a "move these names" tool.
- `at_least` in the decider contract lists readings that are lower bounds; it is not a confidence number.
- An 18 KB target per file (argon) would also catch `aos_blueprint_run.py`: dropped.

## New from Duet, 12:17 (read, not run)

Draft cost types that fit three readings: `code.coupling/v1` with a 15-line `measure.py` (pairs of modules that import each other's names) for "clean"; `user.attention/v1` (characters, terms, options, typed) for his review; `agent.outcome/v1` (passed, failed, stopped, unjudged) for correctness. Drafts, not adopted by aos. Its fix for "a cap of N lets N+1 through" will change the N-1 trick in the CSV caller. Still no report on the loose-text compiler.

## Still different, for the builder

- Whether the later 758 stage comes after growth (fable) or its helpers come earlier (argon). The plan puts it last; nothing depends on it.
- Whether an existing CSV caller is copied or shared. Default: copy into the trial folder, share after stage 3.
