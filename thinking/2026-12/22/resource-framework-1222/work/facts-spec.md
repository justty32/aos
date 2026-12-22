This file records proto9's spec format, resource units, model pricing, and retired declared-cost system.

Paths are relative to `proto9/` except `thinking/` (repo root), `../llm_proxy/` (sibling repo), and archive filenames. Code and JSON citations use functions or keys.

## Spec format

- Prose folders have `readme.md` with intro and final `Contents` or a link to `index.md`; `main/` has no entry. The blocks are Intro, Main, Branches, Details; omit empty blocks. `spec/spec/structure.md` ("readme.md and index.md", "When it becomes a folder"); `spec/spec/main.md` ("A spec has four blocks"); `spec/spec/writing.md` ("Layout").
- For conformance a folder needs a decl file or executable check. Read all four places: `decl`, `decl.json`, `.decl`, `.decl.json`. `decl` and `.decl` can be executables or folders; recurse, reading `.json` and running other executables, skipping dot names inside. Executables get no arguments and are required. New folders use executables in `decl/`; checks that change things or wait go in opt-in `test/`. `spec/base/decl.md` ("A spec folder", "Places of decl files", "Executable checks"); `spec/spec/writing-decl.md` ("Where"). Change record: `thinking/2026-12/21/decl-exec-1221/README.md` ("decl-exec-1221"); exact commit `cf583838b` UNVERIFIED.
- JSON decls are objects, arrays of entries, or quoted Bash commands. `requires` is the object's mandatory, possibly empty array of checks. Default mode is Bash; stdin mode sends JSON. Exit 0 passes; only stdin inst objects with `"optional": true` can fail without preventing a fit. Bad files or entries prevent a fit. `spec/base/decl.md` ("One decl file", "The two ways", "A spec folder", "Result of a require"); `spec/spec/writing-decl.md` ("Required and optional").
- One tree version (`0.1.0`); no per-spec versions or version dependencies. Cite earlier specs as `aos-spec/<path>` and rules by heading. No inheritance or `include`; decl `$ref` reuses JSON values or entries, and `$AOS_DECL_CHECKER ... --spec ...` sub-checks another spec. `spec/readme.md` ("spec", "How to read"); `spec/spec/main.md` ("Between specs"); `spec/spec/writing.md` ("Links"); `spec/base/decl.md` ("One decl file", "Environment"). Old `include` retired: `thinking/2026-12/20/decl-v2-1220/README.md` ("D7 What retires (ruling 1)").
- `spec/spec/speccheck.py` (`check_names`, `check_contents`, `check_file`): names, entry files, contents coverage/placement, UTF-8, first-line shape, headings, no numbered lists, up-link and local-link shape and targets. Size only warns (4 KiB `readme.md`, 8 KiB other Markdown). Layout only; `--same-as` is separate (`spec/spec/.exec`, "What is checked").

## Folders

`spec/user/` and `spec/llm/costs/` are absent. Sources for the list: direct listings of `spec/` and `spec/llm/` (see both `readme.md` files, "Contents").

```text
agent: aos-mcp attention compact decl eca goal image llm-self mail main test timer tools-call wca
base: cmd decl ext home req test
impl: cpp py std
llm: kernel tooldef
other: peer
proc: decl hook kernel ns portable test updatable
spec:
webchat:
```

## Units

- Tokens (`in`, `out`): "input and output token counts"; `sec`: "seconds taken" (`spec/llm/kernel/tokens.md`, "usage in the reply", "Ledger").
- CPU: `cpu <cores>`, "how many cores they used over the last reading"; per slot, "cpu seconds: used so far". Memory: "memory bytes: now" (`spec/agent/eca/kernel/queue.md`, "eca-kernel queue lines"); namespace `mem`: "a positive integer in bytes" (`spec/proc/ns/main-detail.md`, "mem and cpu: usage limits").
- Calls: `calls`, "Lines in the ledger" (`spec/llm/kernel/impl/main.md`, "Readings of the llm kernel").
- USD: Claude Code `total_cost_usd` is "since the start" of the turn (`spec/agent/eca/impl/main.md`, "usage.jsonl"), not a price or llm-kernel reading (`spec/llm/kernel/impl/main.md`, "Model list", "Readings of the llm kernel").
- Attention: `chars`, "a Chinese character 1, a foreign word 1, code 0"; also `lines`, `terms`, `figures`, `options`. Limits include waiting asks, item counts, `chars_used` and `tr_chars` (`spec/agent/attention/standard.md`, "What a reading counts", "The limits"). "Each cost keeps its own unit" (`spec/impl/std/limit/main.md`, "Cost is the difference of two readings").

UNVERIFIED: exhaustive `usd|price|money|dollar` and `unit` matches; no shell search tool was available.

## Price per model

No in proto9's llm-proxy/llm kernel: no model price key; presets use `name`, `model`, `args`, `about`. `llm-setup` links the node's config. `spec/llm/kernel/impl/main.md` ("Model list"); `lib/llm/kernel/llmkconf.py` (`model_in`, `preset_in`); `tool/llm/README.md` (step 2). Separate LiteLLM rates: `../llm_proxy/model_prices_and_context_window.json` (`input_cost_per_token`, `output_cost_per_token`), not its AOS config (`../llm_proxy/aos/conf.json`, `models`, `presets`).

## Retired declared cost

Archive: `thinking/2026-12/21/resource-framework-1221/old-cost/`.
- Optional `.cost` table or executable declared call or object costs; `aos cost` did not run X (`proto9_spec_base_cost.md`, ".cost", "The cost table"; `proto9_spec_base_cmd_cost.md`, "aos cost calls nothing").
- Object-chosen units: tokens (in/out), seconds, calls, `mem`, `disk`, ECA slots (`proto9_spec_base_cost.md`, "One cost", "The cost table"; `as-eca-cost-section.md`, "What eca declares a call costs").
- Approximate amounts, ranges, unknowns, nested values or prose; omitted was not zero. Do not combine kinds; compare claims with later measurements (`proto9_spec_base_cost.md`, "One cost", "A declared cost is a claim").
- Longest word prefix wins; output is key, TAB, JSON, not an aggregate (`proto9_lib_base_cmd_aoscost.py`, `entries`, `lines`).
- Archive gives no reason. User ordered deletion and said cost was "too crude" and needed redesign (`thinking/2026-12/20/cost-rm-1220/README.md`, title section; `thinking/2026-12/21/resource-framework-1221/brief.md`, "What the user said (verbatim, the source of truth)").
