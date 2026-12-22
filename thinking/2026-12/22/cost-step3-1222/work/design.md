Step-3 design, final: what fable and astra agreed in two rounds, argon's nine points, and opus's calls where they differed.

# Design: eca readings and the time fix

← [README](../README.md)｜drafts: [fable-r1](drafts/fable-r1.md), [astra-r1](drafts/astra-r1.md), [astra-r2](drafts/astra-r2.md), [fable-r2](drafts/fable-r2.md), [argon](drafts/argon-review.md)

Paths are under `proto9/`. Scope is the plan's step 3 only. No existing reply, ledger, `limits.json` or exit code changes; `decl.json` only gains one require.

## D1. `eca.scope/v1` (`spec/agent/eca/kernel/costs/scope/`)

- Fields: `cpu_usec` counter (unit `usec`), `mem` gauge (`byte`), `mem_peak` peak (`byte`). No label (both agreed in round 2: the same resource whatever CLI; a declared label makes unlabelled claims `missing`).
- `compare` on `cpu_usec` only (argon 1: a diff drops the peak, so comparing on `mem_peak` would answer `missing` for every live diff and for the `rate` claim of design §7). No `scalar` (rf-talk: a composite is not one number). No `to` (no cpu rate exists).
- The value also carries `cli`, `how`, `from` as undeclared extra keys (rf-talk: a value may carry extra keys). Every operation drops them (type main.md); a caller groups before `add` or `merge`.

## D2. Scope snapshots

- One line per distinct cgroup folder among held and orphan slots that have a scope, sorted by `series`. Waiting and unmeasured slots: no line. None: empty stdout, exit 0.
- Two slots on one folder (`take --again` while K lives, or adopt): one line; `cli`, `how`, `from` from the slot with the highest number (argon 2).
- `series`: the folder's absolute path. `epoch`: `<boot id>:<inode of the folder>`; boot id read once when K starts; unreadable then, `readings` exits 1. `at`: when that folder was read, UTC, milliseconds.
- Fresh read at the request, outside K's lock: copy paths under the lock; open the folder (`O_DIRECTORY`), `fstat`, read `cpu.stat` `usage_usec`, `memory.current`, `memory.peak` relative to that fd. One unreadable file gives that field `null`. No line when the folder is gone, `st_nlink` is 0, or both `cpu.stat` and `memory.current` are gone (argon 3).
- `mem_peak` is the raw `memory.peak`. The read never touches K's entries, judging or ledger. Booked (rebased) cpu is not offered live.

## D3. `eca.load/v1` (`spec/agent/eca/kernel/costs/load/`)

- Fields `running` gauge (`slot`), `mem` gauge (`byte`); compare on both; no scalar, label, or `to`.
- Always one line. `series`: K's root path. `epoch`: a random token made when K starts. `at`: as D2.
- `running`: held plus orphans (no waiting, no asker). `mem`: sum of `memory.current` over the distinct folders, each once (argon 2); `null` if any counted slot has no scope or no readable `memory.current`. Opus's call (astra over fable's `measured` gauge): a partial sum would compare as a total; "null is not zero" is the contract.
- Not the limit readings of `impl/main.md` (those add the asker and count unmeasured as 0); the page says so. `readings` answers while K is stopping, as `queue` does (argon 6).

## D4. Ledger projection

Rule in `costs/scope/readme.md`; pure `project(row)` in new `lib/agent/eca/kernel/ecakstat.py`. Returns `None` for a bad row (not a dict; `sec` null or absent; bad types: bool, negative, NaN, non-integer `mem_peak`, non-string `cli`/`how`/`from`). Else `{"cpu_usec", "mem_peak", "cli", "how", "from"}`: `cpu_usec` = `Decimal(repr(cpu_sec)) × 10^6` rounded half to even to an int, null stays null; `mem_peak` copied (null stays null); no `mem`; `t`, `wait`, `sec`, `rc`, `measured` dropped. A per-run stat, never a snapshot; ledger cpu is rebased after `--again` and misses the last seconds, never add it to live diffs of the same work.

## D5. Pages and code (fable's middle way on pages)

- `spec/agent/eca/kernel/costs/readme.md`: the two types, the interface list `[{"format":"eca.load/v1","via":"readings"},{"format":"eca.scope/v1","via":"readings"}]`, the word `eca-kernel readings <format>` (reply per aos-spec/cost/type stat.md; bare, unknown format or extra word exit 2 with K's prefix naming both formats, before any read). `costs/scope/`, `costs/load/`: `readme.md`, `type.json`, `samples.json`, `decl/check-scope`, `decl/check-load`.
- `spec/agent/eca/kernel/impl/stat.md` (new branch): D2, D3 details for the standard K. `main.md` (8175 B) stays untouched.
- Kernel `readme.md`: Contents rows for `costs/` and `impl/stat.md`; the "Runnable files: none" line names the two decl programs (argon 7). `impl/readme.md`: row for `stat.md`. `decl.json`: one more require (bare `readings` 2 naming both formats; `readings eca.load/v1` one valid line), noted in `_note`.
- Code: `ecakstat.py`; one branch in `ecakdom.py` (header comment too); help row and `USAGE` in `ecakhelp.py`; boot id and load epoch kept in `ecakstat` at import (K's start). `lib/agent/eca/kernel/README.md` and `docs/01-modules.md` list `ecakstat.py`.

## D6. Time: `sec` is time used

- `cost.time/v1` `sec` is time used, work seconds: it sums in sequence and side by side, like person-hours. Two parallel 10 s jobs are 20 s used. Only so is `sec / 3600 × hourly rate` right. (Argon 8: do not name cpu; no cpu conversion exists.)
- A wall-clock span is not a `sec`: it is two instants, the `from` and `to` of a diff, or a run's start and end around the whole thing (Unix `time`: `real` from two clock reads, apart from user and sys). The time readme says so.
- Changes: `cost/time/readme.md` (first line, unit sentence, a short section), `.convert` comment line, `cost/readme.md` Contents line; one `merge` sample (10 + 10 = 20). `type.json` and steps 1, 2 unchanged.
- Not now: a "delay" kind (sequence adds, side by side the larger). A direction question only if he wants delay priced; his Q6 treats it as a deadline.

## D7. Tests `test/eca/stat.sh` (harness `eca-stat`)

1. Bare, unknown format, extra word: exit 2, both formats named.
2. Idle K: scope empty; load one line `running` 0, `mem` 0; `check-*` pass.
3. Real scope burning cpu: readings A, B; diff `cpu_usec` within bounds of outside `usage_usec` reads bracketing A and B; no `mem_peak` in the diff.
4. `take --again` with the same scope line on a living K: one line, highest slot's keys, same series and epoch. K killed and restarted while the scope lives, `--again`: scope epoch kept, diff exists; load epoch changed, no diff.
5. Same unit name made twice: same series, other epoch, no diff.
6. A slot with no scope: no scope line; load `running` counts it, `mem` null. An orphan: in both formats.
7. `project`: `0.123` → `123000`, null stays null, `sec` null → None, bad rows → None.
8. `queue` output and the ledger line shape unchanged by readings; `check-time` passes with the new sample.

## D8. rf-talk rulings (through the 12:27 batch)

No conflict: extra keys as allowed; no scalar on composites; incomparable stays an answer (escalation is the caller's, later); "ask no model" in limit untouched; claim in/out entries untouched.
