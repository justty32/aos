This file is the implementation file of the llm kernel spec, the choices of the standard llm kernel: its limits; `llm limit` and `L/llm/limits.json`, the readings it can measure, when it judges, a preset with a list of models, and a 5 from behind; details at the end of the file.

# kernel: implementation

← [kernel](readme.md)

Nothing in this file is required by the spec: another llm kernel may choose differently, or have no limits at all (see aos-spec/impl/std).

Reading, the three kinds, `limit`, `limits.json`, "Judging", "Blocked by a limit", "A broken table lets nothing through": see aos-spec/impl/std/limit. `llm call`, preset, `--model`, `--from`, the queue, `llm presets`, "llm call exit codes": see main; the ledger: see the branch tokens; `before_call`: see the branch hook. Below, L is the endpoint of the standard llm kernel.

## llm limit

The standard llm kernel takes limits under its `llm` domain name: `L llm limit ls`, and the file `L/llm/limits.json`.

Without the file it has no limits: usage is recorded and no one is refused because of it.

## Readings of the llm kernel

Every call passes through L, so L measures these itself.

| Reading | Kind | From |
|---|---|---|
| `running` | held | Calls being sent at once |
| `calls` | used | Lines in the ledger |
| `in`, `out` | used | The ledger's `in`, `out` |
| `sec` | used | The ledger's `sec` |
| `stdin` | per call | The bytes of this call's stdin |

## When the llm kernel judges

L judges a call after a wrong call has been answered with 2, and before the `before_call` hooks and the queue.

- Blocked by a limit: exit code 5. The call does not enter the queue and is not sent. The ledger gets one line, with `rc` 5 and `in`, `out` null.
- A held reading at its limit with `wait`: the call waits in the queue, first come, first sent.
- Usage can pass a limit by at most the calls being sent at that moment: L counts what the ledger already holds.

## A preset with a list of models

A preset may name several models, in order. A call with that preset uses the first model no limit blocks.

- All of them blocked: the call is blocked by a limit.
- L never picks a model on its own. A model given with `--model` is not replaced. A preset that names one model is not replaced.
- The reply carries one more key, `"model"`: the name of the model used.

## A 5 from behind is passed back

When what is behind a model name returns 5 (another llm kernel that blocked the call, for example), L passes the 5 back as it is, with its stdout and without a line of its own.

"llm call exit codes" in main passes back only 3 and turns every other non-zero into 1. The standard llm kernel keeps 5 as well, so that a call blocked by an upper kernel is not taken for one worth trying again.

## Details

### Readings of the llm kernel

- A limit may carry one more key, `"model"`: only that model's calls are counted.
- A `"who"` name is the name given with `--from`. It is self-given, so such a limit only guards against mistakes.
- `"run"` counts since L last started; `"day"` and `"total"` are added up from the ledger files.
- A call whose reply has no usage adds 0 to `in` and `out`. For a model that never reports usage, limit `calls`.
- Deleting a ledger file lowers the totals, and so gives back what a limit had counted.

### When the llm kernel judges

- The `before_call` hooks see the model picked.
- In `llm queue`, a waiting call is waiting on `running`.

### A preset with a list of models

- In `llm presets` and `L/llm/presets`, the model names are joined with `,`, in order. A model name in such a list contains no `,`.
- Every model in the list must accept the preset's flags. A preset where one does not is not recorded, and L's log gets one line.
- Flags given with the call must be accepted by the model used; otherwise the call is wrong (2).
