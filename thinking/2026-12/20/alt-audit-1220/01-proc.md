Audit item 1 of alt-audit-1220: where the proc/kernel/hook/ns code under proto9/lib/proc does something the English spec in proto9/spec/proc forbids or misses one of its "must" rules.

# 01 — proc, kernel, hook, ns: code against spec

Scope: `proto9/lib/proc/{proclib.py,kernel/,hook/,ns/}`, `src/kernel/.exec` (a link to `lib/proc/kernel/kernel`), `aos-boot`, `aos-shutdown`. Nothing was run; every finding comes from reading the code path end to end.

## HIGH

### H1. Two `start`/`wake` calls on one proc at the same time run two processes on one instance
- Spec: `spec/proc/kernel/main-restart.md:67` "`start` or `wake` on a running proc … returns a non-zero exit code"; `kernel/rename.md:35` "One proc does one thing at a time"; `kernel/main-detail.md:15` (`start` on `running`: Fails).
- Code: `lib/proc/kernel/kerncalls.py:63-72` `hold()` (called at `:91`) only counts the proc as busy (only `rename` reads that count). It does not keep other calls out. `c_start` (`:165`) and `c_wake` (`:172`) check `e['status']` outside the lock. `kernlib.py:154-212` `launch()` never checks the status again under `self.lock`. Its only guard is `kernold.still_there(proc, e.get('pid'), …)` (`:173`), but `e['pid']` is never set for a process started in this run (only `kernreg.save` writes a pid, and only to disk). So the guard sees only a `P/.sock` that already answers, and the first target has not opened it yet.
- What happens: client A and client B both send `kernel start x` while x is stopped. Both pass the status check. A's `launch` runs Popen and lets go of the lock. B's `launch` takes the lock and finds no live sock, so it runs Popen too. Both calls return 0. `e['popen']` now points at B's process, so `kill`/`sleep` reach only B and A is orphaned. A's `watch` thread (`kernlib.py:241-246`) cleans up without checking which process it belongs to. When A ends, that cleanup deletes the `P/.sock` and `P/state` of B, which is still running. B's `serve` had already unlinked and re-bound the `.sock` that A was listening on.
- The same race happens at boot: `kernel:83-88` opens `K/.sock` before `k.wake_all()`. `aos-boot` returns as soon as `state` answers. A script that runs `aos-boot && aos req R kernel wake x` therefore races `wake_all` (`kernlib.py:105-118`) on x.
- A smaller window of the same kind: `c_kill`/`c_sleep` (`kerncalls.py:177-204`) write `status` again after `terminate()` returns. A `start` that runs between `watch` marking the proc `stopped` and that write gets a running process recorded as `stopped`.
- Confidence: verified by reading.

## MED

### M1. `kernel kill` still in flight when the kernel stops: the proc is recorded `sleeping` (woken at the next boot), and the kill reply can be cut off
- Spec: `kernel/main-restart.md:27` "After `kill`, it records `stopped`"; `proc/main.md:24` "answer the pending calls … so no caller gets a 125 without an end frame".
- Code: `kerncalls.py:198-203` sets `ending='stopped'` and blocks in `terminate()` for up to 5 s. `kernlib.py:120-143` `shutdown()` waits only 1 s for replies (`stop_serving_all(…, 1)`). It then takes every entry still marked `running`, including the one being killed, sets `ending='sleeping'`, and saves `sleeping`. `watch` (`:249`) writes whatever `ending` holds at that moment. `kernel:92-94` then returns and the interpreter exits. The serving threads are daemon threads (`aosserve.py` `serve`), so the `kill` thread's own `status='stopped'`, its `save()` and its end frame may never happen.
- Example: `kernel kill x`, where x takes 3 s to stop, followed 0.5 s later by `R ctl stop`. The registry ends up with x `sleeping`, `aos-boot` wakes x again, and the kill caller can get the connection closed with no end frame.
- Confidence: verified by reading. The thread ordering is not deterministic.

