fable's round-1 draft for cost-step3-1222: answers to questions 1-8 on the eca cost types, `eca-kernel readings <format>`, and the time-type fix.

# fable-r1

A point marked (unchecked) is reasoning I did not run.

## 1. `eca.scope/v1`

- **Fields** as planned: `cpu_usec` counter, `mem` gauge, `mem_peak` peak (bytes).
- **Labels: add `cli` and `how`.** K's limit readings are cut by these two and every ledger row has them; `merge_by` then gives use per kind of CLI. Decide now: a label added later makes `sub` across the upgrade `invalid`. Cost: a claim without labels compared with a measurement answers `missing` until the reader drops the labels.
- **Compare: `cpu_usec`, `mem_peak`.** Precedent `getrusage`: a run is its cpu time and its max RSS. A diff has no peak and answers `missing`, which is true.
- **Scalar: none.** Microseconds and bytes do not add (rf-talk: not one number).
- **`to`: none in this step.** Machine seconds in the time hub could be added to a person's seconds and priced at one rate; time has no label against that. The way to money waits for a cpu price input.

## 2. `eca.scope/v1` snapshot

- **`series`**: JSON array text `[from, cgroup folder]`, as llm's `[caller, model]`; `from` is `-` when none was given. eca-run sends both again with `--again`.
- **`epoch`**: `<boot id>:<inode of the cgroup folder>`. It needs no memory in K, so it survives K's restart. That a cgroup inode is not reused within a boot is (unchecked); test 5 settles it.
- **`at`**: when that scope's files were read, UTC with ms.
- **Read fresh**, outside the lock, through one open folder fd, so inode and numbers come from one cgroup. A counter 10 s older than its `at` spoils every rate. The read does not write K's entries: `queue`, judging and the ledger stay as they are.
- **`mem_peak`**: as the ledger does: the largest of `memory.peak`, K's highest reading, and `mem` now.
- **Listed**: held and orphan slots that have a scope, one line per distinct cgroup folder, sorted by series. Two slots can name one folder: a broken connection leaves an orphan, and its eca-run takes `--again` (`ecaktake.release`, `ecakhold.keep`). Unmeasured and waiting: no line. No slots: nothing, exit 0.
- **Vanished** between listing and reading: skip the line. Only `cpu.stat` unreadable: `cpu_usec` null.

## 3. `eca.load/v1`

- One line for the whole K. `series`: K's endpoint path. `epoch`: a token made when K starts; after a restart the slot table fills again over seconds, so that pair should not diff.
- `running`: held plus orphans, without "plus this caller". `mem`: sum of `memory.current` from the same fresh reads, each folder once.
- Add a gauge **`measured`**: how many of the `running` slots had their scope read. Without it an unmeasured slot is silently 0, against "null is not zero".
- Compare `running`, `mem`. No scalar, labels or `to`.

## 4. Ledger projection

- The rule goes in `costs/scope/readme.md`: a row with a slot gives the stat `{cli, how, cpu_usec, mem_peak}`; `cpu_usec` is `cpu_sec` × 1e6 in exact decimal, an integer; null stays null; `mem` is absent (a finished run has no level). A row with `sec` null gives no stat.
- It is a per-run stat, never a snapshot. Rows of one CLI combine with `add` (cpu sums, peak takes the larger). The page says: booked cpu ≤ live cpu.
- Lib: one pure `project(row)` in a new `ecakstat.py`, as in llmkstat. Only the test calls it now.

## 5. Spec layout

- `spec/agent/eca/kernel/costs/readme.md`, `costs/scope/`, `costs/load/`, each with `readme.md`, `type.json`, `samples.json`, `decl/check-<name>`. No dot programs.
- The word goes in a new branch page `impl/stat.md`: an implementation may add words, reading cgroups is the standard K's choice, and `impl/main.md` is 7.5 KB already. It gives `[{"format":"eca.load/v1","via":"readings"},{"format":"eca.scope/v1","via":"readings"}]`.
- That page must set itself apart from "Readings of the eca kernel" in `impl/main.md` (limit readings: `running` plus the caller, `mem` from the last tick). Same word, different numbers.
- Errors follow K's rule: exit 2, stdout starts `eca kernel <K>: `, both formats named.
- `decl.json` unchanged: its require 4 only asks that the seven words are in help, so a new row passes.

## 6. The time hole

- **`sec` is time used by one worker (a person, a slot, a cpu), not elapsed time.** Merged, it is their total, like person-hours. The conversion already means this: hours × an hourly rate is right only for time used. Precedent: `getrusage` and `times` carry only times that sum; `time(1)` gets `real` from two clock readings at the outside.
- **A wall-clock span is two instants**: `from` and `to` of a diff, or a row's start and end, taken at the boundary of the whole thing. Durations alone cannot give it; max is right only when the jobs start together.
- **Changes**: wording in `time/readme.md` and the `cost/readme.md` Contents line ("elapsed" out). `type.json` unchanged. One new `merge` sample: two 10 s stats give 20. Steps 1 and 2 stay valid.
- Step 4: a person's reading seconds are his time used; they sum, and × his rate is right. How long an ask waited is delay, not his cost.
- Delay is already a deadline by his ruling Q6 ("needed by" on each job). **Direction question only if he wants delay priced as well:** that needs a kind where sequence adds and side by side takes the largest; the kind table has none. Steps 3 and 4 do not need it.

## 7. Tests (`test/eca/stat.sh`)

1. Bare `readings` and an unknown format: exit 2, both formats named.
2. No slots: scope prints nothing; load is 0, 0, 0.
3. A real scope burning cpu: readings A, B pass `check`; their diff's `cpu_usec` is above 0 and at most the cgroup file's gain from before A to after B.
4. A new slot by `take --again` with the same scope line: same series and epoch, the diff exists, `queue` shows less cpu than the reading.
5. The same unit name made twice: same series, other epoch, no diff.
6. A slot with no scope: no scope line; load counts it in `running`, not in `measured`.
7. The finished slot's ledger row projects; its `cpu_usec` ≤ the last reading's.
8. `queue` and the ledger row are shaped as before; `check-time` passes with the new sample.

## 8. Wrong or missing in the plan

- A "fake slot" cannot show cpu; test 3 needs a real scope.
- Not in the plan: the `cli`/`how` labels, `measured`, the `mem_peak` rule.
- A help row and the `USAGE` line; check that `install` copies `ecakstat.py`.
