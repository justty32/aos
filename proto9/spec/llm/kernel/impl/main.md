This file is the main part of the standard llm kernel's implementation: the model list, the three agreed model names, limits and readings, model-list presets, forwarding 5, hold file, who pressed; details at the end.

# kernel: implementation (model list, limits, hold)

← [implementation](readme.md)

Nothing here is required by the spec. Another llm kernel may choose differently or have no limits (see aos-spec/impl/std). Its notices are in the branch [notify.md](notify.md).

Reading, the three kinds, `limit`, `limits.json`, "Judging", "Blocked by a limit", "A broken table lets nothing through": see aos-spec/impl/std/limit. `llm call`, preset, `--model`, `--from`, the queue, `llm presets`, "llm call exit codes": see main; the ledger: see the branch tokens; `before_call`: see the branch hook. Below, L is the endpoint of the standard llm kernel.

## Model list

The list is one file, `conf.json`, placed by the node. L looks at `X/llm/conf.json` first (X is the instance; it may be a link into the node's working place), then at `llm/conf.json` in its source folder. It reads it when the llm part starts (proc start, each `ext add llm`): a change counts only after that, or after [`llm reload`](reload.md). Relative paths resolve from the folder of the file the link points to. One entry per model:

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

Presets: `"presets": [{"name", "model", "args", "about"}]`; `"model"` a name or an ordered list, `"args"` flags as argv, `"about"` the sentence `llm presets` prints.

## Model names

The shipped fsm source folders write only capability names; which llm kernel is given with `$AOS_LLM_KERNEL` (see "llm call asks the model once" in [main-detail.md](../main-detail.md)). An L meant for them records these three names; L may choose any other names:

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

`L llm limit set <number> <max>` changes one limit's `"max"` (see "limit" in aos-spec/impl/std/limit); it takes `--from` like the buttons of the branch queue. A limit on `running` has a `max` of at least 1: a table with less there is broken, and `limit set` refuses it with 2. To stop sending, use `hold`.

The limit in the first line of `llm queue` is the smallest `max` of the `running` limits for everyone together (`"who": "all"`, no `"model"`, not `warn`); without one, the list's `"limit"`.

## Readings of the llm kernel

Every call passes through L, so L measures these readings itself.

| Reading | Kind | From |
|---|---|---|
| `running` | held | Calls being sent |
| `calls` | used | Calls sent |
| `in`, `out` | used | The ledger's `in`, `out` |
| `sec` | used | The ledger's `sec` |
| `stdin` | per call | This call's stdin size in bytes |

## When the llm kernel judges

First reject invalid calls with 2, then check limits, before `before_call` hooks and queueing.

- If a limit blocks the call, return exit code 5 without queueing or sending it. Add one ledger line with `rc` 5 and `in`, `out` null.
- If a held reading reaches a limit set to `wait`, queue the call, first come, first sent.
- Judge the first waiting call again before sending it. If a limit now refuses it, it gets 5; a broken table, 1.
- A hold only stops sending.
- `calls` is judged including this call: `max` N lets N calls be sent. It counts ledger lines without `"sent": false`, plus calls being sent and not in the ledger yet.
- `in`, `out`, and `sec` can exceed a limit by what the calls being sent use.

## A preset with a list of models

A preset may list several models in order. Use the first model not blocked by a limit. Choose again when the first waiting call is judged again; the call is sent to the model chosen then.

- If all models are blocked, a limit blocks the call.
- L never picks a model on its own. Do not replace a model given with `--model` or the model in a single-model preset.
- Add `"model"` to the reply: the name of the model used. A reply that already has `"model"` keeps its own.

## A 5 from behind is passed back

If what is behind a model name returns 5 (for example another llm kernel blocking the call), pass back 5 and its stdout unchanged. Add no line from L.

"llm call exit codes" in main maps codes other than 2 and 3 to 1; keeping 5 tells a call blocked by an upper kernel from a retryable failure.

## The hold across a restart

The standard llm kernel keeps the hold in `L/llm/hold.json`, written through a temporary file: `{"who", "since", "until", "reason"}`, times as in `llm queue`, `"until"` null until `go`. No file: not held. A file that cannot be read: held until `go`, with one log line.

## Who pressed

The log, `llm queue`'s first line, and the dropped line show L as `X itself (<rest of the path>)`, `-` as `unknown (no --from)`. The log has a name whole (unprintable: `?`); the other two at most 40 characters, its end after `...`, all but letters, digits, `. _ / -` as `?`. A reason is one line, at most 200 characters.

## Details

### Readings of the llm kernel

- A limit may also have `"model"`: count only that model's calls.
- A `"model"` not in the model list makes the table broken.
- `"who"` matches the caller's name. Being self-reported, it only guards against mistakes, except for a boxed caller at [the door](../door.md).
- `"run"` counts from L's latest start; sum `"day"` and `"total"` from ledger files.
- A call without usage adds 0 to `in` and `out`. For models that never report usage, limit `calls`.
- Deleting a ledger file lowers the totals.

### When the llm kernel judges

- The `before_call` hooks see the selected model.
- A waiting call in `llm queue` is waiting on `running`.
- The first waiting call that waits on a limit with `"who": "each"` holds up the calls behind it too: first come, first sent.

### A preset with a list of models

- In `llm presets` and `L/llm/presets`, join model names with `,` in order. Names in such a list cannot contain `,`.
- Every listed model must accept the preset's flags. Otherwise, do not record the preset, and write one line to L's log.
- The selected model must accept flags supplied with the call. Otherwise, the call is wrong (2).
- A model a limit only makes wait is not skipped: the call waits for it.
- Choosing again, consider only the listed models that accept the call's flags and images.
- The `before_call` hooks see the model chosen when the call comes in. A model chosen later that they have not seen goes to them first; one they block leaves the list and L chooses again; the first one they saw stays: the list never runs out.
