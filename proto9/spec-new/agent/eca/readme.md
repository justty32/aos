This file is the spec for eca, a subdomain of agent: an agent with a screen that uses the CLI in the screen as its llm.

# eca: eca spec

← [agent](../readme.md)

eca (external coding agent) is an agent with a screen: a CLI running in tmux (for example Claude Code). Each screen uses its own tmux server. eca therefore runs only where tmux runs: on unix, and on Windows inside WSL. Its llm is a CLI adapter that passes each model call to this CLI to complete. eca's domain name is `eca`; it accepts requests only at X (words starting with `eca`).

Every agent rule applies to eca without any change in meaning; this spec adds only eca's own rules. Main covers the CLI adapter and screen (open, close, watch, peek). The branches cover as-eca, the llm time limit, the usage record, a new conversation every round, and event files written by hooks. eca's own extensions eca-a2a and claude are subdomains.

Read this to connect a CLI as an agent, or to open the screen to watch it work or take over.

## Why

A coding CLI calls tools, edits files, and completes a whole task itself. eca uses this CLI as the agent's model, while the agent's conversation, letters, timer, and hooks work as usual. People can also open the screen for the same conversation to watch it work or take over.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | CLI adapter, images, the same conversation, blocked while the screen is open, three things left alone, `AOS_AGENT_SELF` |
| Main | [main-screen.md](main-screen.md) | The screen: `open` (`-a`, `--wait`), `close`, `watch`, `peek` |
| Branch | [as-eca.md](as-eca.md) | as-eca: which agent is an eca, where its things are, when it is stopped, extensions at the eca level |
| Branch | [timeout.md](timeout.md) | The llm time limit: three hours by default for the CLI adapter |
| Branch | [ledger.md](ledger.md) | The usage record: `X/eca/usage.jsonl` |
| Branch | [restart.md](restart.md) | A new conversation every round |
| Branch | [events.md](events.md) | Event files written by hooks: write only what is read, the steps event file and its limit |
| Subdomain | [eca-a2a/](eca-a2a/readme.md) | The eca-a2a extension: while the screen is open, put messages into the CLI in the screen |
| Subdomain | [claude/](claude/readme.md) | The claude extension: when the CLI is Claude Code, which duties its own features take over and how aos stays in charge |

Runnable files: none. The implementation is outside this folder: the eca in `proto9/experiments/agent-1207` (eca-llm and others).
