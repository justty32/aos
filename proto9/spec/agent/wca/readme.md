This file is the spec for wca, a subdomain of agent: an agent whose brain is on a web chat page, using one conversation on a webchat proc as its llm.

# wca: wca spec

← [agent](../readme.md)

A wca (webchat agent) asks the model by sending one message to its own conversation on a webchat proc (W), then waiting for the page to finish answering. wca's domain name is `wca`; it accepts requests only at X (words starting with `wca`) and keeps its own things under `X/wca/`.

Every agent rule applies to wca without any change in meaning, with one exception: on exit code 6, wca compacts and reruns automatically, as an exception to agent's "No automatic retry" (see the branch long). This spec adds only wca's own rules.

- All agent work (taking in messages, recording history, state, hooks, letters, timer, calling tools) happens on the aos side; the page only produces one turn's text.
- The earlier conversation stays on the page, and aos cannot see everything the page remembers; wca accepts this.
- wca is not eca: it has no screen or CLI. The page cannot call aos tools; the adapter reads tool calls from the page's text.

Main covers the webchat adapter and matching the conversation on the page. The branches cover as-wca, too long, the adapter's exit codes, and what it leaves alone and does not have.

Read this to connect a web chat page as an agent.

## Why

Some models are available only on a web chat page. wca uses one page conversation as the agent's model: conversation, tools, letters, and timer stay on the aos side, while the page only produces text.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | The webchat adapter (model, giving a name, no images), `AOS_AGENT_SELF`, tools |
| Main | [main-session.md](main-session.md) | Matching the conversation: send only what is new, switch conversations, paste everything, `wca session`, `wca new`, old ones are not kept |
| Branch | [as-wca.md](as-wca.md) | as-wca: which agent is a wca, where its things are, when it is stopped, which extensions it carries |
| Branch | [long.md](long.md) | Too long: forced compacting, forced cutting from the front |
| Branch | [exit.md](exit.md) | The adapter's exit codes |
| Branch | [scope.md](scope.md) | What it leaves alone and does not have |
| Declaration | [decl.json](decl.json) | Read-only requires of an agent that carries wca: listed, `wca ext ls` and `wca session` read words, the aspect folder has no `.exec` or `.sock`, `wca` meta; `_note` names the heading of each |
| Implementation | [impl.md](impl.md) | Not required by the spec: the layout of what is pasted, the tool description and how calls are read, the reminder, the English lines for compacting and cutting |

Runnable files: none. The implementation is outside this folder: the wca in `proto9/lib/agent/wca` (webchat-llm and others).
