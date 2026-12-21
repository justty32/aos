This file contains the details of main of the compact extension; each section uses the corresponding rule's heading from main.

# compact: details

← [compact](readme.md)

## Which part is replaced

If the cut falls between an assistant entry containing calls and its tool results, move it back to before that assistant entry.

## Writing the summary

stdin:

```
{"system": <its system>, "history": [<the part to replace>..., <last user entry: English text asking for a summary + the instructions>], "tools": [], "agent": <this agent's endpoint>}
```

As in any agent llm call, `"agent"` is left out when the agent has no endpoint (see "Calling the llm" in aos-spec/agent).

## Replacing with the summary

The replacement entry:

```
{"role": "user", "text": "(summary of N earlier entries, compacted <time>)\n<summary>"}
```

The fixed English first line identifies it as a summary. Add no keys. Write the time as `2026-12-07T15:02:11Z`.

## compact fails

- When the llm returns 3, do not park or send `parked`: agent's parking applies to a round, and this is not a round.
- When the llm returns 3, do not send `llm_failed` either; send only `compact_failed`.
- Do not retry automatically; call compact again to try again. A hook on `llm_failed` that calls `ctl retry` should not do so when it sees `"compact": true`: there is no stopped round, so `ctl retry` would return non-zero.
- On `ctl stop` midway, abandon this compact and leave history unchanged. The caller gets `agent stopped` per "listen at stop" in agent. Do not send `compact_failed` for a compact abandoned this way.
- If the caller gives up or disconnects midway, finish anyway; do not abandon the compact. The result goes to the `compacted` or `compact_failed` event and one line in `X/log`.
- `ctl stop` abandons the compact in any phase, also before the model call, with no `compact_failed` (as above).
