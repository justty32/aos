Round 2 brief for agent-ops-1222: the points where the three r1 drafts differ, for each designer to answer point by point.

# Round 2: answer the other two drafts

Read `drafts/fable-r1.md`, `drafts/astra-r1.md`, `drafts/argon-r1.md` (yours too). Same rules as `brief.md`. **About 4 KB.** For each point below: your position now (keep / move to X / combine as Y), one or two lines of reason, precedent if any. Then list anything else in the others' drafts you think is wrong (fact errors first), at most 5 items. Do not restate agreed points.

## Agreed by all three (do not reargue unless a fact is wrong)

Three optional one-shot tools, read-only by default, no new daemon; files first so a wedged proc does not block the view; `-j` JSON lines plus a thin human screen; spent in raw units, money only through the cost-type conversion with `missing` shown, no second ledger; the kernel gains the end facts (exit code, cause, times) in registry and `ls -j`; the host (cron, systemd timer, WSL startup) runs `aos-boot` and the outer watchdog pass; notify once on give-up, not again until recovery; restart budget like systemd/OTP; idle, paused, parked or waiting on the user is never "stuck"; fork = new identity, parent untouched, copies system, history with compacts, llm, tools, descs, hooks, original; resets goal, mail, usage, inbox, groups, known, answers, heard, timers' runtime; eca child gets a fresh CLI session seeded with a recap, never shares `session.json`.

## Points that differ

**P1. What tells "how far along".** fable: new file `agent/step.json` written at hook points (`doing`, `doing_at`, `steps`). argon: a `round:` line in `agent/status` (`<ids> <phase> since <t> [deadline <t>]`). astra: an opt-in `agent progress set` that the agent (or its coordinator) writes itself (`step`, `done`, `total`, `waiting`). The first two are mechanical, astra's is self-reported. One, two, or a combination?

**P2. "Waiting on whom" edges.** fable infers `msg` edges from B's inbox/groups entries with `from` A. astra: `from` is optional and unverified, so infer no edge; show only reported waits (P1 progress `waiting`) plus observed queues/attention. argon: observed waits only (llm, slot, tool, human), mail opt-in. Is a `from`-based edge shown, shown as weak, or not at all?

**P3. What should be up.** fable: the registry itself (runit: an entry is wanted unless its last end was asked for: `kill`, or `self` exit 0). astra: an explicit list file (inittab `respawn`; listed means up even after clean exit). argon: opt-in `policy.json`, unlisted means `never`. Which, and does that change once the end cause (`by`) exists?

**P4. Stuck and restarting a running proc.** fable: step deadlines (llm past its own timeout + 60 s, tool past 1800 s, stalled `waiting:` past 600 s → `agent ctl retry`, idle with inbox 300 s). argon: `state` request fails 2x or round past deadline + 60 s → kill + start; stalled → notify only. astra: conservative: unresponsive-restart opt-in only, never retry a paid round on age, needs a kernel conditional kill on launch identity first to avoid killing a replacement. What is the default for a running but unresponsive or overdue proc?

**P5. Watchdog state and where it lives.** fable: an append-only `watch.jsonl` the caller names, counts derived from it. argon: `K/watch/state.json` (restarts, state ok/backoff/fatal, notified_at) that top reads. astra: a small private state file beside the config, overlapping runs serialized. And `--once` only, or also `--interval`?

**P6. Whom to notify.** fable: the address in the policy row (today the window) by mail. astra: a configured human attention endpoint, incident persisted until recovery. argon: `attention notify` or mail. One default?

**P7. Fork mechanism in the kernel.** fable: kernel word `fork <id> <new id>` copies the instance folder and writes `fork.json`; exts reset their own items at start. argon: `kernel exec --stopped` registers an empty instance, `aos-fork` writes sanitized files then `start`. astra: same as argon in spirit (reserve a stopped instance, install contents before publishing). Which, and who owns the knowledge of which save.json fields are reset (kernel never edits save.json in any draft)?

**P8. Forking a running parent.** fable: allowed, save.json is a between-steps snapshot. argon: `agent ctl pause -t 15`, copy, resume. astra: reject running; stopped/sleeping with empty groups and inbox only; a live export request later. Also: history cut at the last finished round (fable)?

**P9. Small fork details.** `n`: reset (fable, argon) or keep as id high-water mark (astra)? Append a "you are `<new>`, forked from `<old>` at `<t>`; its mail and open messages are not yours" entry to history (fable)? `--to-source <dir>` to freeze learned state into a new source (argon)? cwd default: parent's (fable, argon) or exec default (astra)?

**P10. Forks for the user.** Proposed so far: what fork copies by default; who restarts (tool vs kernel policy vs agent); whom to notify; fork mechanism; eca session; watchdog scope; CLI placement; tools/hooks authority in the child. Say which of these precedent already settles (so opus decides and records) and which are real direction questions for him. At most 3.