### M2. A kernel told to stop while `wake_all` runs at its start keeps waking every proc before it stops
- Spec: `kernel/main-detail.md:57` (a proc that is itself a kernel gets long enough "to kill those under it and then end"); `proc/main.md:27` "Once it starts stopping, it accepts no new calls".
- Code: `kernel:81-90`. SIGTERM and `ctl stop` only set `top.done`. The main thread is inside `k.wake_all()` (`kernlib.py:105-118`), which starts each sleeping proc in turn, each `launch` waiting up to 0.8 s. Nothing in that loop checks `top.done`, and `k.closed` is only set later in `shutdown()`. `state` keeps saying `running` and `K/.sock` keeps taking calls until every proc has been woken.
- Example: kernel K2 (a proc under the top kernel) has 30 sleeping procs whose targets take more than 0.8 s to open `.sock`. The level above sends `start K2` and then `kill K2`. K2 needs about 24 s to wake all 30 before it starts stopping. The parent's `KERNEL_WAIT=20` (`kernlib.py:21,269-271`) ends, and `killpg` kills only K2's own process group. The woken procs, each in its own session, keep running unmanaged. K2's registry still says `running`, and its `watch` cleanup never ran.
- Confidence: verified by reading.

### M3. proclib procs keep their `.sock` open and accept new calls for the whole time they are stopping
- Spec: `proc/main-detail.md:13` "When it starts stopping, it first removes its own entries that accept requests (for example `X/.sock`) … A call that comes after that cannot connect"; `proc/main.md:27`.
- Code: `lib/proc/proclib.py:102-113` `stop()` writes `stopping` and calls `stopping_now()`, but it never calls `L.stop_listening` (`aosserve.py:247`). The entries go only in `run()` (`:141-143`), after `wait_done()` returns. In `llmkpart.py:143-146`, `wait_done()` waits for the whole queue, so a model call can hold it open for minutes. The agent does this step (`agentctl.py:27`), but `llm-kernel`, `webchat` and `eca-kernel` all use proclib and none of them overrides it.
- Example: `L ctl stop` with one model call in flight. Until that call ends, `L/.sock` and `L/llm/.sock` still accept connections. A new `L llm …` connects and gets the domain's own "stopping" exit 1, when it should get the caller-side "cannot connect" code.
- Confidence: verified by reading.

