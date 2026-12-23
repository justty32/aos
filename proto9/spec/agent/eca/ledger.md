This file is the "the usage record" branch of the eca spec: each CLI response containing usage adds a line to `X/eca/usage.jsonl` for people and status pages.

# eca: the usage record

← [eca](readme.md)

usage and "Five extra usage keys", `"round"`: see aos-spec/agent. `X/log`: see the log of aos-spec/proc. The compact call that writes a summary: see "Writing the summary" in aos-spec/agent/compact. Time format: see "Format" in the log of aos-spec/proc. The CLI adapter: see main. Below, X is the endpoint of an eca.

## usage.jsonl

Whenever the CLI adapter receives a response containing usage from the CLI, append one JSON line to `X/eca/usage.jsonl`:

```
{"at": when this call ended, "sec": how many seconds it took, "kind": "round", "compact", or "own", "cli": the CLI response}
```

- `at` is UTC, written as `2026-12-12T07:30:00Z`; `sec` may have decimals. `cli` is the CLI response unchanged except for removing the answer text and masking the inputs of denied tool calls: each string in `permission_denials[].tool_input` is cut to a bounded size and has anything that looks like a key or password replaced by `***`, and each input is then cut to 4096 bytes of JSON, the same masking and bounds the tool input of the steps record gets (the hook that writes it); `tool_name` and the shape of each entry stay. The file is created readable by its owner only.
- One call may receive several such responses (see "Joining a running turn" in main): one line each, in order. `at` is the same for all of them; `sec` counts up to that response.
- `kind`: `round` for a round; `compact` for the compact call that writes a summary (stdin has no `"round"`); `own` for a turn of the CLI's own, taken with no call running (see [background.md](background.md)), with `sec` counted from the reply before it. Record usage even if the CLI reports that the call failed.
- If the CLI returns no such response, or the response has no usage, record nothing.
- If the file exceeds 1 MiB, first rename it to `X/eca/usage.jsonl.1` (replacing any old `.1`, so only one is kept), then write this line into a new file.
- A failed write does not affect the call: answer as usual and write only a one-line warning in `X/log`.
- This ledger is for people and status pages (for example to check the time since the last model call or whether the cache is still warm); the agent does not read it.

### usage returned by the adapter

The CLI adapter's usage returned to the agent includes `cache_read`, `cache_write`, `fresh`, `turns`, and `ctx` when known. How one CLI's fields map to these is up to the implementation.
