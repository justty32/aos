fable's round 1 draft for agent-ops-1222, sections 5–8 (split from fable-r1.md for size).

## 5. agent fork

As `fork(2)`: the child is a copy with a new id, the parent is unchanged, pending signals, timers and locks are not inherited, usage starts at zero.

- **Copied (the learned):** `system`, `history` with its compact summaries, `llm`, `llm_timeout`, `tools`, `descs`, `hooks`, `original`, `cwd_set`, the ext lists in the metas, `agent/media`.
- **Reset:** `n`, `groups`, `inbox`, `known`, `answers`, `heard`, `mail` and the spool, `goal`, `usage`, instance timers, status, log, `eca/session.json`, slot, a2a and steps files.
- **Shared:** the source (`src`), the install, the cwd unless `--cwd`.

History is cut at the last finished round (`groups` gives the indices). One entry is appended: "You are `<new id>`, forked from `<id>` at `<time>`; its mail and open messages are not yours." Parent paths inside history stay literal: memory, not config.

**Running parent:** allowed; save.json is a snapshot between steps, so no freeze as CRIU needs. **eca:** the learned part is the CLI transcript, outside aos, and two procs never share a session id. The child starts a new session with the recap the spec has for a lost session; a CLI session fork (facts show none) would replace the recap later.

**Shape.** Kernel word `fork <id> <new id>`: copies the instance (no sockets, state, log), registers it `stopped` with the same exec setup, writes `P/fork.json` `{from, at, keep, pending}`. `pending` lists the exts that must still reset their items; each does so at its first start and removes its name. The agent owns the save.json format; the kernel never edits it. Tool `aos-fork [--keep goal|timers] [--cwd D] [--no-start] <kernel> <id> <new id>` sets options and calls `start`. `original` is copied, so `src diff` and `src merge` work in the child.

## 6. How the three relate

- One vocabulary: the `ls -j` fields, `step.json`, the wait kinds, the copied/reset table (also what portable must carry).
- watch is top plus a policy: same rows, no probe of its own except `state`.
- With `--watch L`, top shows each proc's last watch record; gave up is a row state.
- A fork's child is an ordinary registry entry: top lists it, watch guards it.

## 7. Steps

1. `aos-top` over today's facts (read-only; save.json mtime as the clock).
2. Registry facts `since`, `exit`, `by`, `pid`.
3. `step.json` and `at` on messages.
4. `aos-watch` report only; then `--act` and notify.
5. `fork` for fsm agents; then eca with recap.
6. `spent` from `readings <format>` when the cost line lands.

## 8. Forks for the user

**F1. What fork copies.** (a) Recommended: history and settings; goal, mail, timers reset. (b) Settings and compact summaries only: lighter, loses recent detail. (c) All but mail: the child may redo the parent's open work.

**F2. Who restarts.** (a) Recommended: a one-shot `aos-watch` run by a timer; nothing must exist. (b) The kernel takes a restart policy per proc: faster, but policy enters the kernel. (c) A watchdog agent: can reason, costs tokens, can itself stall.
