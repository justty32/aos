This file is the spec for eca, a subdomain of agent: an agent with a screen that uses the CLI in the screen as its llm.

# eca: eca spec

← [agent](../readme.md)

eca (external coding agent) is an agent with a screen: a CLI (for example Claude Code) running in a terminal that stays open and that a person can attach to. Its llm is a CLI adapter that passes each model call to this CLI to complete. eca's domain name is `eca`; it accepts requests only at X, and only when the first word is `eca`. A first word such as `eca-kernel` or `eca-usage` is not eca's.

Every agent rule applies to eca without any change in meaning, with one exception: `X agent history rm`, `set`, and `summarize` are refused, because the CLI keeps the conversation (see main). This spec adds only eca's own rules. Main covers the CLI adapter and screen (open, close, watch, peek). The branches cover as-eca, the llm time limit, the usage record, a new conversation every round, clear, event files written by hooks, and the command eca-usage. eca's own extensions eca-a2a and claude are subdomains, and so is the eca kernel, which gives each CLI a slot on one computer.

Read this to connect a CLI as an agent, or to open the screen to watch it work or take over.

## Why

A coding CLI calls tools, edits files, and completes a whole task itself. eca uses this CLI as the agent's model, while the agent's conversation, letters, timer, and hooks work as usual. People can also open the screen for the same conversation to watch it work or take over.

For the contents of this folder, see [index.md](index.md).
