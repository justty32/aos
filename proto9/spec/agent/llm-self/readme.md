This file is the spec of llm-self, an agent extension: include `AOS_AGENT_SELF` and `AOS_KERNEL` in env when agent calls the llm.

# llm-self: the llm-self extension

← [agent](../readme.md)

llm-self exists only as an agent extension. It gives the llm program the same two extra env variables as tools, allowing it to find this agent and the kernel that manages it.

Read this if you write an llm program that needs to call back to the agent.

## Main

`ext` and the meta of the source folder: see aos-spec/base/ext. `AOS_KERNEL`: see aos-spec/proc/kernel. Running the llm, calling a tool, `AOS_AGENT_SELF`, and `--from`: see aos-spec/agent. Below, X is the endpoint of an agent.

### Who can add llm-self

An agent can carry llm-self at the agent level (`X agent ext`); there are no other preconditions.

### Adding and removing llm-self

- To carry llm-self from the start, list `llm-self` in `"ext"` in the source folder's agent-level meta (by default `S/agent/meta.json`).
- While running, `X agent ext add llm-self` adds it immediately; include the variables from the next llm run onward.
- `X agent ext rm llm-self` removes it immediately; omit the variables from the next llm run onward. A call in progress still finishes. Nothing needs cleanup.

### Where llm-self's things are

There is nothing to save, and it accepts no requests.

### llm-self when X stops and starts again

There is nothing to carry on; include the variables as usual while the extension is carried.

### env when calling the llm

When agent runs the llm, also include these in env:

- `AOS_AGENT_SELF`: this agent's endpoint (absolute path), as given to tools.
- `AOS_KERNEL`: the managing kernel's endpoint, or the agent's own endpoint when it carries the kernel domain. This is the same value tools get. Omit it when no kernel manages the agent.

### The llm adds from itself

The llm program therefore has `AOS_AGENT_SELF`. To include from in its say, ask, and chat calls, it writes `--from` itself. Without it, there is no from; nobody adds it for the llm.

## Contents

| Group | Name | What it is |
|---|---|---|
| Declaration | [decl.json](decl.json) | Read-only requires of an agent that carries llm-self: the extension is listed and `X/agent/meta.json` names it in `"ext"`; `_note` names the heading of each |
