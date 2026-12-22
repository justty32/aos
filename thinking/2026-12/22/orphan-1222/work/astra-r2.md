orphan-1222 設計第二輪 astra 回 fable（原文照存，英文）：上一層只在被叫時出手、kill 先退 1、Windows 照現在、三個錯分步修。


**Agreements:** A as the default, no automatic killing on Linux, ordinary `running` with unchanged `since`, registry-off remains off, no new lifecycle state, and containment as a later backend.

## Differences

1. **Level above — merge.** Concede continuous interim watching; take Fable's log line and explicit intervention. Keep exclusive ownership during intervention: before sweeping a down kernel's subtree, serialize against its restart and acquire its root lock. Never signal solely because an environment scan matched. Release the lock before restarting the kernel. This avoids two authorities without maintaining a shadow supervisor.

2. **Kill before adoption — keep refusal.** Until recovery has a verified process handle, waiting and cleanup, return 1 without changing the entry. Once those mechanisms exist, implement real `kill` through adoption rather than building a separate temporary termination path.

3. **Windows — keep existing behaviour initially.** `win-kernel/kernjob.py:46` already uses `KILL_ON_JOB_CLOSE`. Disabling it changes crash containment; first demonstrate that a named job can be reopened after the last kernel handle disappears, including under enclosing jobs. Preserve survivors only after that experiment succeeds.

4. **Three additional bugs — keep all.**
   - `kernreg.py:157`: **any save** after loading an interrupted run can discard its PID, including an unrelated registry update. Step 1.
   - `kerncalls.py:269`: `c_rm` removes the entry before termination; `terminate` returns immediately without a `Popen`, then `rmtree` deletes the live instance. Check before removing the entry. Step 1.
   - `kernlib.py:225`: the target can execute before the registry save at line 245. Killing the kernel between these operations leaves an unrecorded process, defeating PID-based recovery. Step 3.

5. **Held or left — concede Fable's rule 3, refine wording.** A live orphan is itself a holder whose supervisor disappeared; rule 3 transfers responsibility, while rule 1 continues to protect its holdings until it dies. It is not a retained artifact under rule 2. No behavioural difference.

Two implementation corrections: omit unknown `exit` rather than printing JSON null, following `ls.md`. A pidfd protects signalling its process, not a subsequent numeric `killpg`; do not assume the latter is race-free after the leader exits.

## Final step order

1. Preserve remembered identity across every save; refuse false-success `kill` and destructive `rm --kill`. Test unrelated saves and repeated restarts.
2. Persist PID, boot identity and start time; adopt verified survivors before waking, watch them and support ordinary termination.
3. Close the launch/save crash window with a gated launcher. Test crashes at each boundary.
4. Add parent diagnostics and explicit, serialized subtree intervention; report registry-off leftovers.
5. Improve detached-descendant handling; qualify optional Linux scopes and recoverable Windows jobs.

## Questions for the user

1. **Keep and adopt live survivors?** Yes, as ordinary `running`.
2. **Should the parent continuously supervise a dead kernel's children?** No; report survivors and intervene when explicitly asked.
3. **May explicit `kill` or `rm --kill` on a down kernel stop verified survivors underneath?** Yes; refuse destructive completion when ownership remains uncertain.
4. **Registry off?** Preserve it; report leftovers without reconstructing registrations.
5. **Windows parity immediately?** No; retain documented die-with-kernel behaviour until recoverable containment is proven.
6. **New JSON fields or per-proc death policies?** Defer both until a concrete caller needs them.
