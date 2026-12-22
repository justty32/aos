Design brief for fable, astra and argon, line agent-ops-1222: one investigation, three parts (agent top, watchdog, agent fork) and how they relate.

# Brief: agent top, watchdog, agent fork (2026-12-22)

You are one of three designers: **fable**, **astra**, **argon**. You each draft alone, then read the other two drafts and answer them point by point, then converge on one design plus a few real forks for the user. opus moderates and does not design. Write in English. No implementation in this round; do not write spec pages or code.

## What to read (only these; do not roam the repo)

Paths are relative to the repo root `~/repo/aos`; the line folder is `thinking/2026-12/22/agent-ops-1222/`.

1. `work/quotes.md`: his words, verbatim Chinese. **They win over everything below.**
2. `work/facts-kernel.md` (kernel, proc states, start/sleep/wake, boot, blueprint, chores), `work/facts-agent.md` (what an agent exposes: status, goal, queue, mail, tokens, hooks), `work/facts-fork.md` (source vs instance, save.json fields, eca sessions, portable/updatable). Verified facts; open a source file only if a fact there is unclear, and keep it small.
3. `work/live-snapshot.md`: real read-only output from the live tree today (kernel help, `ls -l`, `agent status`, `tokens -j`, goal, folder shapes, save.json keys, a proc log).
4. Related, read only the summary at the top: `thinking/2026-12/22/resource-framework-1222/design.md` (cost types as specs, readings in raw units, money/time as hubs). "How much spent" in top should fit it, not invent a second ledger.

## The three items (his approval, 12-21 evening, and 12-22)

- **agent-top**: one screen showing all agents: who is running, **waiting on whom**, **how far along**, **how much spent**. He: 「這太重要了…CP值很高」. Today the window answers by running `kernel ls`, reading mailboxes and the progress file by hand.
- **watchdog**: after boot, bring up what should be up; detect stuck or dead ones and restart; **notify a person only if it can't fix it**. Today: `aos-boot` brings up the top kernel, the window patrols, `chores` timers and a `timer_failed` hook are a hand-made version.
- **agent-fork**: copy one agent into another, **including what it learned**, not just its settings. Today (12-21) sol was made by copying astra's source folder and editing a few lines, then exec'ed three times; history, compacts and anything learned were not carried.

Related items he ranked (do not design them, but do not block them): forcing signals to agents (stop, pause; "low priority, the kernel has the pid"), tree snapshot and rollback (v0.2), portable/updatable/sleepable ("has weight"), self-growing agent framework (one of three headline outcomes; fork serves it), token management across the agent network (headline; top serves it).

## The lesson that holds

On 12-20 he threw away a large plan: 「一整套計劃都太蠢了」. His own eca-kernel: take the request, answer, exit 0; the caller obeys or not. So: **small formats, small tools, each part optional, no central daemon that must exist, no hidden magic.** Prefer reading what procs already expose over adding new state. Interfaces are for AI callers first (explicit parameters, consistent names, small and orthogonal); a human screen is a thin layer on top. Follow Unix / plan9 precedent wherever it answers a question, and say which: `ps`/`top` and `/proc/<pid>/status`, plan9 `/proc` and `ps`; `init`/inittab `respawn`, daemontools/runit `supervise` and `sv status`, supervisord (`autorestart`, `startretries`, `FATAL`), systemd (`Restart=on-failure`, `RestartSec`, `StartLimitBurst`, `WatchdogSec` with `sd_notify`), Erlang/OTP supervisors (restart intensity per period); `fork(2)` (child is a copy, new pid, parent unchanged; what is shared vs copied), `git clone`/branch, CRIU checkpoint/restore, a CLI's own session fork/resume if facts show one. Ask the user only what precedent does not settle.

Hard limits: the live tree `~/aos/run` is not touched by this design work. The design itself may describe tools that act on a tree; say which acts are read-only and which change things, and keep the changing ones explicit and opt-in.

## What your draft must answer

About 9 KB at most, numbered sections:

1. **Summary**, one paragraph: the three parts and the one idea that ties them.
2. **Shared facts layer**: what state an agent (and any proc) exposes that all three parts use; what is missing today and the smallest addition (a field, a file, a request word). Name each with exact words, and whether it is a read of a file or a request.
3. **agent top**: the data model of one row (columns, each with its source and cost to read), "waiting on whom" and "how far along" defined precisely from facts, "spent" in raw units (and money only through the cost-type conversion). The program shape: an AI-first command (`-j` JSON lines, like `ls -j`) plus a human screen; does it walk nested kernels; snapshot vs live refresh; where it lives (a tool, a kernel word, an agent word).
4. **watchdog**: "what should be up" (where that list comes from: kernel registry and its states, a blueprint, a file; precedent); detecting dead vs stuck (exact signals and thresholds; stuck for an LLM agent is not the same as for a daemon); the restart policy (fields, defaults, give-up rule, backoff); who runs the watchdog and who watches it; "notify a person" (how, to whom, once not repeatedly); what it never does.
5. **agent fork**: exact semantics (what is copied, what is reset, what is shared, what the child gets as identity); "what it learned" defined from facts (save.json fields, compacts, system, tools, hooks, timers, mail, eca CLI sessions); fsm agents vs eca agents; fork of a running vs stopped agent; the command shape and where it lives; what happens to absolute paths, mail, goal, timers, usage counters; relation to portable/updatable/source.
6. **How the three relate**: e.g. top's data feeds the watchdog's stuck test; the watchdog's restart record shows in top; fork uses the same "instance contents" description as portable; one shared vocabulary.
7. **Steps**, each useful alone, smallest first (a read-only one first).
8. **Forks for the user**: at most 4, only real direction or naming questions with no clear precedent, each 2–3 options with plain consequences, your recommendation first.

Do not edit any file except your own output.
