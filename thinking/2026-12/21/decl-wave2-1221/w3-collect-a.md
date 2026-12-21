This file is collector A's list for decl-all wave 3 (stopping, restarting or sleeping X itself; waits over 10 s; limits that need big files or many items): the spec rules, what a test needs, and which harness already runs them.

# w3-collect-a (decl-wave2-1221)

Parts: [w3-collect-a.md](w3-collect-a.md) (section 1 through the agent subsection) ｜ [w3-collect-a-2.md](w3-collect-a-2.md) (section 1 from llm/kernel on, sections 2–3)

Read-only; nothing run. Lines are spec lines. **K** = the kernel owning X (X = `K/kernel/procs/<id>`, both from `$AOS_OBJ`). **D** = a disposable object a test may stop (own builder, restored in the trap). **NK** = nested kernel under K as D, with children. **slow** = fake-llm `slow S`/`slowonce`/`park`/`sumslow` (already in `lib/llm/fake-llm`). Cost = seconds per cell. Harness = name in `proto9/test/run`.

## 1. By spec folder

### proc/kernel (X = a kernel; children are plain procs or fsm-text agents)

| Spec | Rule | Test needs | s | Harness |
|---|---|---|---|---|
| main-restart.md:9-49 | stopped proc kept; states after kill / `ctl stop` / crash `stopped`, sleep `sleeping`; `ls -l` 3 columns, `added` row | child; kill -9 it for crash | 3 | none |
| main-restart.md:51-68 | `start` keeps id/instance/target, stdout empty, ≤1 s; `wake` only sleeping; running/added/stopped → non-zero + English | child, 6 calls | 3 | kernel-race (start vs kill only) |
| main-restart.md:70-75, detail:17-30 | kernel stops → running children `sleeping`; starts → wakes them, also ones still `running` after kill -9 | NK + 2 children, stop by K, `start` | 6 | kernel-race (d: stop while waking), portable-move (whole root) |
| detail:19-26 | old process alive after kill -9 of NK: no 2nd start, `sleeping` + 1 log sentence, `start`/`wake` fail | NK, kill -9 NK only, child setsid, clean up | 6 | none |
| main-restart.md:77-93, detail:32-51 | on end remove `.sock` (socket or file), `.in`/`.out` FIFOs only, 2 levels; keep folders, links, `kernel/procs`; clean before recording; kernel dead: no sweep | child leaving stale entries, kill -9; NK kill -9 | 5 | none |
| main-restart.md:95-103 | NK answers `ctl stop`/`state`/`log`; K's `kill`/`sleep` sleeps its children; `start`/`wake` wakes level by level | NK with child | 8 | portable-move (partly) |
| detail:9-16, registry.md:11-26 | registry `off` (`X/kernel/conf.json`): restart forgets procs, folders stay; bad file counts as on + log | NK, 3 conf variants, restart | 8 | none |
| main.md:68-72, detail:57-58 | `kill` waits ≤5 s then forces; kernel child longer (impl 20 s); answers after cleanup | child with `trap '' TERM`: 5-6 s; NK with it: 7 | 7 | kernel-race (`sleep 300`, no timing) |
| main-detail.md:24-27 | `kill`/`rm --kill` on added proc: `ctl stop`, ≤10 s for reply; kill on sleeping → `stopped`, not woken | added D whose `ctl stop` hangs | **11 ×2** | none |
| log.md:17-31, :73 | `--log`: 1 MiB cut to last 64 KiB at a line before each start; separator; ≤20 last lines in a fast-exit reply | child with `--log`, 1.2 MiB file, `start` | 3 | none |
| rename.md:16-36; exec.md:30,41 | rename only stopped/sleeping, sleeping wakes at restart; env and `--cwd` kept by start/wake/restart | child, NK | 6 | none |
| as-kernel.md:21-36, :52-63 | agent with kernel ext: stop sleeps children, restart wakes them before `started`; `ext rm` ≈5 s with TERM-ignoring child; `ext add` wakes; after removal no wake | D agent+kernel, 1 child | 10 | none |

### proc, proc/ns, proc/hook, portable, updatable

