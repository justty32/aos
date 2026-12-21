This file is the spec of compact, an agent extension: replace a large earlier part of a long conversation with one summary entry.

# compact: the compact extension

← [agent](../readme.md)

compact exists only as an agent extension. `X agent compact` compacts once: hold the agent between steps (as `ctl pause` would), ask its own llm once for a summary, replace the earlier part with `history summarize`, let the agent go on, and send events with emit. This is syntactic sugar, not a separate mechanism. Leave system unchanged.

Read this if you compact an agent's conversation or write hooks that compact automatically.

## Why

As a conversation grows, each model call sends more content until it exceeds what the model can accept. compact uses the agent's existing stop between steps, llm, and history summarize to condense an old part into one entry so the conversation can continue.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | As an extension (who can add it, adding and removing, where things are, stop and start again), the hold (one at a time, a request from inside the round), which part is replaced, writing the summary, replacing, resuming, failure, events, automatic compacting, usage |
| Details | [main-detail.md](main-detail.md) | Edge cases of some rules in main: the status line, where to cut, llm call stdin, the summary entry's form, failure |
| Declaration | [decl.json](decl.json) | Read-only requires of an agent that carries compact: the extension is listed, `meta.json` ext; `_note` names the heading of each |
| Implementation | [impl.md](impl.md) | Not required by the spec: the time limit before the model call, recognizing a request from inside the round, the second request and `X/log`, the two shipped compacting hooks, `compact_auto` and `compact_idle`, where they are and how their thresholds are set |

Runnable files: none.
