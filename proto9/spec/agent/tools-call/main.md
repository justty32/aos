This file contains main of the tools-call extension: the four parts of being an extension, `tools call`, exit code 4, independence from rounds, cancellation, callers, events, and ids.

# tools-call: main

← [tools-call](readme.md)

`ext` and the meta of the source folder: see aos-spec/base/ext. `ctl stop` and "Answer pending calls before stopping": see aos-spec/proc. How many seconds kill waits at most: see "kill lets it stop itself first" in aos-spec/proc/kernel. `.sock` and `.in`/`.out`: see aos-spec/base/req. tools, calling a tool, inputSchema, `AOS_AGENT_SELF`, cwd, "Exit code tells success", exit code 3, `before_tool`, the `tool` event, "When blocked", emit, `ctl cancel`, `ctl retry`, and source: see aos-spec/agent. Below, X is the endpoint of an agent.

## As an extension

### Who can add tools-call

An agent can carry tools-call at the agent level (`X agent ext`); there are no other preconditions.

### Adding and removing tools-call

- To carry tools-call from the start, list `tools-call` in `"ext"` in the source folder's agent-level meta (by default `S/agent/meta.json`).
- While running, `X agent ext add tools-call` adds it immediately.
- `X agent ext rm tools-call` removes it immediately: stop accepting `tools call`. Calls already running still finish. Nothing needs cleanup.

### Where tools-call's things are

Requests: `X agent tools call …`, a request to agent. There is nothing to save. The source supports no call; it is read-only.

### tools-call when X stops and starts again

On `ctl stop`, follow "Answer pending calls before stopping" in aos-spec/proc: accept no new calls once stopping begins. Kill running tools, return 4 per "Exit codes of tools call", send the end frame, then stop (a kernel's kill allows at most 5 seconds). Nothing carries on after restart.

## tools call

### tools call

`X agent tools call <name>`: call one of the agent's tools from outside through the agent. Read argument JSON from stdin; treat empty input as `{}`. Pass it unchanged to the tool unless a `before_tool` `-b` hook changes it, in which case pass the changed arguments.

- Follow the same path as a model call: find the tool → check inputSchema → `before_tool` (a `-b` hook can block or change arguments) → run → `tool` event. Skip or add no steps.
- Use the same env, cwd, and timeout as a model call (`AOS_AGENT_SELF`, the proc's cwd). Do not pass the caller's env or cwd.
- Only tools added with `tools add` can be called, using the names printed by `tools ls`.

### Exit codes of tools call

- 0: the tool ran and returned 0. Return its stdout unchanged, with nothing added.
- 4: the tool ran but failed (returned non-zero, timed out, or was killed midway). Return what it already printed on stdout. If agent killed it, add an English explanation on a new line afterward. Some work may already be done; whether to send again depends on the tool.
- Other non-zero: the tool did not run (no such tool, arguments not a JSON object or nested more than 100 deep, failed checks, or a hook block). Explain the reason in English on stdout. For a block, name the hook followed by its reason. The call can be sent again.

Where agent returns failed-check or block reasons to the model as a tool result, an outside call returns them to the caller instead, with the exit code defined here.

### Exit code 4

"Exit code tells success" in agent has one extra case: exit code 4 applies only to tools call and means the tool ran but failed, possibly after doing some work. In that rule, "Any other non-zero: it was not accepted or not done; you may send it again if you want" means codes other than 3 and 4.

### Separate from rounds

tools call runs separately from the agent's rounds: it does not wait for idle, works while busy or paused, and allows concurrent calls.

It does not enter history, count toward `done`'s `"tools"`, or change status. `ctl cancel` and `ctl retry` affect only the agent's rounds, not outside calls.

### Cancelling tools call

Over `.sock`, if the caller closes the entire connection before receiving the full reply, agent kills the tool and still sends the `tool` event. Closing only the write half (after sending stdin) does not count. Calls over `.in`/`.out` cannot be cancelled.

### Who can call tools call

Anyone who can say to the agent can call, as with agent's emit.

### Events and ids of outside calls

The `before_tool` and `tool` events look the same for model and outside calls; they do not identify the caller.

For outside calls, agent assigns ids that do not repeat among those calls. It should avoid ids of tool calls currently running in this agent (from the model or outside). This is only advice; a clash is not an error.
