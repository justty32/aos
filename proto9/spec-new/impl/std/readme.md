This file is the entry of the standard implementation's choices: where the specs leave a choice, what our own implementation of aos chooses; no other implementation has to choose the same.

# std: the standard implementation

← [impl](../readme.md)

A kernel's internal logic is free; anything goes. The specs say only what every implementation must answer: the calls, the exit codes of those calls, and the layout. How a kernel decides (limits, costs, which model, what order) is the implementation's own business.

This folder describes one implementation: the standard one we provide. It is an application built on the specs. Anyone can build something else, decide differently, and still follow the specs. Nothing here is required by them.

The choices that belong to one domain are in that domain's own `impl.md` (see "Implementation files" in aos-spec/spec). This folder holds the choices several domains share, organised by topic.

## Contents

| Group | Name | What it is |
|---|---|---|
| Subdomain | [limit/](limit/readme.md) | Cost and limits: how the standard implementation judges by cost; `limit`, `limits.json`, exit code 5 when blocked, a broken table; ways to do it. The llm kernel's own limits are in the `impl.md` of aos-spec/llm/kernel |

Runnable files: none.
