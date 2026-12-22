Argon's Round 2 positions on P1-P10 of agent-ops-1222 and five catches in peers' R1 drafts.

# Agent Ops: Round 2 (Argon)

## Points that differ

**P1. How far along** -- combine `fable`+`argon`+`astra`. Mechanical activity: `fable`'s 1-line
`P/agent/step.json` + my `deadline` (`at`, `ids`, `round_at`, `steps`, `doing`, `doing_at`, `deadline`) --
machine-readable without parsing `agent/status` (Linux `/proc/<pid>/stat` precedent). Semantic progress:
`astra`'s opt-in `agent/progress.json` (`step`, `done`, `total`, `waiting`) later (`sd_notify(STATUS=...)`).

**P2. "Waiting on whom"** -- combine `astra`+`argon`. Default shows observed waits (`waiting:`/`parked:`/
`compacting:`, `eca/slot`, `a2a/waiting`, explicit `--queues`/`--attention`) + `progress.waiting`. Since
`from` is optional/unverified (`facts-agent.md:17`), never show `inbox`/`mail` `from` as confirmed waits
(at most opt-in `--edges` labeled `hint`).

**P3. What should be up** -- keep `argon` (matching `fable`'s policy rows). Explicit opt-in policy file
(unlisted = `never`, protecting ephemeral `sol2`..`sol9`), with `on-failure` (respects `kill`/`sleep`/exit 0)
and `always` (respects `kill`/`sleep`), enabled by the agreed `exit`/`by` facts (systemd precedent).

**P4. Stuck / running proc** -- combine `astra`+`argon`. Default for unresponsive/overdue procs and stalled
`waiting:` is report/notify only; never auto-retry a paid LLM round on age. Destructive `kill`+`start` is
opt-in per row (`restart_unresponsive:true`), gated on 2-3 failed probes (or `step.json` > `deadline+60s`)
AND conditional `kernel kill --if-pid` (`pidfd_send_signal` precedent) to prevent TOCTOU killing a new proc.

**P5. Watchdog state & runner** -- combine `astra`+`argon`. One small `flock`-serialized state JSON beside
the policy file (passed to `aos-top --watch-state FILE`, avoiding hardcoded `K/watch/` paths and unbounded
`watch.jsonl` growth). Default one-shot dry-run (`--act` to mutate), plus optional `--interval S`.

**P6. Whom to notify** -- combine `astra`+`argon`. Explicit `notify` in policy (`attention notify` for human
node, or `mail send` for window/agent). Persist incident state until recovery so failed deliveries retry
while delivered incidents never repeat.

**P7. Fork mechanism** -- keep `argon`+`astra`. Kernel adds generic `kernel exec --stopped` (reusable by
`portable`/rollback) and never parses `save.json`; `lib/agent/agentfork.py` (called by `aos-fork`) owns the
sanitization allowlist and writes a clean stopped child before start. `fable`'s lazy `fork.json` leaves
parent `usage`, `mail`, and `eca/session.json` on disk in an unstarted child, polluting `aos-top` and risking
session collision if an ext misses reset.

**P8. Running parent & history cut** -- combine `argon`+`fable`. Stopped/sleeping copied directly; running
uses `agent ctl pause -t 15` -> copy -> `resume` (instant when idle, avoids mid-write races; timeout exits 1
unless `--snapshot`). Adopt `fable`'s cut of `history` at the last completed round (`groups` indices).

**P9. Small fork details** -- `n`: move to `astra` (keep parent's `n` high-water mark so new IDs do not clash
with copied `history`). History note: move to `fable` (append `"You are <new>, forked from <old>..."`).
`--to-source`: defer to later optional flag. `cwd`: keep `fable`+`argon` (inherit parent's `cwd`, `fork(2)`).

**P10. User forks** -- Precedent settles: external tool vs kernel policy (`init`/runit + 12-20 rule),
`kernel exec --stopped` + agent-owned sanitization, standalone `aos-*` CLIs (`aos-boot`/`aos-blueprint`),
policy `notify`, and ECA recap session (`facts-fork.md:43`). Three real forks remain:
1. **Fork defaults**: **A (rec)** full retained `history` + learned `system`/`tools`/`hooks` (previewed,
   mail/goal/usage/timers reset); **B** compact summary + source-only `tools`/`hooks`.
2. **Watchdog scope**: **A (rec)** opt-in policy file (unlisted = `never`); **B** registry opt-out
   (`on-failure` for all exec procs except `by:kill`/exit 0).
3. **Hung running procs**: **A (rec)** notify-only default, opt-in `restart_unresponsive` (+ `--if-pid`);
   **B** auto-kill+restart on 2 failed probes or `step.json` > `deadline+60s`.

## Other catches in peers' R1 drafts

1. `fable-r1.md:14,49`: puts `user-state` in file `P/agent/status`, contradicting `facts-agent.md:8` (only
   the `agent status`/`state` requests append `user-state`).
2. `fable-r1.md:57 vs :74`: claims registry is the only list ("no second list"), yet line 74 forbids acting
   without a policy row.
3. `fable-r1.md:62-63`: auto-retrying stalled `waiting:` at 600s burns tokens on outages; assumes 1800s tool
   limit whereas fsm tools use 300s (eca CLI tools run inside the llm step).
4. `astra-r1.md:19,40,42`: default `top` sends `agent goal` + `agent tokens -j` RPCs per agent (32+ RPCs on
   the 16-agent live tree) when `save.json` already holds both (cacheable by `(mtime,size)`).
5. `astra-r1.md:57`: restarts even after clean `ctl stop` assuming registry lacks end cause; the agreed
   `exit`/`by` fields let `on-failure` respect `ctl stop`/`kill` without editing the watch list.
