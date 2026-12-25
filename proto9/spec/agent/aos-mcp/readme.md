This file is the spec of aos-mcp, an agent extension: an MCP server that lets an outside CLI (for example Claude Code) call one agent's tools.

# aos-mcp: the aos-mcp extension

← [agent](../readme.md)

aos-mcp exists only as an agent extension. It is a stdio MCP server serving one agent. To list tools, it asks agent's `tools ls -j`; to call a tool, it uses agent's `tools call`. Message exchange follows MCP; this file covers only what the server does for agent.

Read this if you let an outside CLI use agent tools.

## Main

`ext` and the meta of the source folder: see aos-spec/base/ext. `tools ls -j` and `AOS_AGENT_SELF`: see aos-spec/agent. `tools call`, and disconnecting as cancelling: see aos-spec/agent/tools-call. Below, X is the endpoint of an agent.

### Who can add aos-mcp

An agent can carry aos-mcp at the agent level (`X agent ext`). To call tools, it must also carry tools-call.

### Adding and removing aos-mcp

- To carry aos-mcp from the start, list `aos-mcp` in `"ext"` in the source folder's agent-level meta (by default `S/agent/meta.json`).
- While running, `X agent ext add aos-mcp` and `X agent ext rm aos-mcp` add and remove it immediately. Nothing needs cleanup.

### Where aos-mcp's things are

Nothing is saved in the instance, and it accepts no aos requests. It receives MCP messages and is started by the outside CLI.

### aos-mcp when X stops and starts again

While X is stopped, requests fail; return an error per "Listing tools" and "Calling tools". Requests work again after X restarts.

### One server per agent

`aos-mcp [X]`: X is the agent's endpoint (absolute path). If omitted, use `AOS_AGENT_SELF` from env. If neither is present, do not start; return a non-zero exit code. Each agent therefore sees its own tools.

### Requests that are not right

The server answers and goes on with the next message:

- A line that is not UTF-8 or not JSON: the JSON-RPC error -32700, with id null.
- A message that is not an object, or whose id is not a string or a number: the error -32600, with id null.
- A request whose `params` is present and is not an object, or a `tools/call` whose name or arguments hold a lone surrogate: the error -32602, with its id. The tool is not called.
- A notification that is not right is ignored.

### Listing tools

For each MCP `tools/list`, request `X agent tools ls -j` again without caching. Return each tool's tooldef `name`, `description`, and `inputSchema`. If the request fails, return an error.

### Calling tools

MCP's `tools/call` uses `X agent tools call <name>`, with argument JSON on stdin. Exit code 0 means success; any other code means failure (MCP's `isError`). In both cases, the content is stdout from the call.

### Several calls at once

Allow concurrent calls without waiting for one another. When MCP cancels a call, close that call's connection (disconnecting is cancelling). Send no reply for the cancelled call.

### Notify when the list changes

A tool may add or remove tools, so list them again after every call. If the list differs from the last one returned, send MCP's `notifications/tools/list_changed`.

A change made without a call through this server (for example `X agent tools add` from elsewhere) is told too, within a few seconds. Where the server cannot see the agent's instance, it is told after the next call. A tool whose own tooldef text changes while the agent's list does not is noticed only at the next call.

## Contents

| Group | Name | What it is |
|---|---|---|
| Declaration | [decl.json](decl.json) | Read-only requires of an agent that carries aos-mcp: it carries the extension and `tools ls -j` answers; an MCP stdio exchange with `aos-mcp X` (and with X omitted) lists the same tools as `X agent tools ls -j`; `_note` names the heading of each |
