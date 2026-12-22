This brief records proc lifecycle, kernel supervision, boot, blueprints, and chores-wsl timers.

Paths are relative to `proto9/` unless noted; K is a kernel endpoint and P is `K/kernel/procs/<id>`.

## 1. Proc states and listings

- `P/state`: `running` or `stopping` on the first line; absent after exit. The kernel records exec children as `running`, `stopped`, or `sleeping` in `K/kernel/registry.json` (0600, with PID for a running child), unless `K/kernel/conf.json` sets `{"registry":"off"}` (memory only). Added procs are linked at P and listed as `added`; their actual state is not tracked. (`spec/proc/main.md`, "state"; `spec/proc/kernel/main-restart.md`, "Registry list and state"; `spec/proc/kernel/registry.md`; `lib/proc/kernel/kernreg.py`, `save`.)
- `ls` lists IDs, including stopped/sleeping. `-l`: `id<TAB>status<TAB>target`. `-j`: one JSON object per line with `id`, `kind` (`exec`/`add`), `status`, `target`; optional `cwd`, `log`, `env` (sorted names only), and `ns` in this implementation. Neither prints PIDs or exit codes. (`spec/proc/kernel/ls.md`; `lib/proc/kernel/kerncalls.py`, `ls_json`; `live-snapshot.md`, "kernel ls -l", "small files".)

## 2. Exit detection and records

- A watcher thread calls `Popen.wait()` for each exec child, independent of requests. It removes leftover request entries at P and one level down (not under `P/kernel/procs`) and `P/state`, then records `stopped` on self-exit/crash or `sleeping` on sleep/shutdown. The instance stays. Added procs are not watched or cleaned up. (`lib/proc/kernel/kernlib.py`, `launch`, `watch`; `spec/proc/kernel/main-detail-restart.md`, "Cleanup when a proc ends".)
- The kernel's own log, if enabled, records the return code; the registry stores neither exit code nor reason. Early exit fails `exec` with status/signal and no listed proc; early exit during `start`/`wake` leaves a stopped entry. (`lib/proc/kernel/kernlib.py`, `watch`, `launch`; `lib/proc/kernel/kernreg.py`, `save`; `spec/proc/kernel/main-detail.md`, "target exits right after start".)

## 3. Start, sleep, wake, and kernel restart

- `start` reruns a stopped or sleeping exec proc with the same ID, instance, and exec setup. `sleep` terminates a running proc like `kill` but records `sleeping`. `wake` starts only a sleeping proc. None applies to added procs. Standard termination sends group SIGTERM, then SIGKILL after 5 s if still alive (20 s for a proc with a real `kernel/` directory). (`spec/proc/kernel/main-restart.md`, "Starting again"; `spec/proc/kernel/main-detail.md`, "Success and failure"; `spec/proc/kernel/impl.md`, "kill lets it stop itself first".)
- Clean shutdown puts running exec children to sleep. Startup tries sleeping entries and those still marked running after a cut-off, not stopped or added entries. A surviving old process is neither duplicated nor killed; its entry stays sleeping and the failure is logged if enabled. With persistence off, earlier instances stay on disk but none are known or woken. (`spec/proc/kernel/main-detail-restart.md`, "When the kernel stops and starts again".)

## 4. Automatic restart policy

- "A proc that ends by itself (`ctl stop`, a crash) is also recorded as `stopped`." Startup wake is a single pass. Crash restarts, retry counts, and backoff were not found in `spec/proc/kernel/main-restart.md` ("Each proc's state") or `lib/proc/kernel/kernlib.py` (`watch`, `wake_all`).

## 5. Boot, shutdown, and nested kernels

- `aos-boot` starts the top kernel in the background and waits for `state` to reply `running` (15 s nominal). `aos-shutdown` asks for `ctl stop`, falls back to SIGTERM, waits up to 30 s, and reports survivors without force-killing them. Both default to an existing `~/aos/run/root`. (`lib/proc/kernel/aos-boot`, `lib/proc/kernel/aos-shutdown`, usage and `main`.)
- The top kernel serves `state` before `wake_all`, so boot success does not confirm descendant readiness. Each nested kernel that wakes runs its own wake pass; a stopped kernel does not start and one with persistence off wakes no prior children. (`lib/proc/kernel/kernel`, startup; `spec/proc/kernel/main-detail-restart.md`, "A kernel under a kernel".)

## 6. Blueprint

- A Python blueprint lists intended proc IDs and exec targets, optional source definitions, cwd, env, extensions, initial goals and mail. `build` checks first, creates missing sources and starts missing procs parent-first. It stops at stopped/sleeping entries and does not replace existing procs. (`tool/blueprint/aos_blueprint.py`, `Src`, `Proc`, `Blueprint`; `tool/blueprint/aos_blueprint_run.py`, `check`, `_level`.)
- `read` emits the observed registry shape from `kernel ls -j` and metadata, not a list of what should run. It includes stopped/sleeping exec entries but not descendants of stopped/sleeping kernels. It omits added procs, env values, and runtime changes such as goals and timers. (`tool/blueprint/aos_blueprint_read.py`, docstring and `_level`.)

## 7. Alive versus answering

- `.sock` existence, `P/state`, and registry `running` do not prove a request completes. A complete `state`/`status` reply within a caller timeout shows responsiveness; `aos-boot` probes this way. Failure alone does not distinguish death from a stall or startup. The old-process check uses a saved live PID with matching `AOS_PROC_SELF`, or a socket connection. (`spec/base/req/main.md`, "Exit codes and frames"; `lib/proc/kernel/aos-boot`, `wait_state`; `spec/proc/kernel/impl.md`, "When the kernel stops and starts again".)
- Proc `ctl`: `stop`, optional `pause`/`resume`; `agent ctl` is separate. No proc ping was found in `spec/proc/main.md`, `spec/proc/pause.md`, or `lib/proc/kernel/kerntop.py`.

## 8. Logs

- `--log` appends stdout/stderr to `P/<name>` (0600); without it, output goes to `/dev/null`. Before startup the kernel trims a log over 1 MiB to the last 64 KiB at a line boundary and writes `<time> kernel: starting <target>`; no child-log end line. `P log` finds `log`/`log.*`. The kernel's own log records child start, exit and state, and kernel shutdown. Top-level `--log` writes `K/<name>`; nested kernels use the parent's setup. (`spec/proc/kernel/log.md`; `lib/proc/kernel/kernlib.py`, `launch`, `watch`, `shutdown`; `live-snapshot.md`, "a proc log (fable)": child `stopped` lines and a kernel start separator.)

## 9. chores-wsl timers

- `~/repo/aos-private/chores-wsl/agent/timer/timers.json`: `morning` runs repo-check with tree/local URL daily at 08:00 (missed once, 180 s timeout); `wrapup` runs repo-check daily at 16:30 (skip, 120 s); `scratch` runs scratch-sweep every 7 days at 08:05 (once, 120 s). Each writes a report and names the window as mail destination.
- `agent/hooks/timer_failed/notify/mail-window` in that source mails the configured window on topic `chores` with the timer name and exit code or "could not be called". It does not restart procs. Timers do not retry failures or wake their own stopped agent. (`spec/agent/timer/main.md`, "Failure", "It cannot wake itself".)
