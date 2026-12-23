This file covers cost and limits in the standard implementation: resource managers' cost decisions, our implementation's rules, what a kernel chooses, and alternatives.

# limit: cost and limits

← [std](../readme.md)

Cost is the difference between two readings. A resource manager (for example the llm kernel) can use it to allow, delay, or block calls.

The standard implementation uses a limit table: the word `limit`, file `limits.json`, exit code 5 for a blocked call, and no calls allowed under a broken table. An llm kernel preset may list models; use the first not blocked by a limit, never one chosen by the kernel itself.

The specs require none of this. Other implementations may omit limits or use alternatives, some described in ways.md. The llm kernel's `impl.md` in aos-spec/llm/kernel defines `llm limit`, readings, decision points, model-list presets, and handling a 5 returned from behind it.

Read this to work on the standard implementation, configure its limits, or consider limits for your own implementation.

## Why

aos costs include tokens, calls, storage, and human attention, not only memory and CPU. Each can guide a kernel's decisions, which specs leave to implementations. This part records our choices so limits share one format, outcomes are predictable, and blocked callers can see why.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Cost as differences between readings, three reading kinds, `limit`, `limits.json`, decisions, blocked calls, broken tables, what a kernel chooses; details at the end |
| Branch | [ways.md](ways.md) | Advice: tables, hooks, cost interfaces, measurement, running things, predictable decisions, stacked levels |

Runnable files: none.
