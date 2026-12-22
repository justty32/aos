fable's round 1 draft for line agent-ops-1222: top, watchdog and fork as three one-shot tools over the facts a proc keeps as files, plus a few new facts and one kernel word.

# agent top, watchdog, fork: fable r1

## 1. Summary

A proc's instance folder is its `/proc` entry: its facts are files. **top** reads them, **watch** compares them to a policy and calls kernel words that exist (`start`, `kill`), **fork** copies them by a declared table. The kernel gains facts and one word, never policy. All judgement is in three one-shot tools (`aos-top`, `aos-watch`, `aos-fork`); each runs, prints, exits. No daemon is added.

## 2. Shared facts layer

Used as is:

- request `kernel ls -j`, one per kernel: id, kind, status, target, cwd.
- file `P/agent/status`: first line, `waiting:`, `parked:`, `compacting:`, `user-state`.
- file `P/agent/save.json` (up to 0.5 MB): `goal`, `usage`, `groups`, `inbox`; its mtime is the last step boundary.
- files `P/eca/usage.jsonl`, `eca/busy`, `eca/a2a/waiting`.
- requests `llm queue`, `eca-kernel queue`, `attention ls --from R`: who waits for a call, a slot, the user.

Files first: a stuck proc answers no request, and that is when its facts matter (plan9 `/proc/n/status` is a file).

Missing, smallest additions:

1. **Why and when a proc ended.** Crash and `ctl stop` both read `stopped`. Add to the registry and `ls -j`: `since` (UTC of the last status change), `exit` (code or signal of the last end), `by` (`self`, `kill`, `sleep`, `shutdown`), `pid` (running exec only). Precedent: `sv status`, supervisord `EXITED` vs `FATAL`.
2. **A step clock.** New file `P/agent/step.json`, one line, written where hooks already fire (round start, before and after each llm call and tool, done): `{"at","ids","round_at","steps","doing","doing_at"}`; `doing` is `llm`, `tool <name>` or `""`. Until it exists the save.json mtime stands in. CLI-native eca steps bypass the agent: use the mtime of `eca/steps/events.jsonl`.
3. **When a message came.** Inbox and group entries gain `at`. `from` stays optional and unverified.

No outbound "I am waiting" register: the callee's queue already holds the edge.

## 3. agent top

**Row** (one proc; one JSON line with `-j`):

- `path`, `id`, `kind`, `status`, `target`, `since`, `exit`, `by`, `pid`: from `ls -j`.
- `agent`: first line of `agent/status`, `null` for a non-agent; `notes`: its other lines.
- `goal`: `{status, total, max, text}`; `queue`: inbox length (save.json).
- `round`: `{ids, steps, doing, doing_at}`, `null` when idle (`step.json`).
- `waits`: list of `{on, kind, since}`.
- `spent`: `{source, stats}`; `stats` are `{format, value}` in raw units.

**Waiting on whom.** A waits on B when:

- `msg`: B holds an unanswered message with `from` A (B's `inbox`, `groups`).
- `mail`: B has an unseen letter from A. Weaker: A may not be blocked.
- `llm`: A's status has `waiting:` or `parked:`; B is the llm, with the reason.
- `slot`, `user`: A is a waiting caller in a queue, or has an open attention item (both need `-q`).

top prints edges and does not judge "blocked". A cycle of idle agents is a deadlock the reader can see.

**How far along** = `goal` (status; reminders `total` of `max`), `round` (steps done, what it does now and since when), `queue`, and the `user-state` line the agent set. No percent is invented.

**Spent.** One source per row, named, never two added: `agent` (save.json `usage` totals; no model, so no price) or, once `readings llm.tokens/1` exists, `llm-kernel` (series = caller, per model). An eca row gives a stat only where the CLI's usage has a cost type; else `null`. Money only by `--to cost.money/1 --price FILE` through the type's convert; `missing` is shown, never zero. Rows only; totals are the caller's `merge_by`.

**Shape.** `aos-top [-j] [-d DEPTH] [-q] [-w SEC] <kernel>`: a tool, as `ps` is a program over `/proc`, not a syscall. It walks running nested kernels (`-d` limits). Default: one snapshot from `ls -j` and files. `-q` adds the queue requests; `-w` redraws the human table. Read-only.

## 4. watchdog

**What should be up** is the registry, as in runit (the folder exists, so it is wanted; a `down` mark says no). An entry is wanted up unless its last end was asked for: `by: kill`, or `self` with exit 0. `sleeping` belongs to the kernel's wake pass; `added` procs are only reported. No second list; a blueprint stays a build tool.

**Dead:** `stopped`, `by: self`, exit not 0. **Deaf:** `running`, but `state` gets no reply in 10 s on two passes. **Stuck** (agents, from `step.json`):

- `doing: llm` longer than its `llm_timeout` plus 60 s (the agent's own deadline failed);
- `doing: tool` longer than `stuck.tool` (1800 s);
- `waiting:` (failed llm call) longer than `stuck.stalled` (600 s): the act is `agent ctl retry`, not a restart;
- first line `idle` with messages in `inbox` for 300 s.

Idle, paused, parked or waiting on the user is not stuck.

**Policy** is a file the caller passes, rows like `limits.json`: `{"who","restart":"on-failure"|"always"|"never","max":3,"per":600,"backoff":10,"stuck":{...},"notify":"<address>"}`. Backoff doubles (systemd `RestartSec`, `StartLimitBurst`; OTP intensity). Act: `kill` if needed, then `start` (same instance, history restored). Over `max` in `per`: **gave up** (supervisord `FATAL`) until the proc runs healthy for `per` or someone starts it.

**Record.** Each pass appends `{t,path,saw,did,rc}` to a `watch.jsonl` the caller names. Counts and backoff come from it; no other state.

**Who runs it.** `aos-watch [--act] --policy F --log L <kernel>`: one pass, exit; without `--act` it only reports. Any timer calls it: an agent's, or the host's (cron, systemd timer) after `aos-boot`. The host is the last watcher. A one-shot cannot hang; a missed pass shows as an old `t`.

**Notify:** one mail to `notify` on giving up, none again for that proc until it recovers. **Never:** `rm`, edit an instance, clear history, restart what was stopped on purpose, act without a policy row.

Sections 5–8 continue in [fable-r1b.md](fable-r1b.md) (split for size).
