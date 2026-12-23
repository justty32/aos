What fable, astra and argon all agree on after stages 2 and 3 of direction-1223, merged by the host with nothing added; not yet his ruling.

# Agreed by all three

← [README](README.md)｜the forks: [forks](forks.md)｜sources: draft-*.md, reply-*.md

Paths are under `proto9/`. Quote numbers in brackets. Files were read, nothing was run.

## The direction, as all three read it

1. Ordinary code keeps the order of steps; some of its functions call an agent or wait for a person (770).
2. Those calls spend things Linux cannot see: tokens, uncertainty, his attention. Any cost with an interface can be managed (770, 771).
3. Two uses: control (look before, cap during) and measure (total, along the way, effect per unit) (771, 772).
4. Development starts from one do-anything agent given the task, measured, then improved in success, uncertainty, consumption, understandability (773).
5. The node grows into a tree; that is the program (774).

## What to build around

1. **One record per call.** Who called, which tree, which version, which standard, what it spent, how it ended. Caps, measuring, panel and debugger all read it. (fable's; argon and astra took it up.)
2. **The result carries outcome and spend**, not only text. "Capped", refused, timed out, wrong and not judged are different outcomes.
3. **A budget is admission.** The caller states a budget; the manager grants or refuses it from what measurably remains. Forecasts are shown beside it. Shared allowance is reserved before sibling calls start. (Whether a forecast may ever refuse is fork 1.)
4. **An unknown cost is never shown as zero**, and an unknown task runs only as a bounded trial. (What if no bound can be enforced: fork 2.)
5. **The library call is a temporary proc under the caller's kernel.** Today's `S agent ask` stays, but it gives the llm no caller name, so its ledger lines say `-` (`lib/agent/agentround.py:148`).
6. **Growth keeps the outer promise**: same inputs and outputs, same allowed effects, same ceilings. Anything more is a new version that he approves.
7. **Versioned text is the truth.** Live changes are read back into text before they are measured.
8. **Whoever optimises may not change the checks**, and some cases stay unseen.
9. **Success**: a checker program where one can be written; for the rest an agent judge, sampled against him. Results are shown as ranges, never a bare percentage. A few runs diagnose, they do not certify.
10. **Waiting overnight is not eight hours of attention.** Characters read are a poor unit: code counts as zero (`spec/agent/attention/standard.md`).
11. **Measuring has its own cap and its own line**, inside the overall limit.

## Order

1. The CSV trial.
2. The starter set, extracted from what the trial needed.
3. The loose-text network, which writes programs for that starter set.

The panel comes right after the trial: `aos-top` refreshed, with remaining budget and sums per tree. The debugger comes next: stop before a call is sent, show arguments, budget and children, step one call. No full rewind of a tree at first.

## The trial this week

- A small Python caller starts a fresh `src/fsm-text` agent per run, with `kernel exec`, in a scratch kernel.
- Small CSV cases (quoted comma, duplicate customer, refund), a checker program, at least one unseen case.
- The worker never sees the expected answers.
- He sees the failing rows and what it cost, picks one change, and it runs again on the same cases. If nothing improves, the old version stays.

## Differences that need no ruling

Whoever builds the trial can settle these:

| Point | fable | astra | argon |
|---|---|---|---|
| Input | files, a scratch copy per run | inline text | files, a scratch folder per run |
| Size | 8-10 cases x 3 runs, 2 unseen | 3 cases x 3 runs, 1 unseen check | 3-5 cases x 3-5 runs, 1 unseen |
| Cap | the scratch llm kernel's `limits.json` | deadline and run count; tokens only observed | time and tokens per round, overshoot told |
| Tree budget | id for measuring; the tree's own manager enforces | isolated managers until a trusted tree id exists, then shared managers | wrapper with hooks first, then an id in shared managers |

Two facts bear on the caps. A limit on used tokens refuses only the next call, so one can overshoot by the calls in flight (`spec/llm/kernel/impl/main.md`). Caller names are not verified (`spec/impl/std/limit/ways.md:74`), so an id alone enforces nothing.
