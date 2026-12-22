orphan-1222 設計第一輪 fable 的稿（原文照存，英文）：建議 A 為主、上一層只在被叫時掃、D 以後當後端、不預設殺。

# orphan-1222 round 1 (fable)

## 1. Recommendation

**A as the rule, a narrow B for the level above, D later as a backend, C never by default.**

**Held or left: left — keep it.** A running orphan is not something the dead kernel held; it is itself a live holder. What the kernel held was its lock, its entries and the watch, and those are released already (`flock`). The proc's own holdings (its root, `.sock`, an eca slot) are validly held because their holder is alive. So the orphan falls under rule 3, "nobody owns it":

- **First "level above" is the next kernel run on the same root.** In aos a kernel is its folder, not its pid, so the restarted kernel is the same owner. systemd does the same: state survives `daemon-reexec` and services run on.
- **Second is the parent kernel**, which acts only when asked.
- **Killing breaks the user's error rule** (sentence 32: half-done work is not retried automatically). Kill plus wake is exactly an automatic retry of a half-done agent turn.
- **eca-kernel already works this way:** an orphan slot stays until the processes go, and K never kills.

Why not the others as the base:

- **B by subreaper:** it only gains the exit code, does nothing for the top kernel, and the restarted child kernel still has to find the pid.
- **C by `PR_SET_PDEATHSIG`:** it fires when the creating *thread* exits, and I believe `launch` runs on request threads (not checked). It would kill procs while the kernel is alive.
- **D:** exact, but the kernel does not own its cgroup today (facts.md). It would need one `systemd-run --scope` per proc and a systemd user session. Good as an optional backend, wrong as the base.

## 2. Cases

- **Nested kernel killed, parent alive.**
  - R records `k1 stopped` as today, and R's log adds one line naming what is still alive under k1's root (`procs_under`).
  - `start k1`: k1 adopts each entry recorded `running` whose pid is alive with the right env. It stays `running` with the same `since`, so `--if-since` and aos-watch see one unbroken run.
  - k1 watches it through a pidfd and does the usual cleanup when it ends; `exit` is null.
  - `kill k1` or `rm --kill k1` while k1 is down: R sweeps what is alive under that root (`aos_kill.stop_kill` on pid plus start time). This is the level above doing its duty, and only when asked.
- **Top kernel killed.** The same adoption happens when `aos-boot` starts it. Above it is the person; `aos-shutdown` already lists leftovers.
- **Orphan ended while the kernel was down.** Unchanged: it starts again with the sleeping ones.
- **Registry off.** Unchanged: not adopted, not killed, since the kernel could never `start` them again. Added: the kernel's log names each live process with `AOS_KERNEL=K` at start. `new_id` already avoids existing roots, so there are never two on one root.
- **Grandchildren in their own session.** Not adopted; the proc is the pid we started. This gap already exists under a living kernel, because `terminate` signals one process group. Cheap improvement later: use `stop_kill` at the SIGKILL stage. The exact fix is D (`cgroup.kill`, `populated`).
- **Windows.** There is no `/proc/<pid>/environ`, so the env marker does not port. Use one named job object per proc, named from the root.
  - The restarted kernel opens it by name: membership is exact and `TerminateJobObject` is the kill.
  - A non-child's exit code is readable if a handle is open before it ends.
  - It must not set `KILL_ON_JOB_CLOSE`, or Windows is option C. I have not read `win-kernel/kernjob.py`; someone should check which it does today.

## 3. The bug (conclusion 2)

`kernreg.save` writes `pid` only for an entry with a `popen` that is `running`. So any save after `kill` on the sleeping orphan nulls the pid.

Smallest fix:

- Keep the loaded `pid` on the entry and write it back.
- Clear it only when `still_there` finds it gone, or a new launch replaces it.
- No spec change; one test replaying the facts.md sequence.

I would not swap `still_there` for `alive_under` in `launch`, though it is one line. It would make `start` refuse whenever a stray grandchild lives, which changes behaviour for aos-watch.

Hardening in the same step: store the start time beside the pid and compare it (`aos_kill.proc_id`). The registry is implementation-private and extra keys already pass `entry_why`.

## 4. What the words say

No new name is needed.

| Word | For an adopted orphan |
|---|---|
| `ls -l` | `running` |
| `ls -j` | `pid` present, `since` unchanged; after it ends, `exit` null (not known) and `by` as usual |
| `start` | the existing "is running, not stopped or sleeping" |
| `kill`, `sleep`, kernel stop | work as on any running proc: verify pid plus start time through a pidfd, SIGTERM to the group, 5 s, SIGKILL |

The group signal is safe because the proc is its own session leader, so pgid equals pid while it lives.

If the old process is alive but cannot be adopted (only `.sock` answers, pid unknown):

- `ls` keeps `sleeping`.
- `start` gives today's refusal.
- `kill` must exit 1 and say it is alive and was not killed. It must never exit 0 with the process running.
- The pid may be recoverable via `SO_PEERCRED` on `.sock`, then adopted normally.

The one place a new name would be needed is showing "k1 is stopped but N processes live under it" in R's `ls -j`. I propose a log line first and leave the key to the user.

To check: that aos-watch treats `exit` null with `by: self` as "ended on its own".

## 5. Steps

1. **Bug fix:** keep pid plus start time until verified gone. No visible change except that the second copy no longer starts.
2. **Honest kill:** `kill` or `sleep` on a non-running entry whose old process is alive really ends it, cleans the entries, then records. If it cannot, it exits 1. `impl.md:24` "The kernel never kills it" becomes "never on its own".
3. **Adopt at start:** a small Popen-shaped object (`pid`, `poll`, `wait`, `returncode` None) in a new module, so `watch`, `terminate`, `mark_ended` and `save` stay as they are. Rewrite `main-detail-restart.md` "When the kernel stops and starts again"; the registry-off bullets stay. Test: the facts.md run must end with `lr running`, `kill` ends it, and there is no second copy.
4. **Level above:** the log line at a kernel-proc's unclean end; `kill` and `rm --kill` on a down kernel-proc sweep under its root. I have not read what `rm --kill` does today if something is alive there; deleting the folder under live processes would be the worse bug.
5. **Later:** the registry-off log line; `stop_kill` in `terminate`; cgroup per proc as an opt-in backend behind one "who is alive on this root" function; Windows named jobs.

## 6. For the user

1. **Orphans by default: keep and adopt, or kill?** Recommend keep and adopt.
2. **Is an adopted orphan plain `running`, or a new state name?** Recommend `running`. The only difference is an unknown `exit`, which null already says.
3. **A kernel-proc is down and the level above is told `kill` or `rm --kill`: sweep what lives under it?** Recommend yes. It never happens automatically.
4. **Registry off:** leave them and say so in the log (recommended), kill at start, or adopt by scan?
5. **Show leftovers under a stopped kernel in the parent's `ls -j`?** Recommend yes, later; this needs a key name from the user.
6. **A per-proc "dies with its kernel" declaration** (the analogue of "declared temporary")? Recommend not now.
7. **A cgroup or job per proc by default?** Recommend opt-in on Linux and the default on Windows, where it is the only exact means.