| Spec | Rule | Test needs | s | Harness |
|---|---|---|---|---|
| main.md:18-27, main-detail.md:7-19 | `ctl stop` returns 0 before stop ends; pending calls answered + end frame; entries removed first; `state` `stopping`, then gone | D with a pending slow call, stop, K `start` | 4 | none |
| log.md:44-49, :66, :136-140 | open trims 1 MiB to 64 KiB; `X log` last 20 lines, ≤1 KiB, last line alone cut | 1.2 MiB file; last line 3 KiB | 3 | none |
| ns/kernel.md:48-53 | start/wake/restart reread lists; bad list: no start, state kept; at restart `sleeping` + log | NK + `--ns` child, break list | 8 | ns-widen, ns-nest-ro (partly) |
| hook/main.md:40, llm/kernel/hook.md:20, webchat/hook.md:20 | hook flags/registrations kept across restarts | D, add hook, sleep/wake | 4 | hook-robust (unreadable file only) |
| portable/main.md:13-17,54; updatable/main.md:13 | move tree / replace install, boot, everything wakes | whole root of its own | 60 each | portable-move, updatable-follow (full) |

### base

| Spec | Rule | Test needs | s | Harness |
|---|---|---|---|---|
| ext/main.md:32,40,76; main-detail.md:17,70 | `ext add`/`rm` remain after stop/start; broken `meta.json`: add lasts this run; nothing written to source | generic `base/ext/test/*.sh <level words>` on D, sleep/wake | 5 per level | none |
| req/main-detail.md:71-72 | pointer file waits ≤1 s | hand-made pointer file (wave 2 likely) | 2 | none |

### agent

| Spec | Rule | Test needs | s | Harness |
|---|---|---|---|---|
| main/restart.md:11-19 | system, llm, tools, hook, cwd carried on; unreadable store: no start, file named | D, set each, sleep/wake, break `save.json` | 6 | updatable-follow (`save.json`), portable-move |
| restart.md:37-58 | ids keep counting; unanswered and `--queue` messages go with next round; stopped rounds, ready answers, `listen <id>` kept; kill -9 round → "the agent was cut off", log line, no rerun | D, `slow` round, stop/kill -9, start | 8 | agent-save (`--queue`, kill -9, listen) |
| restart.md:64-90 | at stop `listen` 1, `ask` (`-k`, queued too) 3, `chat` 3 with id last; end frame first | D, `slow 5`, 3 callers, `ctl stop` | 5 | none |
| timeout.md:15,31-40 | limit kept after restart; reminder state saved with stopped rounds; compact uses same limit | `llm timeout 2`, `slowonce`, `sumslow`, restart (the 2 s hit itself: wave 2) | 8 | none |
| park.md:47-51 | parked rounds stay parked after restart, not merged; interrupted retry stays parked | D, `park`, restart | 6 | none |
| tokens.md:34; hook.md:106-128 | counters continue; `started` on every start (wake too) | D, `started` hook, 2 starts | 5 | none |
| timer/main.md:26-51 | list, numbers, schedule kept; source timers reapplied; timer stops first; nothing left after kill -9 | D + timer, sleep/wake, kill -9 | 8 | portable-move (timer after move) |
| timer/main.md:76-77, :82-90, :108-112 | `--missed once\|skip`; one-time run lost if agent stops mid-run; run skipped while previous runs; timer cannot wake agent | `--every 2`, sleep 5 s; target sleeps 3 s (4 rules) | 9 each | p-timer (clock only); `late` 1 s (wave 2) |
| mail/main/event.md:53-62 | mailbox kept; letters spooled while stopped taken in at start, `new_mail` after `started` | D stopped, spool files, start | 5 | mail (no restart) |
| mail/main/main.md:34-37 | letter >1 MiB refused; spool refuses at 2000 entries / 32 MiB; reader takes plain file ≤1 MiB; stale `.tmp` >1 h removed (`touch -d`) | 1.1 MiB file; 2000 spool files written by script | 5 | audit-tails (1 MiB json_get only) |

Extensions "when X stops and starts again" (one cell each on a D carrying it; one shared D can do several): compact/main.md:25-27 (stop during compact, `sumslow`), goal:27-29, image:38-42,72 (images kept; warning if ext removed), tools-call:25-27 (running tools killed, 4), aos-mcp/readme.md:28 (fails while stopped), eca/claude/main.md:49 + memory.md:37 + session.md:20-40 (conversation gone: new id, one recap; stub CLI), wca/as-wca.md:28 (no page: prose). ~8 rules, 40 s, harness: none.