### M4. A proc shut in without `"ps"` can leave processes running after it ends or is killed
- Spec: `proc/ns/main.md:148` "What starts it can kill it and its entire process tree inside"; `:149` "When the target ends, kill remaining processes inside"; `ns/kernel.md:53` (kill/sleep/kernel stop: "kill the proc and its entire process tree inside").
- Code: `lib/proc/ns/ns-run:47` starts bwrap in a process group of its own (`process_group=0`). The kernel's forced kill is `L.killpg(p)` on ns-run's group (`kernlib.py:271`, `aoskill.py:25`), which holds only ns-run. bwrap's `--die-with-parent` (`nsbwrap.py:109`) then takes down bwrap and the program, but not the program's children. ns-run's own clean-up, `os.killpg(p.pid, SIGKILL)` on bwrap's group (`ns-run:105-109`), runs only when ns-run itself lives on. It never reaches anything that left that group (setsid: a `screen`, a daemonizing CLI). Without `--unshare-pid` nothing else covers these processes.
- Example 1: a list `{"fs": {...}}` with no `ps`, and a target that forks a child and ignores SIGTERM. After 5 s `kill` SIGKILLs ns-run. The program dies, the child keeps running inside the sandbox, and the kernel records `stopped`.
- Example 2: the same target with a child that ran `setsid`. It survives even a normal end of the target.
- Confidence: verified by reading (bwrap's `--die-with-parent` semantics as documented).

## LOW

### L1. `exec`/`start`/`wake` with ns can miss the one-second reply, and they block every other kernel call while they run
- Spec: `kernel/main.md:41` "The reply must finish within one second, measured from when the caller starts writing".
- Code: `kernlib.py:180`. `kernns.plan` runs under `self.lock`. The first time a kernel uses a list with ns it runs probes from there: `nsbwrap.py:59` (`systemd-run --user --scope … python`) and `:75` (`bwrap … python`), each with `PROBE_WAIT=10` s. Only after those does the 0.8 s wait for `P/.sock` start (`:220`). The 0.8 s budget from `impl.md:11` is measured from that point, not from the request.
- Confidence: verified by reading. The timing was not measured.

### L2. A start that fails after ns planning has already rewritten `P/ns/list.json` and emptied `P/ns/tmp`
- Spec: `proc/ns/main-detail.md:110` "On failure, start nothing and leave nothing half done."
- Code: `kernns.py:128-130` (`fresh_tmp`, `write_record`) run inside `plan` (`kernlib.py:180`). Then `kernlib.py:189-194` can still refuse the log, for example when `P/log.txt` has become a symlink, and return 1. A start without ns likewise deletes the old record first (`kernnsrec.drop_record`) before anything that can still fail.
- Confidence: verified by reading.

### L3. A hook cannot take its name from a target file whose name has a `.`
- Spec: `proc/hook/main.md:37` "The name is taken from target's file name. A name clash within the same event causes failure".
- Code: `lib/proc/hook/prochook.py:121-123` checks the name against the event-id pattern `[A-Za-z0-9_-]`.
- Example: `L llm hook before_call add /opt/guard.sh` exits 2 with "bad hook name "guard.sh" (give --name)".
- Confidence: verified by reading.

### L4. A blocking hook's reason includes its stderr
- Spec: `proc/hook/main.md:90` "When a hook blocks, its stdout is the reason".
- Code: `prochook.py:173` calls `L.run_capture` without `stderr=`. The default is `stderr=subprocess.STDOUT` (`aoscaller.py:26`), and `gate()` returns that joined text as the reason (`:229`).
- Confidence: verified by reading.

### L5. A hooks file that cannot be read silently drops every hook, and the next `add` overwrites it
- Spec: `proc/hook/main.md:40` (flags "kept with the hook, across restarts"). Blocking hooks are the guard on `before_` actions.
- Code: `prochook.py:33-39`. On `OSError`/`ValueError`, `self.hooks = {}` with no log line. `hooks_save()` on the next add or rm then writes over the old file. After a hand edit that breaks the JSON, `before_call` hooks stop blocking and nobody is told.
- Confidence: verified by reading.

### L6. Top kernel: for up to 0.2 s after `ctl stop`/SIGTERM it still says `running` and still starts procs
- Spec: `proc/main.md:36` ("once the proc starts stopping, it is `stopping`") and `:27`.
- Code: `kerntop.py:91-93` and the signal handlers only set an Event. `kernel:89-92` polls it every 0.2 s before `set_state('stopping')` and before `shutdown()` sets `closed`. A `kernel exec` in that gap starts a proc, which is then put to sleep straight away.
- Confidence: verified by reading.

## Unverified leads

- `rm --kill x` while a `start x` is in flight: `c_rm` (`kerncalls.py:206-232`) does not take `hold` or check busy. If it removes the entry first, `launch` raises `KeyError` at `self.procs[pid_]` (`kernlib.py:160`), and the reply is "internal error: KeyError(...)" instead of an English refusal.
- The 20 s wait (`KERNEL_WAIT`) is the same at every depth. A kernel-type child that itself ignores SIGTERM for a long time can push a nested chain past its parent's 20 s, and then the inner procs are left unmanaged. Not built or timed.
- `prochook` does not enforce "-b only on `before_` events" (`hook/main.md:81`). Today both users (`llm`: `before_call`; `webchat`: `before_send`) only have `before_` events, so this is latent.
