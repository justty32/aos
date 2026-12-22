This brief records what aos agents expose for a top or ps view.

`A/` = `proto9/spec/agent/`, `I/` = `proto9/lib/agent/`; X = proc root. Snapshot = `live-snapshot.md`.

## 1. Status

- `stopping` wins; `paused` when pause or compact holds between steps or with no round; otherwise `busy` with a round, `idle` without. Then `compacting:` phase, times and deadline if any; `waiting:` stalled IDs/reason; `parked:` IDs/reason per round; up to 10 distinct `warning:` lines. (`I/agent_state.py`, `update_state`; `A/impl.md`, "agent status")
- `agent/status` is written at init and on text change; startup symlinks `agent/state` to it. Both requests append `user-state` if set. Clean exit removes `agent/status` and proc `state`, not the link. Snapshot: sol7 proc `running`, agent `busy`. (`I/agent.py`, `run`; `I/agentcalls.py`, `h_agent`; snapshot, "small files")

## 2. Progress

- `agent goal` is empty when unset; otherwise `status` (`active`, `paused`, `done`), `reminders` (consecutive), `nudges` (cap, default 3), `total`, `max` (default `none`), `goal` text. Its `done` hook nudges if active and no round/message is pending; tool use resets the consecutive count. (`I/goal/agentgoal.py`, `goal_text`, `goal_remind`; snapshot, "agent goal")
- In `agent/save.json`, `groups` with `where: running` marks the round; `entries` maps IDs to `history` indices. `inbox` holds `id, text, queue`, optional `from, media`. `say` returns an ID without waiting. Messages normally join before the next model call; `--queue` on either `ask` or `say` puts them in a separate round. Final assistant entries carry answered `ids`. `n` counts message IDs; no round counter found in `I/agentsave.py` or `A/main/main.md`. (`I/agentsave.py`, `save`; `I/agenttalk.py`, `say1`; `A/main/main.md`, "Conversation"; `A/park.md`, "ids when answered")

## 3. Waiting

- Failed llm calls stall until the next message or retry; llm exit 3 parks until retry without blocking new rounds. `listen <id>` follows a message at the recipient. `--from` is optional, unverified and not a reply route. No outbound pending-ask register found in `I/agent_state.py`, `I/agentsave.py` or `A/main/main.md`. (`A/main/llm.md`, "Failed llm call"; `A/park.md`; `A/from.md`)
- Mail `re` links the original ID; `reply_to` redirects; `topic` groups letters and carries to replies. No standard `thread` or open-items list. Sent copies require `--keep`; `mail ls --out -j` lists them. (`A/mail/main/{main,send}.md`, "Letters", "send", "ls", "Gone after reading")
- `attention ls --from R` lists open items at the user node; `get` shows state. Direct asks answer by mail and `listen`; forwarded letters get a reply; forwarded parked rounds get a round answer. Files: `U/attention/items/`. (`A/attention/main.md`, "rm, get, ls"; `A/attention/main-user.md`, "How an answer travels"; `A/attention/impl.md`)

## 4. Usage and cost

