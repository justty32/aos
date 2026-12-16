This file records the standard llm kernel's implementation choices: how the model list is recorded, the three agreed model names, limits, readings, when limits are checked, presets with model lists, and forwarding exit code 5; details are at the end.

# kernel: implementation

← [kernel](readme.md)

Nothing here is required by the spec. Another llm kernel may choose differently or have no limits (see aos-spec/impl/std).

Reading, the three kinds, `limit`, `limits.json`, "Judging", "Blocked by a limit", "A broken table lets nothing through": see aos-spec/impl/std/limit. `llm call`, preset, `--model`, `--from`, the queue, `llm presets`, "llm call exit codes": see main; the ledger: see the branch tokens; `before_call`: see the branch hook. Below, L is the endpoint of the standard llm kernel.

## Model list

The standard llm kernel's list is in `llm/conf.json` in its source folder, read once at start: a change counts only after a restart. One entry per model:

| Key | What it is |
|---|---|
| `"name"`, `"about"` | The model name, and the one sentence `llm models` prints |
| `"media": ["image"]` | It takes images; absent means no |
| `"media_out": ["image"]` | It returns images; absent means no. Separate from `"media"`: a model that returns images but takes none can be recorded |
| `"openai": {"url", "model"}` | L calls the upstream itself: the whole endpoint URL and the upstream's real name. This way returns no images |
| `"llm": [program, arguments...]` | Another llm is behind the name; a model that returns images uses `openai-image-gen` from the implementation file of aos-spec/llm |
| `"flags"`, `"efforts"` | The flags and thinking levels this model accepts |
| `"key_file"`, `"key_env"`, `"key_to_env"` | The file or environment variable the key is read from; the environment variable that passes it to another llm |
| `"timeout"` | Maximum seconds to wait for what is behind |

## Model names

The shipped fsm source folders write only capability names; which llm kernel is given with `$AOS_LLM_KERNEL` (see "llm call asks the model once" in [main-detail.md](main-detail.md)). An L meant for them records these three names; L may choose any other names:

| Name | Must be able to | Source folder using it |
|---|---|---|
| `smart-good` | Text only | `$AOS_HOME/src/fsm-text` |
| `smart-and-can-see-image` | Take images | `$AOS_HOME/src/fsm-image` |
| `smart-and-can-draw-image` | Take and return images | `$AOS_HOME/src/fsm-image-gen` |

- The shipped llm kernel source folder does not carry these three names: real names, URLs, and keys differ per machine and stay out of `$AOS_HOME` (see "No keys or machine settings" in aos-spec/base/home).
- Naming advice: lowercase English and `-`; state how strong first, then what it can do; no vendor, model number, or version.

## llm limit

The standard llm kernel provides limits under its `llm` domain: `L llm limit ls`, with the file `L/llm/limits.json`.

Without this file, there are no limits: record usage, but refuse no calls because of it.

## Readings of the llm kernel

Every call passes through L, so L measures these readings itself.

| Reading | Kind | From |
|---|---|---|
| `running` | held | Calls being sent concurrently |
| `calls` | used | Lines in the ledger |
| `in`, `out` | used | The ledger's `in`, `out` |
| `sec` | used | The ledger's `sec` |
| `stdin` | per call | This call's stdin size in bytes |

## When the llm kernel judges

First reject invalid calls with 2. For valid calls, L checks limits before `before_call` hooks and queueing.

- If a limit blocks the call, return exit code 5 without queueing or sending it. Add one ledger line with `rc` 5 and `in`, `out` null.
- If a held reading reaches a limit set to `wait`, queue the call, first come, first sent.
- Usage can exceed a limit by at most the calls currently being sent: L counts only what is already in the ledger.

## A preset with a list of models

A preset may list several models in order. Use the first model not blocked by a limit.

- If all models are blocked, a limit blocks the call.
- L never picks a model on its own. Do not replace a model given with `--model` or the model in a single-model preset.
- Add `"model"` to the reply: the name of the model used.

## A 5 from behind is passed back

If what is behind a model name returns 5 (for example another llm kernel blocking the call), pass back 5 and its stdout unchanged. Add no line from L.

"llm call exit codes" in main passes through only 3 and 2 and maps other non-zero codes to 1. The standard llm kernel also preserves 5, so a call blocked by an upper kernel is not mistaken for a retryable failure.

## Details

### Readings of the llm kernel

- A limit may also have `"model"`: count only that model's calls.
- `"who"` matches the name given with `--from`. It is self-reported, so this limit only guards against mistakes.
- `"run"` counts from L's latest start; sum `"day"` and `"total"` from ledger files.
- A call without usage adds 0 to `in` and `out`. For models that never report usage, limit `calls` instead.
- Deleting a ledger file lowers the totals and restores the corresponding allowance.

### When the llm kernel judges

- The `before_call` hooks see the selected model.
- A waiting call in `llm queue` is waiting on `running`.

### A preset with a list of models

- In `llm presets` and `L/llm/presets`, join model names with `,` in order. Names in such a list cannot contain `,`.
- Every listed model must accept the preset's flags. Otherwise, do not record the preset, and write one line to L's log.
- The selected model must accept flags supplied with the call. Otherwise, the call is wrong (2).
