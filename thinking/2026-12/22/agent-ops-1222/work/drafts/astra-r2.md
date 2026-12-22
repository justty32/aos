I recommend combining mechanical activity with reported progress, supervising explicit services only, and publishing a fork only after its inherited state is safe to start.

## Positions

**P1. Combine argon and astra.** Add `round:` to `agent/status` for phase, elapsed time and actual deadline; optional `agent progress set` for task milestones and declared dependencies. One measures execution, the other completion. No separate step clock or inferred percentage.

**P2. Keep astra.** No `from`-based wait edge, even weak. An asynchronous `say` and a blocking `ask` can leave indistinguishable recipient records. Show reported waits and observed queue/attention waits separately; unanswered messages may be displayed as messages, not dependencies.

**P3. Move to argon.** Explicit policy rows, unlisted `never`, listed default `on-failure`, optional `always`. Respect explicit kernel kill/sleep under both. `by` improves diagnosis, not intent: a crashed one-shot is still not a service. Systemd enables restart per unit.

**P4. Keep astra.** Default running-proc failure is report-only after three failed 5 s probes, 30 s apart, following 60 s startup grace. Actual deadline + 60 s is overdue, not proof of death. Opt-in destructive recovery requires kernel-checked launch identity; never retry a paid round merely because time passed. A stalled round is not an unresponsive proc.

**P5. Combine argon and astra.** `K/watch/state.json`, private, atomically replaced, serialize overlapping passes. Keep bounded restart timestamps, probe failures and incident state. No history replay needed to make a decision. Move to fable's one-shot only: the scheduler already supplies repetition.

**P6. Keep astra, combine argon.** Default destination is an explicitly named human attention endpoint; allow configured mail instead. Do not silently choose a window agent: it may itself be down. Record successful delivery, retry undelivered incidents, expose failures to the host.

**P7. Combine argon and astra.** Generic stopped instance creation, but stage the sanitized contents before registration becomes visible. An empty registered child can be started concurrently. Agent-side export owns the save-field table; extensions export their own durable payloads. No pending first-start cleanup of copied private data.

**P8. Keep astra initially.** Require stopped/sleeping, empty groups and inbox; copy full retained history. Pause between steps does not finish the round or freeze mail. A last-finished cut is not necessarily a prefix when parked work overlaps later completed rounds. Later support explicit live export at a consistent boundary.

**P9. Combine.** Keep `n` as high-water mark because copied history retains IDs. Adopt fable's identity notice as trusted startup context, not a fabricated conversational turn. Defer `--to-source`: publishing reusable defaults is a separate operation. Move to inherited effective cwd with explicit `--cwd` override, rejecting references into the parent's private instance.

**P10. One user question.** Should the default fork inherit locally added tools/hooks (recommended, preview then stopped child), or retain only source capabilities (less authority, loses learned setup)? Full retained history follows his request and fork precedent. Tool placement, supervision scope, runner, configurable notification destination and creation mechanism are engineering decisions; independent eca recap is the supported direction until native cloning is demonstrated.

## Corrections

1. **Argon §3:** `save.json` keeps flat `usage` totals, not `usage.total`; the latter shape belongs to `agent tokens -j`. Claude `total_cost_usd` is turn-scoped, not lifetime spend.
2. **Fable §2:** `user-state` is appended by requests, not in the status file. A save's mtime is not a reliable step boundary; unrelated state changes also save.
3. **Argon §3:** `eca/a2a/waiting` means screen wait, not slot contention. Use the eca-kernel queue to establish a slot wait.
4. **Fable §4:** one-shot commands can hang. Bound every request and the outer invocation; avoid a second repair while a previous pass remains active.
5. **Argon §5:** the verified lost-session recap precedent is Claude-specific. Require an explicit recap input or documented provider adapter; do not promise automatic history seeding across all four CLIs.
