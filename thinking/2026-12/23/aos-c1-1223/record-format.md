The exact line format of `calls.jsonl`, the record every translator call leaves (interface 3 of the aos-C plan), shared by stages 1 and 2; what the plan left unclear is decided here and marked.

# Record format

← [README](README.md)｜source: [interfaces](../aos-c-1223/interfaces.md) section 3｜writer: [record.py](record.py) (copy it, do not import it across line folders)

One JSON object per line, UTF-8, one line per call, written when the call has ended, whatever the outcome. Example (invented):

```json
{"id": "17.2", "parent": "17", "by": "worker@1", "at": "2026-12-28T09:12:03Z", "input": ["job.md#a1b2c3d4"], "output": ["aos_blueprint_args.py#c3d4e5f6"], "outcome": "done", "assumed": ["module name taken from the text"], "refused": null, "touched": ["aos-blueprint", "aos_blueprint_args.py"], "spent": {"model_calls": 9, "tokens_in": 41200, "tokens_out": 2100, "usd": null, "seconds": 68, "asks": 0}, "origins": [{"thing": "aos_blueprint_args.py:parse", "text": "job.md#a1b2c3d4", "lines": "2-6"}], "gaps": []}
```

All thirteen keys are always there. "Decided" = interfaces.md does not say it.

| Key | Holds |
|---|---|
| `id` | text, unique in the file. Decided: a run is `17`, its calls `17.1`, `17.2`, their calls `17.2.1` |
| `parent` | the `id` of the calling row; `null` = a run |
| `by` | who was called, `name@version`; a person is `user`, without a version |
| `at` | UTC, to the second. Decided: when the call started |
| `input`, `output` | lists of `name#hash`. Decided: the hash is the first 8 hex digits of the sha256 of the bytes (the plan's sample shows 4: too short to join on). A chain is found by equal hashes; names may differ |
| `outcome` | `done`: it says it did the job. `refused`: something needed was missing, nothing done. `failed`: it broke. `stopped`: a cap or a person ended it. Decided: a failed exam does not change `outcome`; it stands in the key `exam` |
| `assumed` | list of short sentences. Decided: `null` = it could not be learned, `[]` = none |
| `refused` | text: what was missing; not `null` exactly when `outcome` is `refused` |
| `touched` | what it wrote: a path relative to the folder the claim lets it write, or a node path in a tree. Decided: what it wrote elsewhere goes to the key `outside`, below. `null` = unknown |
| `spent` | `model_calls`, `tokens_in`, `tokens_out`, `usd`, `seconds`, `asks`: always all six, a number, or `null` = unknown, never 0 for unknown |
| `origins` | list of `{"thing", "text", "lines"}`. `thing` = `file:top-level name`, or a node path; `text` = the `name#hash` of the source; `lines` = `"2-6"`, `"3"` or `"2,5-6"`, of the source text, never of the output |
| `gaps` | list of short sentences: what a reverse call could not read. Decided: a forward call uses it for what it could not report |

## Decided for the whole file

- **Order.** Rows stand in the order the calls ended, so a run's own row comes after its children. Do not rely on order; use `id` and `parent`.
- **Spending.** A row's `spent` includes that of its children: the run row is the total. Never add up all rows; add the rows with `parent: null`.
- **Lower bounds.** A number known only as "at least" is written, and its name is put in an extra key `at_least` (a list, as in the decider contract).
- **Estimates.** `"estimated": true` when `spent` was not measured or booked.
- **Outside.** Something written that the claim does not allow is listed in the extra key `outside`, with the path relative to the working folder; it is not in `touched`.
- **Extra keys.** Allowed after the thirteen; a reader ignores those it does not know. Stage 1 uses `job`, `model`, `exam`, `readings`, `outside`, `at_least`, `estimated`.
- **A review by the user** is a row with `by: "user"`, `parent` = the run reviewed, `seconds` and `asks` filled, model and tokens 0.
- **A call that dies without a word** is still recorded, by its caller, as `failed` or `stopped`.
- **No version key.** Decided: this is version 1; a change that breaks a reader adds a key `format`.
