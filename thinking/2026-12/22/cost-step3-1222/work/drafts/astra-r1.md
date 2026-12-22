This is Astra's design draft for resource framework step 3: live eca-kernel readings and the meaning of time costs.

# Step 3: eca readings

## 1. Scope type

Keep `eca.scope/v1` as planned: `cpu_usec` counter in microseconds, `mem` gauge in bytes, `mem_peak` peak in bytes. No `cli` label: a CPU microsecond has the same meaning across CLIs; a label would unnecessarily prevent merging them.

Declare compare on `cpu_usec` and `mem_peak` for run costs. A diff lacks the peak and therefore cannot answer this comparison. No scalar or `to`: converting CPU alone would silently discard memory. CPU time is not the elapsed time saved by supplying more CPU.

## 2. Scope snapshots

- `series`: the normalized absolute cgroup path, not the slot number, caller or CLI. It survives `take --again`.
- `epoch`: Linux boot ID (`/proc/sys/kernel/random/boot_id`) plus the cgroup directory's full 64-bit inode number on cgroup v2. This uses Linux's cgroup identity, not directory timestamps or sampled counter values. Recreating the same path gets a new identity; reboot changes the boot ID.
- `at`: UTC milliseconds at the reading, as in `llmkstat.py`.

Copy the held entries' scope paths under `self.cv`, including orphans, then release the lock before I/O. Read each distinct path once, in sorted order. Open the directory once, `fstat` it and read its files relative to that fd (`openat`, Unix precedent). This prevents mixing a replacement directory's CPU with the old one's epoch.

Read fresh, not from the ten-second cache. Use raw `usage_usec`, `memory.current` and `memory.peak`; an unavailable individual field is `null`. Skip a vanished directory or a slot without a scope. If identity cannot be established for another reason, exit 1 with an explanation rather than invent an epoch.

Never call `apply`, `measure_tick` or `dispatch` for a reading. Observing a slot must not change its booked CPU, next admission decision or ledger row.

## 3. Load snapshots

One `eca.load/v1` line per K, even idle. `series` is K's absolute endpoint; `epoch` is a random token made once per K incarnation. A restart loses its slot table, so do not diff across it.

`running` counts all held slots including orphans and unmeasured slots, excluding waiters and the asking caller. `mem` sums fresh `memory.current` readings of distinct scopes using the same sampling procedure as Q2. Idle gives zero; if any held slot lacks a measurable scope or current memory, give `null` rather than report a partial sum as total.

Both are gauges. Declare compare on both, no scalar or conversion. This is actual load, not the admission calculation in `impl/main.md`, which includes a candidate and counts unmeasured memory as zero.

## 4. Ledger projection

Specify the projection in `costs/scope/readme.md` and implement a small pure `ecakstat.project(row)` like `llmkstat.project`. No new ledger reader or writer.

A granted slot (`sec` not null) gives a stat, never a snapshot: `cpu_usec` is the recorded decimal `cpu_sec` times 1,000,000 as an integer, preserving null; `mem_peak` is copied; omit `mem`. An unmeasured grant has null CPU and peak. A caller never granted a slot has no scope stat.

This projection retains the ledger's millisecond precision, CPU rebasing and sampling gaps. The peak belongs to the whole scope, not the rebased interval. Do not add these rows to live diffs of the same work.

## 5. Spec and interface

Use `spec/agent/eca/kernel/costs/readme.md` with `scope/` and `load/`, each containing `readme.md`, `type.json`, `samples.json` and executable `decl/check-scope` or `decl/check-load`. Follow the tokens checks for fields, units and operation samples.

Add `kernel/readings.md`, linked from the kernel readme and main word list. Keep Linux measurement details in `impl/main.md`. The offered interfaces are:

```json
[{"format":"eca.scope/v1","via":"readings"},
 {"format":"eca.load/v1","via":"readings"}]
```

Bare, unknown or extra arguments exit 2 naming both formats before I/O. Valid requests exit 0 with JSON lines; no scopes means empty stdout. Use K's existing error prefix. Add `ecakstat.py`, one dispatch branch and a help row.

## 6. Time means work

Keep `cost.time/v1.sec` as additive **work seconds**, not wall-clock span. Correct the time readme, including its opening sentence; no descriptor, program or sample change. Unix `time` separates real time from CPU time; `getrusage` accumulates work.

Two workers each doing ten seconds of work consume twenty worker-seconds. The reader must combine like resources and use the hourly rate for that resource. Ten seconds of one person's reading costs ten person-seconds; overlapping descriptions of the same reading must not be added.

A diff's `to - from` gives the elapsed observation span, not work done. For parallel jobs starting together, completion takes the maximum duration; for staggered jobs use the actual start and finish times. Do not add a wall field to the counter or misuse `peak` for arbitrary spans.

## 7. Tests

`test/eca/stat.sh`, registered as `eca-stat`:

- Check both descriptors and samples, ledger projection including `0.123 → 123000`, unmeasured and never-granted rows, bad arguments and idle replies.
- Hold a real test scope around a controlled CPU burn. Read twice within one measurement period; `aos_stat.diff` must show positive CPU, signed memory change and no peak. Verify that requesting readings leaves K's cached accounting untouched.
- Restart K while the test process survives; reconnect with `--again`. Scope identity stays, raw CPU continues, load epoch changes. Recreate the same scope path and require a new scope epoch and no diff.
- Exercise orphan, waiting, unmeasured and vanished scopes with fixtures. Check unknown memory propagates and duplicate paths never produce duplicate series.

## 8. Plan corrections

“Two readings around a fake slot” must mean **while its scope exists at both ends**. There is no terminal snapshot after disappearance; absence is not a zero counter. Unlike the cumulative LLM ledger, the live scope list cannot reconstruct a completed run.

No direction decision is needed. Keep extra keys ignorable under the shipped contract. Expanding a declared numeric field into an object would require a new representation or projection; step 3 needs neither.
