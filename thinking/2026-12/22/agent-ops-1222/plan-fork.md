Steps 7a and 7b of the agent-ops-1222 plan (agent fork), split from plan.md for size; the ground rules in plan.md apply.

# Plan, part 2: agent fork

← [plan.md](plan.md)｜design [design-fork.md](design-fork.md)

## Step 7a. `aos-fork` for fsm agents

Useful alone: one command makes a new agent with what another learned (history, summaries, system, tools, hooks, media), the way sol was made by hand on 12-21 but keeping its memory.

- Kernel: `exec --stopped [--like <id>] [--cwd DIR] [--staging]` (spec `spec/proc/kernel/exec.md`, `rename.md`; code `kernexec.py`, `kerncalls.py` `c_start` refuses `staging`, `kernrename.py` clears it, `kernreg.py` keeps it). Tests in `spec/proc/kernel/test/`.
- Agent: spec `spec/agent/fork.md` (+ `readme.md`, `index.md`): the copied/reset table, `forked`, the notice; `lib/agent/agentfork.py` (refuses non-empty `groups`/`inbox`; copies referenced media and rewrites paths; FSM `--recap` writes one summary entry); one helper for the effective system text used by `run_round` and compact; timer export (definitions only, one-shots dropped, `next` left out and filled by `timerproc` `load` at the child's first start).
- `lib/agent/fork/aos-fork`: preview, `--apply` (`exec --stopped --like --staging` as `NEW.forking`, write, `rename`; NEW at most 56 chars), `--start`, `--cwd`, `--recap`; eca parents refused in this step.
- Tests `test/misc/p-fork.sh`: fork an idle fsm agent with compacted history and an image: child answers from that history, its media paths are its own, own mail, zero usage, timers not overdue, parent's files unchanged byte for byte; busy parent refused; a failed write leaves `NEW.forking`, which `start` refuses.

## Step 7b. eca forks with `--recap`

Useful alone: eca agents (Claude, agy…) can be forked too, through a recap into a fresh CLI session.

- `aos-fork` on an eca parent requires `--recap FILE`; writes `P/eca/fork-recap.txt` and the `eca/claude/` memory; never `session.json`. `eca-llm` prepends the file on the first fresh turn and unlinks it once `session.json` is saved; the system-text helper also feeds `eca open`. Providers without this path refuse.
- Tests: eca parent without `--recap` refused; with it, the first turn's prompt carries the recap and the file is gone after the session id is saved (scripted CLI stub, no paid model).
