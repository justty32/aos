argon's round 1 draft for agent-ops-1222, sections 5–8 (split from argon-r1.md for size).

## 5. agent fork (`aos-fork`)

Precedent: Unix `fork(2)` (copy state, new identity, parent untouched) + `portable`. **What it learned**
(`facts-fork.md` S2-S4): `save.json` `history` (with compacts), `system`, `tools`, `descs`, `hooks`, `llm`,
`llm_timeout`, `cwd_set`, `original`, `agent/media/`, `meta.json`/`agent/meta.json` (exts), `eca/claude/`
memory.

- **Copy**: learned state above; inherit `target` (`S`), `cwd`, `env`, `ns` (keeps `updatable` `src merge`
  via `original`). Write `P/agent/forked_from.json` (`parent`, `at`, `mode`).
- **Reset/omit**: transient (`groups`, `inbox`, `known`, `answers`, `heard`, `n`, `.sock`, `state`, `status`,
  `log`, `.lock`); identity/usage (`mail`, `mail/spool/`, `usage`, `eca/usage.jsonl` -- no double-counted
  spend); `goal` and `agent/timer/list.json` (opt `--keep-goal`/`--keep-timers`).
- **FSM vs ECA**: FSM forks are exact. For ECA, **omit `eca/session.json`**, `slot`, `a2a/`, `steps/`,
  `mcp.json`, `settings-llm.json` (copying `session.json` lets parent & child `--resume` and corrupt one
  session). Child opens a fresh CLI session seeded from copied `history` via eca's recap (`facts-fork.md:43`)
  and regenerates `mcp.json`; `aos-fork` reports this.
- **Paths & live parents**: `$AOS_HOME/` paths are folded (`kept_paths`); old `history` speaker paths stay
  literal; warn if tool/hook points inside parent's folder. Live parent: `agent ctl pause -t 15` -> copy ->
  `resume` (if we paused it); timeout exits 1 unless `--snapshot`.
- **Command & kernel primitive**: `proto9/tool/fork/aos-fork <parent> <dest_kernel> --name <id> [--stopped]
  [--keep-goal] [--keep-timers] [--snapshot] [--to-source <dir>]`. Uses **`kernel exec --stopped`** to
  register an empty instance without launching; `aos-fork` writes sanitized files then runs `kernel start`.
  `--to-source <dir>` freezes learned state into a portable source `S_new`.

## 6. How the three relate

Shared read-only `proto9/lib/proc/procview.py` feeds `aos-top` and `aos-watch`; `aos-watch` writes
`K/watch/state.json` for `aos-top`. `aos-fork` resets `usage`, writes `forked_from.json`, reuses
`portable`/`updatable` (`original`), and adds `kernel exec --stopped`.

## 7. Steps (read-only first)

1. **`aos-top` v1 (read-only)**: `procview.py` + `aos-top` (`-j`, table, `-w`) on today's files.
2. **Two facts**: `round:` in `agent/status` + exit fields in `registry.json`/`ls -j`.
3. **`aos-watch` + boot**: `--policy`, `--once`/`--interval`, `state.json`, notify, `aos-top` col,
   `systemd --user`/WSL boot examples.
4. **`kernel exec --stopped` + `aos-fork`**: FSM exact, ECA recap, `--to-source`.
5. **Cost hook**: `aos-top --money <price.json>` via `aosstat.ops`.

## 8. Forks for the user

1. **Fork mechanism**: **A (rec)** instance fork via `kernel exec --stopped` (+ `--to-source`):
   keeps `updatable`, aids `portable`; +1 kernel flag. **B** source-only: no kernel change; dupes `S`.
2. **ECA session**: **A (rec)** omit `session.json`, seed via `history` recap: safe on all 4 CLIs,
   drops CLI-private turns. **B** native clone: keeps Claude turns, fragile, no `agy`.
3. **Watchdog scope**: **A (rec)** opt-in `policy.json` (default `never`): protects one-shot workers.
   **B** auto-watch all `exec` procs `on-failure`: zero config, may restart crashed one-shots.
4. **CLI placement**: **A (rec)** standalone `aos-top`/`aos-watch`/`aos-fork`: spans kernels/cost,
   keeps kernel small. **B** `kernel top|watch|fork`: couples kernel to `save.json` and attention.
