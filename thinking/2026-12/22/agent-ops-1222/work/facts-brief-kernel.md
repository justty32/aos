Fact brief for sol (kernel and supervision side, feeds the watchdog design) of line agent-ops-1222.

# Facts: kernel, proc lifecycle, boot (for a watchdog)

Read `thinking/2026-12/22/agent-ops-1222/work/facts-brief-common.md` first. Output: `thinking/2026-12/22/agent-ops-1222/work/facts-kernel.md`.

Files: `proto9/spec/proc/kernel/` (readme.md, main.md, main-restart.md, main-detail-restart.md, impl.md, log.md, ls.md), `proto9/spec/proc/readme.md`, `proto9/spec/proc/main.md`, `proto9/spec/proc/pause.md`, `proto9/spec/proc/log.md`, `proto9/lib/proc/kernel/aos-boot`, `proto9/lib/proc/kernel/kerntop.py`, `proto9/lib/proc/kernel/kernclean.py`, `proto9/tool/blueprint/aos-blueprint` and `aos_blueprint_run.py`, the folder `~/repo/aos-private/chores-wsl/` (list it; read its hook and timer files).

Questions:
1. Proc states: the full list (`running`, `stopped`, `sleeping`, …), where each is stored (files), what `ls -l` and `ls -j` print.
2. When a proc's process dies on its own (crash, exit), does the kernel notice? When and how (wait, poll, on next request)? What state is recorded, is the exit code or reason kept anywhere?
3. `start`, `sleep`, `wake`: exact meaning. What the kernel does to each state when the kernel itself starts again (which procs come back by themselves).
4. Does anything restart a proc automatically today (any restart policy, retry count, backoff)? Quote the text if it says "no".
5. `aos-boot` and `aos-shutdown`: what they bring up and take down; nested kernels: does starting the top kernel bring up the kernels under it and their procs?
6. Blueprint: what a blueprint describes, what `aos-blueprint` build/read-back does; is it usable as "the list of what should be up"?
7. How can an outside program tell a proc is alive and answering vs alive but stuck (the `.sock`, any ping/status request at proc level, `ctl` words in proc spec)?
8. Logs: where a proc's log goes, what the kernel writes in it (starting, stopped…), the kernel's own log.
9. chores-wsl: what its timers and `timer_failed` hook do, as a hand-made watchdog example.
