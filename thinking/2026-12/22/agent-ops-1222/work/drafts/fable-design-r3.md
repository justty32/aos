Merged design for line agent-ops-1222: three optional one-shot tools (`aos-top`, `aos-watch`, `aos-fork`) over one small set of proc facts.

# Agent ops: top, watchdog, fork

Decisions D1–D13 with reasons: `work/round3-brief.md`. K is a kernel; P is `K/kernel/procs/<id>`.

## 1. Summary

`aos-top` reads proc facts (`ps` over `/proc`). `aos-watch` compares them with a policy file and calls the kernel's own `start` and `kill` (systemd `Restart=`). `aos-fork` copies what an agent learned into a new stopped proc (`fork(2)`). Each is a one-shot command beside `aos-boot`; none needs another. The kernel gains facts and flags, never policy.

## 2. Shared facts

Read today, files first so a wedged proc still shows: `K kernel ls -j`; `P/agent/status`, `P/agent/save.json` (goal, usage, groups, inbox), `P/eca/{session.json,busy,a2a/waiting}`. A missing fact is unknown, never zero. top and watch read through one lib, `procview`.

Added:

1. `ls -j`, exec procs (D13): `since` (UTC with ms, when this status began; no two launches of an id share one), `pid` while running, and after an end `exit` (code or signal name) and `by`: `kill`, `sleep` or `shutdown` if the kernel was asked, else `self`. Tools never read `registry.json`.
2. `agent/status`, one line while a round runs, rewritten at each step (D1): `round: <ids> <phase> since <UTC> step <n> [deadline <UTC>]`. Ids comma-joined; phase `llm`, `tool <name>`, `hook <name>` or `compact`; `deadline` is the step's own time limit.
3. `kernel kill --if-since <since> <id>`: kills only if the running entry still has that `since`, else changes nothing and exits non-zero. Not `--if-pid`: the OS reuses pids; `since` is the kernel's own value and the start grace reads it anyway.
4. Later, an optional ext (`sd_notify STATUS=`): `agent progress set` writes `agent/progress.json`, `{"step","done","total","waiting":[{"on","for"}],"at"}`. A report, not a measurement.

## 3. `aos-top K [-j] [-q] [--attention U] [--watch FILE] [--prices FILE]`

One row per proc, nested kernels indented; `-j` gives one JSON line per row. By default the only requests are `ls -j`, 5 s each; a silent kernel is shown as such, its procs from files.

Row: `id`, `kind`, `status`, `since`, `pid`, `exit`, `by`; for agents also:

- `agent` (first status line), `round` (the parsed line), `goal` (`status`, `total`, `max`, first text line), `progress` (with `at`).
- `waits: [{on, src}]`; `src` is `status` (stalled, parked, compacting), `screen` (`eca/a2a/waiting`), `queue` (slot; `-q` asks eca-kernel `queue`), `attention` (`--attention U`) or `reported` (progress).
- `held: [{id, from, at}]`: accepted messages not yet answered (`at` is new: the save records it on accept). A fact about this row, never drawn as the sender's wait: `from` is optional and unverified (D2).
- `spent: {src:"agent", calls, in, out, …}` from save `usage`, raw units. Claude `total_cost_usd` is turn-scoped: shown apart as `cli_turn_usd`, never summed. Money only by the cost-type convert with `--prices`, else `missing` (D12).
- `watch`: this id's entry in the state file.

## 4. `aos-watch K POLICY [--state FILE] [--act] [-j]`

One pass (5 s a request, 60 s in all), then exit. The host scheduler runs `aos-boot`, then this every minute; boot stays `aos-boot` plus the kernels' wake pass. Without `--act` it prints verdicts, writes nothing and tells nobody.

Policy covers K's own procs; unlisted is never touched (systemd enables per unit):

```
{"format":"watch.policy/1", "notify":{"attention":U,"from":R} | {"mail":A,"from":R},
 "budget":{"tries":3,"window_sec":600,"wait_sec":[0,30,120]},
 "procs":{"<id>":{"restart":"on-failure"|"always","unresponsive":"restart"|"notify","notify":…}}}
```

Verdicts:

- `left`: `by` is `kill`, `sleep`, `shutdown` or absent. Never started.
- `down`: `stopped`, `by: self`. `on-failure` (default) acts on a non-zero or signal `exit`; `always` also on exit 0 (inittab `respawn`). Act: `kernel start <id>`, try n no sooner than `wait_sec[n]` after the last.
- `unresponsive`: `running`, 60 s past `since`, `state` (5 s) failed on 3 passes at least 30 s apart. Act: `kill --if-since`, then `start`; with `"unresponsive":"notify"`, or until `--if-since` exists, tell only. The restarted agent is idle with its round stopped; watch never retries it.
- `overdue` (`round:` deadline + 60 s), `stalled` (`waiting:`), `parked`: tell only. No live LLM round is killed or retried for age (D4).
- `gave_up`: `tries` starts within `window_sec` (systemd `StartLimitBurst`). Left alone until it runs and answers again.

State (D5), default `<POLICY>.state.json`: `{"format":"watch.state/1","procs":{"<id>":{"since","fails","fail_at","starts":[≤8],"incident":{"what","at","told","item"}}}}`, replaced atomically under `flock`; a pass that finds the lock held exits 0.

Notify (D6), once per incident, on `gave_up` and tell-only verdicts: `U attention notify --from R --level high --replace watch:<id>` (`rm` on recovery if unseen), or one letter and one more on recovery. `told` is set after delivery, so a failed send is retried. No destination or not delivered: print the incident, exit 1.

## 5. `aos-fork K ID NEW [--cwd DIR] [--recap FILE] [--apply] [--start]`

Preview by default; `--apply` creates the child stopped beside the parent; `--start` also starts it. The parent is never written or paused. The agent lib `agentfork` owns every field name; the kernel never opens `save.json`.

1. `agentfork` reads the parent's `save.json` once (it is replaced whole) and refuses unless `groups` and `inbox` are empty: "wait or sleep it" (D8).
2. `K kernel exec --stopped --like ID --name NEW.forking`: registers a stopped instance with ID's exec setup (target, cwd, env, ns, log), runs nothing (D7).
3. `agentfork` writes the child's files from that one read.
4. `K kernel rename NEW.forking NEW` publishes it (temp file, then `rename(2)`): until then nobody names the id. A failed run leaves `NEW.forking` for `rm --kill`.

- Copied: `system`, `history` with summaries, `llm`, `llm_timeout`, `tools`, `descs`, `hooks`, `original`, `cwd_set`, `n` (id high-water mark), level metas.
- Reset: `goal`, `mail`, `usage`, `groups`, `inbox`, `known`, `answers`, `heard`, log.
- Exported by each ext: timer definitions without run state; `eca/claude/` memory, not generated settings; nothing else under `eca/`.
- Notice (D9): save key `forked: {"from","at"}`; the agent adds one line after the system text on each llm call: "You are `<new>`, forked from `<old>` at `<t>`; its mail and open messages are not yours." No history entry; survives compact; leaves the `agent system` item clean for `src merge`.
- `--recap FILE` replaces history with one `history summarize` entry (D10). eca: `session.json` is never copied; the fresh CLI session needs `--recap` or a documented adapter for that CLI, else refuse.
- `--cwd DIR` overrides the cwd and drops `cwd_set`. The preview flags tools and hooks differing from `original` and paths into the parent's instance.

## 6. How they relate

top reads watch's state only by `--watch`. A fork child is in no policy, so watch ignores it until listed. Build order: `ls -j` facts and top; watch for `down`; the `round:` line and `--if-since`; fork any time.

## 7. Left out, and why

By the 12-20 lesson (small optional parts, no central daemon, no hidden magic):

- No supervisor daemon, kernel restart policy, `--interval` loop or desired-state tree.
- No wait graph from `from` or mail: guesses drawn as facts.
- No retry or kill of a round for age: money spent on a guess.
- No second ledger; no forced signals (he ranked them low).
- No fork of a busy parent, `--to-source` or CLI transcript copy.

## 8. Open for the user

- U1: whom watch tells first: him (attention item) or the window (mail).
- U2: which procs go on the list first.
- U3: the three command names.

fable dissent: D4: do not kill an agent as unresponsive while its `round:` step is inside its deadline; that cuts a paid round.