- `agent tokens -j`: `last` raw usage or null; `total`: `calls` (successful readable replies), `known`, `in`, `out`, optional sums `cache_read, cache_write, fresh`. Text adds last-only `turns, ctx` if known and counts calls without usage. `save.json` keeps flat totals and `last` under `usage`. Compact counts toward totals, not `last`; replacement and clear reset `last`. No agent per-call ledger. (`A/tokens.md`; `A/compact/main.md`, "compact's usage"; `I/agentusage.py`, `tokens`; snapshot, "agent tokens -j")
- `eca/usage.jsonl`: `at` (UTC end), `sec`, `kind` (`round`/`compact`), `cli` (response minus answer, denied inputs masked/bounded). One line per usage result even on failure; rotates over 1 MiB. Agy snapshot: `inputTokens, outputTokens, cachedReadTokens, cachedWriteTokens, thoughtTokens, totalTokens`. Claude `total_cost_usd` and `modelUsage` accumulate within a turn. `aos-eca-usage` reads account quota percentages. (`A/eca/ledger.md`; `A/eca/impl/main.md`, "usage.jsonl"; `A/eca/eca-usage.md`; snapshot, argon usage)
- `proto9/src/eca-kernel/`: `.exec`, `meta.json`, no README/main. `limits.json` gates slots by `running, mem, cpu`, not hard caps or account quota. `eca-kernel queue`: held/orphan/waiting slots. Daily ledger: `t, from, cli, how, wait, sec, mem_peak, cpu_sec, rc`, optional `measured: false`. `llm queue` lists calls and callers; daily `llm/ledger/`: `t, from, preset, model, in, out, sec, rc`. Neither ledger defines money. (`A/eca/kernel/impl/main.md`, "Readings", "The ledger"; `A/eca/kernel/queue.md`; `proto9/spec/llm/kernel/{queue,tokens}.md`)

## 5. Events

Built-ins carry `agent` and `event`; notify hooks queue, only `before_` can block. (`A/hook.md`; `I/agenthook.py`, `fire`, `gate`)

- `before_received`: pre-accept `text, queue`, optional `from, media`; `received`: accepted, adds `id`. `before_llm`: pre-call `history_len`, `compact` for compact. `llm`: successful readable reply, `sec`, optional raw `usage`, `compact: true` for summaries. `llm_failed`: `exit, reason`, `sec` unless never called, `timeout` if killed by deadline. (`I/agenttalk.py`, `say1`; `I/agentround.py`, `run_round`; `A/tokens.md`; `A/timeout.md`)
- `before_tool`: pre-run `name, id, args`, optional `orig_args`; `tool`: result adds `ok, exit, result, sec` when timed. `done`: answered, `ids, answer, tools, pending`, optional `media`. `cancelled`: dropped `ids`; `parked`: llm exit 3, `ids, reason`; `status`: first-line change, `from, to`; `started`: each start, `init`. (`A/hook-tool.md`, event JSON; `A/hook.md`; `A/park.md`; `I/agentround.py`, `finish`; `I/agent_state.py`, `update_state`)
- Emitted: `new_mail` (`letters`, startup `unread`); `goal_set`, `goal_done`, `goal_paused` (goal snapshot); `timer_failed` (`name, target, exit, output`); `compacted` (`replaced, kept`), `compact_failed` (`reason`); Claude `eca_session` (`session, source`), `eca_stop` (`hook`, optional `error`), `eca_compacted` (`trigger`). (`A/mail/main/event.md`; `A/goal/main.md`; `A/timer/main.md`; `A/compact/main.md`; `A/eca/claude/hook.md`)

## 6. File reads vs requests

Read state, level `meta.json`, `agent/timer/list.json`, optional log and eca files directly. `agent/save.json` snapshots goal, usage, settings, history/messages at round start and between steps. Requests give live goal, tokens, history, hook/timer/mail lists; `listen` waits; `eca peek status` checks the live screen. (`A/impl.md`, "Cut off"; `A/timer/impl.md`; snapshot, "proc folder shapes"; `A/index.md`; `I/eca/agentecapeek.py`, `eca_peek`)

## 7. FSM vs eca

Eca adds `eca/`: `session.json` (`cli, session`), usage ledger, optional slot and CLI hook files. `eca/busy` marks a CLI turn; `eca/a2a/waiting` marks a round waiting for the screen. Claude supports a screen and off-screen mid-turn intake; agy has no screen. CLI-native tools and typed turns bypass agent history/events. FSM permits `history rm/set/summarize`; eca refuses. (Snapshot, "proc folder shapes"; `I/eca/ecalib.py`, `write_session`; `A/eca/{as-eca,main,events}.md`; `A/eca/impl/main.md`, "open", "Joining a running turn"; `A/eca/eca-a2a/events.md`)
