This file is the spec for eca-a2a, an eca extension: while eca's screen is open, messages sent through the llm are put into the screen and answered by its CLI.

# eca-a2a: the eca-a2a extension

← [eca](../readme.md)

eca-a2a exists only as an eca extension. While the screen is open, an eca carrying it does not immediately block calls through the llm. It first puts this round's messages into the screen CLI's inbox. After delivery, it waits for the CLI to finish and returns that turn's answer. Only if the messages cannot be put in does it block per eca.

This spec covers only what eca does with it. The inbox location, message format, and which CLIs have an inbox are up to the implementation.

Read this to let an eca keep taking in messages while its screen is open.

## Why

While the screen is open, calls through the llm cannot start another CLI: two CLIs would work on the same conversation at once. eca-a2a sends messages straight into the open screen, so people can watch while the agent's messages still get answered.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | As an extension (who can add it, adding and removing, where its things are, stopping and starting again), putting into the screen, the answer, delivery failures, the switch |
| Branch | [events.md](events.md) | Event file: the five kinds of lines in `X/eca/a2a/events.jsonl` and its limit; a turn that goes on after the CLI's `Stop` |
| Branch | [interrupt.md](interrupt.md) | Stopping the turn: one Escape when a round put into the screen is cancelled or times out; a person's Escape on its turn drops the round as `ctl cancel` does |
| Declaration | [decl/](decl/check-main) | Read-only checks of an eca carrying eca-a2a, one program a page (main, events; probe: `eca help` and `eca ext ls` listing eca-a2a): it is an eca-level extension, accepts no requests; the event file and `waiting` are optional items. Putting into the screen, the answer, delivery failures and stopping the turn need an open screen and a real CLI and are not asked |
| Implementation | [impl.md](impl.md) | Not required by the spec: which CLIs have an inbox, how a message is wrapped for Claude Code, the default for T in "Delivered", how the switch is turned off, how a turn is stopped |
| Implementation | [impl-turn-end.md](impl-turn-end.md) | Not required by the spec: how the hook tells a turn that ended at the CLI's `Stop` from one that goes on |

Runnable files: none. The implementation is outside this folder: `ecaa2a.py`, `ecaa2arun.py`, `ecaa2aesc.py`, `ecaa2astop.py` and `eca-a2a-hook` in `proto9/lib/agent/eca/eca-a2a`.
