This file covers before_tool, split from the branch "Hooks and events" of the agent spec: argument changes by -b hooks, who sees each copy, command-running tools, and before_tool and tool event JSON.

# agent: before_tool

← [agent](readme.md)

The hook interface, blocking hooks, several blocking hooks: see aos-spec/proc/hook. Calling a tool, inputSchema: see "Calling a tool" in main. Built-in events, "When blocked": see the branch [hook.md](hook.md). Below, X is an agent's endpoint.

## A before_tool -b hook can change arguments

A `-b` hook on `before_tool` can change this call's arguments without an extra flag. First check inputSchema against the model's arguments, then run the `-b` hooks on `before_tool`, then run the tool.

The hook's exit code and stdout decide:

- Non-zero, crash, or timeout: block per "When blocked"; return stdout to the model as the reason and result of this call.
- 0 with empty stdout (including whitespace only): pass unchanged.
- 0 with stdout `{"args": {...}}`: pass, replacing the call's entire arguments with these.
- 0 with anything else on stdout: pass with the arguments from before this hook, as if it changed nothing. Whoever registered the hook bears the risk. For what counts as "anything else" and the warning, see details.

## Changed arguments are not checked again

Do not check changed arguments against inputSchema again: pass them directly to the tool, which must protect itself.

Only arguments can be replaced, not the tool name or id.

## Several -b hooks change in turn

Run multiple `-b` hooks on one event in sequence per "Several blocking hooks on one event" in aos-spec/proc/hook; any block stops the chain. Each hook gets the `"args"` left by the previous hook.

- An earlier hook sees only changes made before it. A later hook can change arguments into a form the earlier one would block. To see the final copy, register last; to reorder hooks, rm and add again.
- Notify-only hooks work as before: queue them when the event occurs and give them the arguments from before any changes.

## Who sees the changed arguments

- The tool gets the changed arguments. The `tool` event's `"args"` contains them; if changed, also include `"orig_args"`.
- The model is not told about changes. Return the tool's output without a note; keep the model's original call in history.

## Only before_tool reads stdout

Read stdout only for `-b` hooks on `before_tool`. For other `before_` events (`before_received`, `before_llm`), follow aos-spec/proc/hook: ignore stdout from a `-b` hook with exit code 0, so it cannot change anything. Emitted events do not go through `before_tool`.

## When before_tool cannot be called

A `-b` hook on `before_tool` that cannot be called lets the call pass (see "A hook that cannot be called lets it pass"); treat it as leaving the arguments unchanged.

## Block command-running tools in before_tool

The spec does not limit tools that can run any command (such as run, or kernel exec wrapped as a tool). To block them, register a `-b` hook on `before_tool` that decides what passes. Inspect or change the command there too.

The hook must recognize which tools run commands and which argument fields contain them; tooldef stays unchanged. The spec does not govern such hooks. A release may ship one as an example, not registered by default.

## Event JSON of before_tool and tool

- `before_tool`: `{"agent", "name": tool name, "id": id of this call, "args": arguments of this call}`. If an earlier hook changed the arguments, also include `"orig_args"`: the model's original copy.
- `tool`: also has `"agent"`, `"name"`, `"id"`, `"args"` (plus `"orig_args"` if changed), and `"ok"` (success or failure), `"exit"` (the tool's exit code), and `"result"` (the result text).
- When the tool cannot be called (see "Cannot be called, and ran and failed" in aos-spec/base/req), `tool` has `"ok"` false and `"exit"` null, and `"result"` explains why in English.

For model calls, use the id in calls.

## Details

### A before_tool -b hook can change arguments

"Anything else" means: not a JSON object, arguments nested more than 100 deep, keys other than `"args"`, or `"args"` not an object.

Then the agent prints one English warning line on its own stderr (which goes into `X/log` per "Where the content comes from" in the log of aos-spec/proc) without telling the model. For example:

```
<time> agent: before_tool hook <name> printed something other than {"args": {...}}; ignored it
```

When the agent runs a hook, it joins the hook's stderr with its stdout (the agent's own rule). If the joined output has any text besides the rewrite (including text written to stderr), it counts as "something else" above, and the rewrite does not count. Redirect any other output elsewhere.
