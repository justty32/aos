This file is the spec of tools-call, an agent extension: call an agent's tool from outside through the agent.

# tools-call: the tools-call extension

← [agent](../readme.md)

tools-call exists only as an agent extension. `X agent tools call <name>` follows the same path as a model's tool call: argument checks, `before_tool`, execution, and the `tool` event. It runs separately from the agent's rounds and does not enter history. It adds exit code 4: the tool ran but failed.

Read this if you call agent tools from outside (for example aos-mcp) or build agents.

## Why

Normally only the model can call an agent's tools. An outside program wanting the same tool, checks, and hooks calls it through the agent instead of registering it again.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | As an extension (who can add it, adding and removing, where things are, stop and start again), `tools call`, exit codes, separate from rounds, cancelling, who can call it, events and ids |
| Declaration | [decl.json](decl.json) | Read-only requires of an agent that carries tools-call: the extension is listed, `meta.json` ext, a name `tools ls` does not list is not run (exit neither 0 nor 4, reason on stdout); `_note` names the heading of each |

Runnable files: none.
