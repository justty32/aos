This file is about `llm reload` of the standard llm kernel: reading the model list again while it runs; details are at the end.

# kernel: implementation (reload)

← [implementation](readme.md)

Nothing here is required by the spec. Below, L is the endpoint of the standard llm kernel.

## llm reload

`L llm reload [--from <name>]` reads the model list again now: models, presets, keys (see "Model list" in [main.md](main.md)). No call is lost.

- All or nothing. If the file is missing or not JSON, or any entry cannot be taken, exit 1. stdout says every reason. The list in use stays and nothing is written. At a start, one bad entry is only left out.
- The list's `"limit"` is not taken: the one in use stays until the next start. When the file's differs, the output says so.
- `limits.json`, hooks, the hold and the ledger are not touched.
- Refused too when a row of `limits.json` names in `"model"` a model in use that the new list lacks: such a table would block every call. Change that row first.
- A call belongs to the list it came in under, until its answer. A waiting or running call goes out with that model record and key, even if the reload changed or removed them. Only later calls see the new list.
- While L is stopping: exit 1, `stopping`. Any other word is a wrong call: 2.

On success, exit 0. The first line is `read <path>: <n> models, <m> presets`. Then come `added:`, `gone:` and `changed:` lines for models, and `presets added:` and the like for presets. Empty ones are left out. If nothing differs, the line is `no change`.

One log line says who pressed (see "Who pressed" in [main.md](main.md)) and what happened, also for a refused reload. `llm models`, `llm presets` and the files under `X/llm/` then show the new list.

## Details

- A model whose key alone changed counts as changed. No key, or part of one, is ever shown.
- A `key_env` key is not read from the environment again: it was taken out at the start and is kept. A new `key_env` name works only if the process already has it.
- A broken `limits.json` is not checked against the new list.
