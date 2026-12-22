Argon's R1 draft for agent-ops-1222: shared state layer, agent top, watchdog, and agent fork.

# Agent Ops: top, watchdog, fork (Argon, R1)

## 1. Summary

Following Plan 9 `/proc`, every aos proc is an inspectable folder under its kernel. Two additive facts
(active round phase/deadline in `agent/status`; exit code and stop cause in `registry.json`) tie three
optional tools with no central daemon: **`aos-top`** (read-only state, waits, progress, spend),
**`aos-watch`** (opt-in patrol/loop with backoff and one-shot notify), and **`aos-fork`** (cloning learned
state into a new identity via `kernel exec --stopped`).

## 2. Shared facts layer

**Already exposed (file reads, unchanged)**: `K/kernel/registry.json` (`id`, `kind`, `status`, `target`,
`cwd`, `log`, `env`, `ns`, `pid`); `P/state`, `P/meta.json`, `P/agent/meta.json`; `P/agent/status`
(`compacting:`/`waiting:`/`parked:`/`warning:`); `P/agent/save.json` (`goal`, `usage`, `groups`, `inbox`,
`history`, `mail`, `system`, `tools`, `descs`, `hooks`, `original`, `llm`); `P/eca/{slot,busy,session.json,
usage.jsonl,a2a/waiting}`; opt `U/attention/items/*.json`.

**Smallest additions (3 file-level facts)**:
1. **`P/agent/status` `round:` line** (file, `agentround.py` on step change): while `busy`, emit
   `round: <ids> <phase> since <UTC> [deadline <UTC>]` (`llm`, `tool <name>`, `hook <name>`). Today `sol7`
   prints only `busy` (`live-snapshot.md:41`).
2. **`K/kernel/registry.json` & `ls -j` exit fields** (file/existing req, `kernlib.py`): `last_exit`,
   `stopped_by` (`kill|sleep|self|crash`), `started_at`, `ended_at`. Today `ctl stop` and crashes both
   record `stopped` (`facts-kernel.md:22`).
3. **`K/watch/state.json`** (file, opt, written by `aos-watch`): `restarts`, `last_restart_at`, `state`
   (`ok|backoff|fatal`), `notified_at` (read by `aos-top`).

## 3. agent top (`aos-top`)

**Row model (file reads by default; zero RPCs so wedged procs never block):**
- `proc`, `kind` (`agent-fsm|agent-eca:<cli>|kernel|other`), `proc_state`, `stopped_by`, `last_exit`, `up`
  (`registry.json`, `P/state`, `meta.json`, `eca/session.json`).
- `agent_state`, `phase`, `phase_sec`, `deadline` (`P/agent/status`, ~100 B).
- **`waiting_on`** (observed only): `llm:<reason>` (`waiting:`/`round: ... llm`), `eca-slot:<cli>`
  (`eca/slot` waiting or `a2a/waiting`), `tool:<name>`/`hook:<name>`, `parked:<reason>`, `compact`,
  `inbox:<n>`, `human:<id>` (opt `--attention <U>` reading `U/attention/items/*.json`). Opt `--queues`
  queries `llm`/`eca-kernel` `queue`; `--mail` checks unreplied `--keep` sent mail.
- **`progress`**: `goal_status`, `goal_rem` (`reminders/nudges`), 1-line `goal`, `groups` counts, `inbox`,
  `history_len`, `calls`, `ctx` (`usage.last.ctx`/`in`), `unread_mail` (`save.json` cached by `(mtime,size)`
  on refresh; `alt` is 516 KB).
- **`spent`**: raw `llm.tokens/1` from `save.json` `usage.total` (`calls`, `known`, `in`, `out`,
  `cache_read`) + CLI `total_cost_usd` (`eca/usage.jsonl` tail). Opt `--money <price.json>` converts via
  `aosstat.ops` (`resource-framework-1222/design.md`), reporting `missing`/`no_conversion`; no 2nd ledger.
- `watch`: `restarts`, `watch_state` from `K/watch/state.json` if present.

**Shape**: standalone read-only `proto9/tool/top/aos-top` (like `aos-blueprint`; keeps kernel/agent small).
Precedent: Plan 9 `ps` + `top -b -n 1`. Walks nested kernels (`--depth N`, `--agents-only`, opt `--probe`
`state` RPC). Default: one-shot table; `-j`: JSONL (AI-first); `-w [SEC]` (2s): ANSI refresh screen.

## 4. watchdog (`aos-watch`)

**What should be up**: (1) Boot: `aos-boot` starts top kernel whose `wake_all` wakes `sleeping`/cut-off
`running` children down nested kernels (`facts-kernel` S3/S5); opt `--boot <blueprint.py>` runs idempotent
`aos-blueprint build` first. (2) Opt-in `K/watch/policy.json` (like `limits.json`; precedent: systemd
`Restart=on-failure`/`StartLimitBurst`, supervisord `autorestart=unexpected`, OTP intensity):

```json
[{"proc":"repo-aos/tg","restart":"on-failure","max_restarts":5,"window_sec":600,"backoff_sec":[5,15,60]},
 {"proc":"repo-aos/chores","restart":"always","max_restarts":3,"window_sec":600,"probe_timeout":5}]
```

Unlisted -> `never`. `on-failure` restarts `stopped_by=="crash"` or hung (never `kill`/`sleep`/`self`);
`always` also restarts `self` (still respects `kill`/`sleep`).

**Dead vs stuck (LLM-aware)**: *Dead* = `stopped` matching rule, or `running` with gone `pid` (`ESRCH`).
*Stuck* = (a) `aos req P state` fails/times out (>5s) **2x**; (b) `agent/status` `round:`/`compacting:`
past `deadline + 60s`; (c) non-agent failing opt `probe` 2x. **Never stuck**: `idle`, `paused`, `parked`,
or `busy` within `deadline` (10800s on eca). `waiting:` (stalled LLM) defaults to notify-only
(`on_stall:"notify"`), not restart.

**Restart, backoff, notify**: dead -> `kernel start`; stuck -> `kernel kill` then `start`. Stepped
`backoff_sec` (`[5,15,60]`); past `max_restarts`/`window_sec` sets `fatal` in `K/watch/state.json`, stops
retrying, and calls `notify` (`attention notify` or `mail send`) **once** (path, cause, attempts, `P/log`
tail). `notified_at` suppresses repeats until healthy `stable_sec` (60s) or cleared.

**Runner & limits**: `proto9/tool/watch/aos-watch` runs `--once` (`chores` timer/cron) or `--interval 15`
(under top kernel or host OS). Host OS (`systemd --user`/WSL startup; `init`/runit) runs `aos-boot` and
watches `aos-watch` -- no 2nd aos daemon. Never touches `added` procs, `save.json`, `rm`, or `kill`/`sleep`.

Sections 5–8 continue in [argon-r1b.md](argon-r1b.md) (split for size).
