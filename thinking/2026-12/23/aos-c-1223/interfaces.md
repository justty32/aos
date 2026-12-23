The few interfaces the aos-C plan fixes, in their smallest form, and how the five readings are measured; the sample row is invented, nothing was run.

# Interfaces

← [plan](plan.md)｜source texts and screens: [samples](samples.md)｜[agreed](agreed.md)

Fixed (bin 1) is only what two sides must read the same way. Five interfaces, kept in two files: `claim.json` and `calls.jsonl`.

## 1. What any text must make determinable

Not a syntax. From the text, plus what the caller supplies, the translator must be able to write the claim below; each entry says where it came from: `text`, `default` or `assumed`. If something needed is missing it refuses and names it.

- what is wanted and which aos specs the result has to fit
- the names used, and what they point to
- what may be written, and what may be spent (the text may ask for less than the caller grants, never more; a child gets part of its parent's grant)
- how one can tell it worked

## 2. Claim: the outside of a node

`claim.json`, words from `spec/claim/function.md`. It stays the same while the inside grows.

```json
{"takes": {"schema": {"type": "string"}},
 "returns": {"fits": ["aos-spec/base/cmd"]},
 "touches": {"read": ["tool/blueprint/"], "write": ["tool/blueprint/"]},
 "limits": {"model_calls": 40, "seconds": 900},
 "exam": ["blueprint-cli.sh", "blueprint-link.sh", "blueprint-tree.sh", "guardian"]}
```

`limits` and `exam` are new words. What the result must fit is judged by `decl-check` where a spec has decl files, by the exam otherwise.

## 3. Call row: what every translator reports

One line in `calls.jsonl` per call, failed and refused ones too. Base: the CSV trial's record. A run is the row without a parent; a chain is rows whose input is another row's output (by hash).

```json
{"id": "17.2", "parent": "17", "by": "worker@1", "at": "2026-12-28T09:12:03Z",
 "input": ["job.md#a1b2"], "output": ["aos_blueprint_args.py#c3d4"],
 "outcome": "done", "assumed": ["module name taken from the text"], "refused": null,
 "touched": ["aos-blueprint", "aos_blueprint_args.py"],
 "spent": {"model_calls": 9, "tokens_in": 41200, "tokens_out": 2100, "usd": null, "seconds": 68, "asks": 0},
 "origins": [{"thing": "aos_blueprint_args.py:parse", "text": "job.md#a1b2", "lines": "2-6"}],
 "gaps": []}
```

`outcome`: `done`, `refused`, `failed`, `stopped`. Refusing rightly is counted apart from doing. `thing` is a file plus a top-level name, or a node path in a tree; never output line numbers, they go stale. `gaps` is what a reverse call could not read. A person is a callee too (770): his review is a row with `"by": "user"`, spending seconds and asks.

## 4. Decide

Contract `trial-1` of `thinking/2026-12/23/csv-decider-1223/contract.md`, its questions and words unchanged: `go_on` (asked before a call starts: the look beforehand of 771), `result`, `winner`. A decider that breaks counts as `hold`; `hold` is never an answer. Its flat readings get these extra names, which older deciders ignore: `usd`, `seconds_agent`, `seconds_exam`, `seconds_review`, `review_chars`, `review_terms`, `review_ticks`, `lint_findings`, `largest_file_pct`, `import_cycles`, `coupling_edges`, `runs_refused`, `outside_touched`. Runs, passes and tokens keep their old names.

## 5. Back from a tree

`read(root)` gives text, the nodes seen, and gaps, even on exit 0. **Promise:** building that text under a fresh root gives the same parent/id, target, cwd, env names and extension changes. **Not promised:** the same words, intent or behaviour. **Never in the text, always listed:** history, mail, goals in progress, running state, readings, env values, trust. Today's `aos-blueprint read` covers the promised fields; it does not give back `ref`, `src()` recipes, timers or a changed llm line, and it leaves out procs added by hand with `kernel add` (a comment says so).

## The five readings in stage 1

| His words | Measured as | Unknown |
|---|---|---|
| 「使用者要review」 | seconds from page shown to his tick; characters, unfamiliar terms, ticks on the page | not looked at yet: `null` |
| 「AI的金錢消耗」 | tokens from the ledger, failed calls too; USD with a price file | no price file: `null`, tokens still shown |
| 「運作時間」 | seconds in all; agent, exam and waiting apart | cut off: a lower bound |
| 「code clean」 | end-check findings; largest file as % of the cap; import cycles; module pairs (Duet's draft `measure.py`, optional); new re-exports | whether a file is one job and its name is right: only a reader |
| 「正確率」 | runs passed of runs done, with the 95% range; checks inside a run apart | exam did not run: `null`, not failed |

The shipped decider: unusable if the exam failed or anything outside was touched. `new` only if correctness is not lower, something is better and nothing known is worse. Otherwise `old`, or `ask` when they pull apart.

**The page he reviews**, one screen: what was asked, the verdict, the readings, what was assumed, then only what is not a plain move: "41 of 41 functions unchanged; 9 other lines, shown". Unfamiliar words get a clause. Answers are ticks.

## The tools the agent gets in stage 1

`fsm-text` can only read and write whole files, so two small programs are added; the control uses the same ones.

- `move_defs(source, target, names)`: moves top-level definitions word for word, adds the imports they need and a re-export in the old place, and prints every module-level variable that a moved function rebinds (the `_vars` trap). It moves nothing if a name is missing.
- `replace_text(file, old, new)`: `old` must occur exactly once.
