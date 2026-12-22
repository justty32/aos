astra's round 1 draft for agent-ops-1222, sections 5–8 (split from astra-r1.md for size).

## 5. Agent fork

`aos-agent-fork P K NEW_ID [--cwd DIR] [--apply]`. External agent-aware tool. Preview by default lists source, copied settings, history size, paths requiring review and excluded state. Apply creates a **stopped** child; ordinary kernel `start` is separate.

Like `fork(2)`, independent identity and parent unchanged; like a git branch, shared origin and independent subsequent edits. Not CRIU: no running stack or continuation of pending operations.

**Boundary:** initially accept stopped/sleeping exec agents with a readable save and no groups or inbox. Reject running agents; caller explicitly sleeps and later wakes the parent if desired. A stopped save with interrupted work is not a completed checkpoint. Later a live export request could return an agent-locked snapshot between completed rounds without stopping it.

**Child contents:**

- Reuse the source target, not a recursive copy of the instance. Copy `system`, `history` including compact summaries, `llm`, `llm_timeout`, `tools`, `descs`, `hooks` and `original`. Preserve the source-update baseline and applicable extension metas. Copy referenced private history media independently or fail preview if unsupported.
- Historical speaker paths and message IDs remain historical. Keep `n` as an ID high-water mark to avoid collisions; reset `known`, `answers`, `heard`, `groups`, `inbox`. No old reply can be collected at the child.
- Reset goal, progress, mail and spool, usage including last, timer runtime and schedules added locally. Source timers still apply at startup; prominently list them and copied hooks before approval. Never duplicate a timer run record as pending work.
- Fresh instance path, sockets, state, logs and generated endpoints. No copied PID, credentials from exec environment, slot, lock, screen or watchdog entry. Explicit child cwd; otherwise normal exec default, no `cwd_set`.
- Keep `$AOS_HOME` folding. Other absolute references remain literal; flag old-instance references, reject operational paths into the parent's private instance until explicitly replaced. Do not rewrite conversation prose. Shared external files and tool targets remain shared.

**Creation mechanism:** a small kernel facility to reserve a new stopped exec instance with ordinary exec setup, without launching it. Install the validated child contents before publishing the entry; failure leaves no startable partial child. Kernel need not understand history. No editing registry files externally.

**Eca:** offer a separate explicit recap fork into a fresh CLI session. Require a supplied recap and disclose that native turns/tools may be absent from AOS history. Never copy `session.json`, resume the same CLI session, or assume an external transcript is portable. A provider-native independent session fork can improve this later if demonstrated. FSM history fork is the first complete implementation.

## 6. How they relate

Top and watchdog share listing and bounded observation, not policy. Top can display the selected watchdog's last recovery and give-up status. Fork receives new identity and zero spending, so inherited knowledge does not duplicate historical charges. Its contents list follows portable path rules and updatable's explicit merge baseline. Fork creates no supervision obligation.

## 7. Steps

1. Read-only recursive top using existing facts, with coverage and unknowns.
2. Optional progress report and observed queue/attention joins.
3. Watchdog check-only; then bounded stopped-proc recovery and incident delivery.
4. Conditional launch-identity protection and opt-in unresponsive recovery.
5. Offline FSM fork preview, stopped-instance creation, independent restart tests; then eca recap.

Test with disposable trees, including nested boot, intentional sleep, restart storms, stale observations, interrupted rounds and compacted history.

## 8. Forks for the user

1. **What should forked teaching include?** Recommend full retained FSM conversation plus settings, with explicit preview; alternatively require a curated recap, cheaper and less likely to carry confidential or obsolete instructions but losing detail.
2. **How much authority should a child's first start inherit?** Recommend preserving tools and hooks with review and a stopped child; alternatively start from source capabilities only, dropping locally learned operational setup in exchange for a narrower handoff.
