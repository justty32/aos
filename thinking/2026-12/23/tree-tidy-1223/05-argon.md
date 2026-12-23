This file is Argon's review of 03-plan.md as it was in commit 788f29726 (words unchanged; the links are shortened to file:line).

## (A) Review

1. **Move races, two-on-one-instance, and deletion risk (`03-plan.md:89-94`).**
   - *No `--staging`*: `KN kernel exec --stopped --name b` (`:90`) leaves `b` startable on empty `NEW` (`proto9/lib/proc/kernel/kerncalls.py:191-195`); a third-party `start b` before `rename(2)` creates fresh state and races the move.
   - *Two on one instance*: Between `kill a` and `rename(2)`, a third-party `KO kernel start a` starts `a`; Linux `rename(2)` moves `OLD` -> `NEW` while `a` runs with `AOS_PROC_SELF=OLD`. If `aos-mv` crashes before `rm --kill a` and someone starts `b`, `proto9/lib/proc/kernel/kernlib.py:207` (`proto9/lib/proc/kernel/kernold.py:116-124`) checks only `NEW/.sock`, missing non-socket or booting procs and starting a second process on `NEW`.
   - *TOCTOU deletion*: `not lexists(OLD)` (`:93`) runs outside `KO`'s lock (`proto9/lib/proc/kernel/kerncalls.py:272-322`); anything recreated at `OLD` gets `shutil.rmtree`d.
   - *Fix*: Run `KN kernel exec --stopped --staging --name b.__mv`, `os.rename(OLD, b.__mv)`, then `KN kernel rename b.__mv b` (blocks `start` and clears `staging`, `proto9/lib/proc/kernel/kernrename.py:60`). Recheck `procs_under(OLD)` and `procs_under(NEW)` right after rename, and verify `OLD` is absent and `NEW` holds the moved inode before `rm --kill a`.

2. **Runbook data-loss traps for a tired operator (`03-plan.md:143-152`).**
   - `kernel kill $a` (`:145`) exits 1 when `a` is already `stopped` (`proto9/lib/proc/kernel/kerncalls.py:239-240`), training the operator to ignore exit 1 and miss a live-orphan refusal on `sleeping` (`proto9/lib/proc/kernel/kerncalls.py:244-247`) before `mv -T`.
   - `mv -T $OLD $NEW` (`:147`) checks neither same-device (cross-FS `mv` copies+unlinks, reintroducing silent letter loss, `01-summary.md:28`), nor `procs_under(OLD)`, nor empty `$NEW`.
   - `[ -e $OLD ]` (`:148`) is false for a dangling symlink (also check `[ -L "$OLD" ]`). Worst: `:152`'s bare recovery `KN kernel rm --kill $b` runs `shutil.rmtree(NEW)` (`proto9/lib/proc/kernel/kerncalls.py:322`); run after `mv` succeeded (e.g. when a later line failed), it permanently deletes the moved instance.
   - *Fix*: Check status before `kill`, assert same device (`stat -c %d`) and no live procs before `mv`, and guard recovery `rm --kill $b` with `[ -d "$OLD" ] && [ -z "$(ls -A "$NEW")" ]`.

3. **Direct `registry.json` reads and sub-kernel children (`03-plan.md:87-97`).**
   - `registry.json` folds `$AOS_HOME` in `target`/`cwd`/`nsopt` (`proto9/lib/proc/kernel/kernreg.py:13-14`, `:161-163`), which `kernexec.parse` rejects (`proto9/lib/proc/kernel/kernexec.py:60-65`, `proto9/lib/proc/ns/kernns.py:26`). When `KO` sets `{"registry":"off"}`, an old `registry.json` stays stale on disk (`proto9/lib/proc/kernel/kernreg.py:171-179`). Moving a sub-kernel (`:22`) wakes children whose `registry.json` still names `OLD` (`collect-abilities.md:80`).
   - *Fix*: Check `kernreg.registry_on` (refuse if off), read both registries via `kernreg.read` (unfolds `$AOS_HOME` and verifies full start facts on resume `:97`), and report sub-kernel children before `start`.

4. **`aos-refs --do` on running agents and `eca/slot` mismatch (`03-plan.md:57-71`).**
   - `agent llm set` checks only word 0 (`proto9/lib/agent/agentcalls.py:196-200`), not the target kernel path; reading `save.json` instead of live `X agent llm` (`:177-179`) risks clobber; updating a running eca clears `llm` hits while open screens keep the old `--eca-kernel` in `eca-run` argv (`collect-paths.md:7`, `proto9/lib/agent/eca/kernel/ecakhold.py:21`).
   - Line 60 restricts `eca/slot` to live pids, contradicting `:71`'s verification expecting all six stale slots (`collect-paths.md:6`: only `ops` had a live pid).
   - *Fix*: Read live `X agent llm`, verify `NEW` answers the expected domain, warn on open screens, and report all `eca/slot` hits (tagging live vs stale).

5. **Role links `K/kernel/srv/<role>` vs `--ns` sandboxes and dangling links (`03-plan.md:19-111`).**
   - `proto9/lib/proc/ns/kernns.py:105-131` resolves `<link>/.sock` at start and bind-mounts that static inode at `q`/`rq`. Repointing `srv/<role>` leaves running `--ns` callers pinned to the dead old socket until restarted (missed by trial d `:19`). A dangling link or stopped target raises `NsError` (`proto9/lib/proc/ns/kernnsplace.py:23`), and folder binds to direct-child procs fail `kept_away` (`:77`, `len(rel) < 4`).
   - *Fix*: Have `aos-refs` scan `P/ns/list.json` (`restart` class), document `--ns` restarts after role moves, and keep `srv/` on the owning root kernel.

6. **Dropping `kernel release`/`claim` vs Step 5 spec (`03-plan.md:30-31`, `:122-123`).**
   - Dropping them now is **right** to avoid a kernel swap, but Step 5 promises raw external `rename(2)` over `exec --stopped` in `proc/portable/main.md` despite private registry reads and no cross-kernel lock.
   - *Fix*: Keep them dropped for Steps 1–4, but defer the `proc/portable/main.md` cross-kernel move promise.

## (B) Proposals

1. Inside `aos-mv`, use `exec --stopped --staging --name b.__mv` -> `os.rename` -> `KN kernel rename b.__mv b` for atomic publication with zero kernel edits.
2. Call `kernreg.registry_on` and `kernreg.read` in `aos-mv` instead of custom JSON parsing.
3. Add `P/ns/list.json` to `aos-refs` (`restart` class) so `--ns` callers pinned to old bind-mounts are never missed.
4. In Step 4, keep `aos-top -q` non-fatal when `srv/eca-kernel` is absent in scratch or fresh trees.
5. Defer Step 5's `proc/portable` promise; ship only the `base/real.md` (`srv/` links) and `exec.md` (`--stopped` empty folder) notes now.

**build after the corrections** — the no-swap strategy (`aos-refs`, `aos-mv`, `kernel/srv/` links) is right, but the runbook's unguarded `rm --kill` recovery, missing `--staging`/inode/`kernreg.read` guards, `eca/slot` contradiction, and `--ns` bind-mount limits must be fixed before live use.
