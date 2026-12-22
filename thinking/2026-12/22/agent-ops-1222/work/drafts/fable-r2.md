fable's round 2 answers for line agent-ops-1222: positions on P1 to P10 and five other points in the peers' drafts.

# fable r2

**P1. Combine, two layers.** Mechanical: move to argon's `round:` line in `agent/status` and drop my `step.json`, adding a step count: `round: <ids> <phase> since <t> step <n> [deadline <t>]`. The watchdog needs this layer. Self-reported: astra's `agent progress`, an optional ext in a later step; only it can say "3 of 8". First check whether the existing `user-state` line already is this; do not ship two.

**P2. Not as an edge of A.** astra is right: `from` is a claim. But "B holds a message claiming `from` A since t" is an observed fact about B. Show it on B's row as `owes: [{from, at}]` (`lpq` lists a queue with owners; `ps` draws no graph). A's `waits` holds observed waits (argon's list) and reported ones (P1), each marked `src`. Mail opt-in.

**P3. Combine: argon's file selects, the registry decides.** Opt-in policy file, unlisted = `never`. `on-failure` uses `by` and `exit`; `always` is astra's inittab row and still respects `kill` and `sleep`. Until `by` exists only `always` rows can act; once it exists astra's reason for "listed means up after clean exit" is gone.

**P4. Default for a running proc: report and notify once; no kill.** Restart only with `"unresponsive":"restart"` in the row, and only through a conditional kill, `kernel kill --since <t> <id>` (launch identity = `since` in `ls -j`); astra's race is real. Overdue is judged only against a `deadline` the agent wrote itself. I withdraw my 1800 s tool limit, the idle-with-inbox rule and the auto `agent ctl retry`: no paid round is retried on age; stalled is notify only.

**P5. Move to a state file.** One small file beside the policy (`--state`, default `<policy>.state.json`), `flock` against overlapping runs. Not under `K/`: that folder is the kernel's; top takes `--watch FILE`. One pass is the contract; `--interval` can come later as a loop of the same pass.

**P6. One default: an open item at the user's attention node** (astra). The open item is the "once"; it closes on recovery. A row's `notify` may name a mail address instead. With neither: print the incident and exit non-zero, so the host scheduler reports it (cron `MAILTO`).

**P7. Move to `exec --stopped`; drop my `fork` word and `fork.json`.** Two changes. (a) `kernel exec --stopped --like <id> --name <new>`: the kernel copies its own exec setup, since `ls -j` hides env values and a tool must not read `registry.json`. (b) The copied/reset table is one agent-lib function (parent save in, child save out), used by `aos-fork` and later by astra's live export. The tool knows no field names; the kernel never opens save.json.

**P8. Keep "running allowed", by the cut, not by pause.** save.json is replaced whole; cut history before the first index of any unfinished group, drop `groups` and `inbox`. Pause changes the parent and fails during a long llm call. If the function cannot prove a clean boundary it refuses (astra's rule, for that case only).

**P9.** `n`: move to astra (keep); copied history still carries answered `ids`. Note entry: keep; the copied `system` may still name the parent. `--to-source`: not fork but the reverse of `src merge`; a later tool. cwd: the parent's, through `--like` (`fork(2)` inherits cwd; the memory talks about that place).

**P10.** Precedent settles, opus records: placement (standalone, as `ps`), mechanism (P7), who restarts (the tool), eca session (fresh plus recap), child authority (`fork(2)` inherits; stopped child with preview). Real questions:

1. Fork default: full history and settings, or a curated recap only (cheaper; drops stale or private text).
2. Watchdog scope: listed procs only, or every exec proc `on-failure` with no config.
3. Who hears first: the user (attention), or the window by mail, which tries a fix before he is told.

## Other points

1. argon reads `K/kernel/registry.json` for rows and `pid`. It is the kernel's private file, 0600, absent with `registry: off`. Use `ls -j` and add the fields there.
2. argon labels save.json `usage.total` as `llm.tokens/1`. That type has a `model` label; agent totals have none. Name the source `agent`. CLI `total_cost_usd` accumulates within a turn: show it apart, never added.
3. argon's `stopped_by: crash`: the kernel cannot know intent. Keep who (`by`) and how (`exit`) apart.
4. astra's top makes two requests per agent by default. Files are the default, requests the option.
5. I missed `eca/claude/` memory in r1; argon is right to copy it (the memory only, not generated settings).
