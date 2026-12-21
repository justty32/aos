This file covers the branch "Usage" of the agent spec: reading usage from llm replies, keeping the latest usage and total, printing them with `X agent tokens`, and sending the llm event after a model call; details are at the end.

# agent: usage

← [agent](readme.md)

`"usage"` in the llm reply: see "The reply may carry other keys" in aos-spec/llm and "usage in the reply" in aos-spec/llm/kernel. Log suggestions: see "Logs of subdomains" in the log of aos-spec/proc. Asking the model, "Carry on from the instance": see main. Built-in events, `tool`, `llm_failed`: see the branch [hook.md](hook.md). Below, X is an agent's endpoint.

## agent reads usage

The agent reads `"usage"` in the llm reply.

- If it is not an object, or `in` or `out` is not a non-negative integer, treat it as absent. This is not an error; still use the reply.
- Keep other keys (such as `"cached"`, `"calls"`) unchanged without reading them.
- Whether `in` includes cached input is not specified; each provider handles it. The agent uses the numbers the llm returns.
- Absent means unknown: the agent does not estimate or fill in 0.
- Do not put usage in the history entry: neither `history ls -j` nor history sent to the llm includes it.

## Five extra usage keys

If the llm knows them, it can add the five keys below, all non-negative integers. Treat an invalid key as absent; still use the rest of the usage.

- `cache_read`: input read from cache. `cache_write`: input written to cache. `fresh`: input not from cache.
- `turns`: the number of round trips with the model in this call. For example, one call through a CLI wrapper may make several trips as the CLI calls tools itself; for Claude Code, this is `num_turns` at the top level of its JSON reply.
- `ctx`: the size of everything sent in the last trip, that is, the current conversation size. `in` may be the sum over all trips (for example through a CLI wrapper) and several times larger than `ctx`.

## agent keeps last and total

The agent keeps two records:

- last: the latest model call's usage, unchanged; if that call had none, it is unknown.
- total: since this agent first started, the number of successful calls (exit code 0, readable reply), how many had usage, and the sums of `in` and `out`. Also sum `cache_read`, `cache_write`, and `fresh` where present; a call without a key adds nothing, and a key never present is not listed. Do not sum other keys.

Both follow "Carry on from the instance" in main: they keep counting after a restart. There is no command that resets `total`. `last` becomes unknown after `compact` and after `clear`, until the next model call.

## tokens

`X agent tokens`: print two lines.

```
last TAB in TAB out
total TAB calls TAB in TAB out
```

Write unknown values as `-` (last unknown; no usage at all in total). If some calls had no usage, print a third line `(N calls without usage)`. For the five keys and `-j`, see details.

last's `ctx` (or `in` if there is no `ctx`) is roughly the current conversation size; total is the overall usage. Do not mix them up.

Only the latest usage and the total are available. The command uses the same word as "llm tokens" in aos-spec/llm/kernel, not usage.

## The llm event

Send the built-in event `llm` after each successful model call (exit code 0, readable reply). emit cannot send it.

- Event JSON: `{"agent", "sec": seconds taken (may have decimals)}`.
- If the reply has readable usage, include `"usage"` unchanged; treat unreadable usage as absent and omit it from the event.

The event JSON of `tool` and `llm_failed` also includes `"sec"`. Omit it from an `llm_failed` whose `exit` is null (the call never went out).

## No per-call ledger

The spec does not define a per-call record (ledger), and the agent does not keep one. To keep one, register a notify hook on `llm` and `tool` and write it yourself. Per the log suggestions in aos-spec/proc, do not call it log or put it in `X/log`.

With an llm kernel, that side already has a ledger (see "Ledger" in aos-spec/llm/kernel).

## Details

### tokens

After out on both lines, print the five keys where known, also separated by TAB; omit unknown keys:

- `cache read R write W` (omit the whole field if both are unknown), `fresh F`.
- For last, also print `turns N`, `ctx N`.

For example:

```
last TAB 242877 TAB 1237 TAB cache read 240326 write 2541 TAB fresh 10 TAB turns 5 TAB ctx 48000
```

`-j`: print one line of JSON `{"last": usage as is or null, "total": {"calls": N, "known": N, "in": N, "out": N}}`. If total summed `cache_read`, `cache_write`, or `fresh`, include those keys too.
