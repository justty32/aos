Three optional tools share one distinction: observe a proc as it is, supervise only what someone asked to keep running, and copy what an agent learned without copying its unfinished obligations.

# Agent operations — astra, round 1

## 1. Summary

`aos-agent-top` reads the tree like `ps`; `aos-watchdog` checks an explicit list of services and uses their existing kernels to recover them; `aos-agent-fork` makes an independent agent from a saved conversation and its settings. The common ground is the proc instance, not a new manager. A kernel owns lifecycle, an agent owns conversation and learning, and the caller decides which observations warrant action. None of the three tools requires either of the others.

## 2. Shared facts layer

Use the existing interfaces first, like Unix and Plan 9 `/proc`. Let K be the owning kernel and P the proc instance.

| Fact | Interface |
|---|---|
| Identity, target, lifecycle | Request K `kernel ls -j`; identity is K plus id |
| Local lifecycle hint | Read P `state` |
| Agent and extensions | Read P `meta.json`, `agent/meta.json` |
| Activity, stalled and parked rounds | Read P `agent/status` |
| Current goal and usage | Requests P `agent goal`, `agent tokens -j` |
| Saved conversation and settings | Read P `agent/save.json` |
| Responsiveness | Bounded request P `state` or `agent status` |
| CLI activity | Read presence of `eca/busy`, `eca/a2a/waiting` |

A saved fact is not necessarily live; a file existing is not a successful probe. A missing fact is unknown.

**One addition for agents:** an optional `agent progress` extension. `agent progress set` takes a JSON object on stdin, e.g. `{"step":"reviewing section 4","done":3,"total":8,"waiting":[{"on":"/path/to/fable","for":"merged draft"}]}`. All fields optional; counts are completed and planned units of the same task. The extension stamps UTC `at` and replaces `agent/progress.json` atomically. `agent progress clear` removes it. Read the file directly. A new goal or clearing the goal clears the report; otherwise show its age. This is a statement by the worker or coordinator, not an inferred dependency or a heartbeat.

No new mandatory proc state or event service.

## 3. Agent top

External tool `aos-agent-top K [-j] [--interval S] [--flat] [--fast]`. Read-only. One snapshot by default; interval repeats a complete scan. JSON lines include observation time and full identity; the human view abbreviates paths and redraws the same rows.

Walk running nested exec kernels by default, one `kernel ls -j` per level, using their kernel directories to identify them. Do not follow added links recursively. Include stopped/sleeping agents known to the listing; mark an inaccessible subtree rather than claiming it empty. Distinguish added endpoints as unmanaged. Bound concurrent calls and give each request a 2 s deadline. Return partial rows on failure.

| Row fields | Source and read cost |
|---|---|
| `kernel,id,target,proc` | Shared listing plus small metas |
| `activity,blocked,warnings` | One small status file; distinguish busy, idle, paused, stopping |
| `goal` | One goal request if offered; status and short text |
| `step,done,total,waiting,at` | One optional progress file |
| `calls,known,in,out,cache_read,cache_write,fresh` | One tokens request |
| `probe,error` | Result of calls already made; no extra ping |

`--fast` skips per-agent requests. For stopped agents an explicit `--saved` reads the potentially large save once for goal and usage, marked saved. Never read history or mail just to draw the screen.

**Waiting:** display reported edges with their reason. Also show local stalls, parked IDs and screen waits separately. Optionally join an explicitly supplied attention node's open items by requester, or a named llm/eca kernel's queue by caller, as observed waits with their source. A sent letter, `from`, a busy recipient and an idle sender do not establish an edge. Multiple waits can coexist with a running round.

**Progress:** goal state plus the latest reported step and counts. No percentage without a positive total. Reminders, message numbers and token counts are not completed work.

**Spent:** instance totals, not last-call values. Show coverage `known/calls`; unknown usage is not zero. Compact counts. Eca-native activity may bypass agent accounting. Do not add CLI, agent and kernel figures for the same work. Optional ledger views use their own time range and units (`cpu_sec`, `sec`, model tokens); never pretend a rotating log is lifetime usage. Money requires a declared conversion and explicit price readings on model-resolved amounts; otherwise unavailable. No new ledger.

## 4. Watchdog

External `aos-watchdog K FILE [--apply] [--interval S]`. Default is one read-only check. Apply explicitly enables changes. Run periodically from an OS scheduler after `aos-boot`, or from a separate supervisor. A chores timer can cover siblings but cannot recover its own agent or kernel. The OS supervises the outer invocation, not an infinite chain of watchdogs.

**Desired state.** FILE lists owning kernel, id and expected target per service, plus optional probe and retry parameters. Like inittab `respawn`, listing means keep up even after clean self-exit: the registry cannot distinguish a crash from `ctl stop`. Remove or disable the entry before intentional maintenance. A blueprint can supply selected names, not implicit intent for every proc.

- Leave kernel startup wake intact. Check parents before descendants; allow 60 s startup grace after first seeing a running instance.
- `stopped`: eligible for `start`. `sleeping`: leave alone; optionally `wake` only under explicit `wake_sleeping:true`. Never act on added, missing, mismatched or unobservable entries. Report missing configuration rather than building a tree.
- `running`: probe a named answering operation, normally `state` or `agent status`, every 30 s with 5 s timeout. Three consecutive failures after grace mean unresponsive, not proven dead. A success resets the count. No probe declared means exit supervision only.
- Restart on failed probes only with `restart_unresponsive:true`. Recheck identity, state and probe immediately before action. Use owning kernel `kill`, confirm stopped, then `start`. Never start a second copy after an ambiguous kill. For unattended destructive recovery require a kernel conditional kill against the observed launch identity; until available, report rather than risk killing a replacement.
- A responding LLM agent can be busy for hours, paused, waiting for quota, parked or stalled. None proves a hang. Never retry a paid round based on age. A service needing stronger detection can explicitly offer a bounded functional health probe; a responsive wrapper alone cannot detect broken tg delivery.

**Budget:** first recovery immediate, then 30 s and 120 s; maximum three attempts in 10 minutes. Count launches that soon die too. Stop at the limit, as Erlang supervisors and systemd do. A successful probe sequence for 10 minutes clears failure history; otherwise require explicit reset after give-up.

Keep one small private state file beside the selected configuration for attempt times, failures, last result and notification state. Serialize overlapping invocations. On give-up or an unrecoverable condition send one incident report to the configured human attention endpoint, including affected identity, evidence and attempts. Persist the incident until recovery/reset; retry failed delivery, not successful delivery. Output undeliverable incidents to the invoking supervisor. No success mail, automatic source repair, registry edits or deletion.

Sections 5–8 continue in [astra-r1b.md](astra-r1b.md) (split for size).
