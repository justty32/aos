orphan-1222 設計第一輪 astra 的稿（原文照存，英文）：建議 A 認回、上一層暫管、D 圍住，不預設殺。


# Recommendation

**A for recovery, B for interim responsibility, D for reliable containment. Do not make C the default.**

A live orphan is **a holder, not something left behind**. Its CPU, memory, endpoint and right to occupy its instance are still held. The kernel that died releases *its own* locks and entries immediately; the surviving proc has not died, so its resources are not free. Transfer responsibility for it upward. When it ends, release its entries and occupancy; retain its folder, logs and results unless explicitly temporary.

This follows the eca-kernel precedent: losing the controlling connection does not free a slot whose CLI is still running. The difference is that ordinary exec targets need not understand aos, so the kernel must recover them without requiring a `take --again` protocol.

Killing everything on supervisor loss is simpler, but destroys work that may already have produced irreversible effects. Starting replacements can repeat those effects. Neither is a safe default.

## Ownership and recovery

Keep **one authority per proc root**, even during recovery. The registry describes the logical owner; the OS parent need not be that owner.

- Record the running process's PID, OS start time and boot identity. Preserve its original `since`. On recovery, check identity and endpoint marker, opening a pidfd before the final identity check. A responding socket is evidence of occupancy, not authority to signal its owner.
- Before `wake_all`, classify each interrupted run as verified alive, gone, or uncertain. Recover verified survivors as running; apply existing wake rules to confirmed absences. Uncertainty blocks replacement, deletion and signalling. Log the reason.
- Give recovered processes the same internal lifecycle operations as children: watch, request stop, force stop, await end, cleanup. A pidfd can report exit without making the process a child. Do not fabricate an exit code.
- Serialize recovery and cleanup against starting a new incarnation. An old watcher must check that it still owns the run **before** removing endpoint entries, not merely before changing registry state.

A surviving parent kernel assumes interim responsibility when a nested kernel dies. It identifies surviving work under that root, watches it and prevents destructive operations on the subtree. It does not flatten grandchildren into its registry or automatically restart the dead kernel. Use the dead kernel's root lock for exclusive reconciliation; release it before starting the replacement kernel. Once the replacement holds the lock, it resumes responsibility. The parent must not clean or signal across that handoff.

Unix `init` and `PR_SET_CHILD_SUBREAPER` provide reaping, not this logical ownership protocol. A subreaper is useful later, but cannot solve top-level recovery or identify which instance a process belongs to. Avoid an indiscriminate `waitpid(-1)` competing with existing `Popen.wait()` threads.

## Cases

| Case | Result |
|---|---|
| Nested `k1` killed, R lives | R records `k1 stopped`, assumes interim responsibility for its survivors and logs them. `start k1` remains possible: descendants occupying **their own** roots must not prevent recovery of k1 itself. |
| Top kernel killed | `/init` reaps, but cannot perform aos cleanup. Survivors continue until the next kernel reconciles them. Immediate aos cleanup during this gap requires a separate surviving supervisor; do not promise it without one. |
| Registry off | Preserve the no-registry contract. Do not reconstruct exec targets or silently persist a second registry. Scan and report remaining processes; protect occupied roots. Without reliable containment or identity, require manual disposal. |
| Grandchildren in separate sessions | `killpg` misses them. Use `aos_kill` identity-checked descendant handling while ancestry exists. After reparenting, `procs_under` supplies leads, not proof of ownership. Prefer a dedicated per-proc cgroup for complete containment. |
| Windows | Use process handles and creation times. Job objects provide containment. With `KILL_ON_JOB_CLOSE` and no surviving handle, kernel death already implies C; document that difference. Preserving work requires a surviving job owner above the kernel, not just reopening processes by PID. |

For Linux containment, use a dedicated scope per exec instance, not the caller's inherited eca scope. Verify namespace launches and subordinate scopes before claiming complete membership. Follow systemd's separation of service identity and process-group containment. `PR_SET_PDEATHSIG` is neither recursive nor a replacement for that separation.

## Smallest correctness fix

**必改 — `proto9/lib/proc/kernel/kernreg.py:157`.** `save()` serializes a PID only for a running `Popen`. After `load()` converts an interrupted run to sleeping, **any registry save** can erase its PID, not just `kill`. An unrelated exec or registry update can therefore reproduce the duplicate without the reported kill sequence.

Preserve the remembered PID when there is no current `Popen` and the old run has not been confirmed gone. Clear it on confirmed end; replace it on successful launch. Do not accidentally resurrect a stale remembered PID after a newer run ends.

**必改 — `proto9/lib/proc/kernel/kerncalls.py:238`.** Before treating sleeping as having no run, check for old occupancy. Until adoption exists, refuse `kill` with exit 1 and leave the entry unchanged if alive or uncertain. Apply the same protection before `c_rm` removes the entry and deletes its root. This fixes the observed failure without granting new signalling authority.

## Commands

- `ls -l`: `lr<TAB>running<TAB><target>` for a verified survivor. No new state.
- `ls -j`: ordinary running entry, actual `pid`, original `since`. After exit, record `ran`, new `since`, and known `by`; omit unknown `exit`. No new key required.
- `start lr`: exit 1, `lr is running (pid 1229995); not started a second time.`
- `kill lr`: after adoption, ordinary graceful stop, bounded escalation, confirmed end and cleanup before success. Preserve `--if-since` semantics. A failure to establish identity is a refusal, never success.
- For uncertain occupancy, retain the existing registry state temporarily, explain the conflict in the log and refusals. If machine-readable uncertainty is required, propose an optional JSON field for user approval rather than another lifecycle state.

## Delivery order

1. Fix PID persistence and false-success/deletion paths. Repeat the measured experiment, including unrelated saves, two restarts and no socket.
2. Add identity persistence and recovery before waking. Test PID reuse, unreadable identity, legacy registries, natural exit and conditional kill.
3. Close the `Popen`-before-save crash window (`kernlib.py:225`): persist launch intent before execution and gate target execution until identity is committed. Test interruption at each boundary.
4. Add parent interim supervision and exclusive handoff. Race restart against exit, cleanup and parent shutdown.
5. Qualify dedicated containment on Linux and Windows; test detached grandchildren and registry-off operation.

## User rulings

1. **Should live work survive supervisor death?** Yes. Explicit stops still stop it.
2. **Should recovery permit managing a verified non-child?** Yes; revise the current sleeping/refusal-only restart rule accordingly.
3. **Should registry-off guarantee automatic recovery?** No. Keep it genuinely off; require separate containment for stronger guarantees.
4. **Must cleanup continue while the top kernel is absent?** Not initially. If required, introduce a persistent supervisor outside that kernel, as runit/s6 separates supervision from the managed service.
5. **Must Windows preserve survivors identically?** Not initially. Prefer reliable job cleanup over uncontained survivors; make the platform difference explicit.
