This file is the branch "Usage" of the llm kernel: recorded, not enforced; `"usage"` in the reply, the ledger `L/llm/ledger/`, and the `llm tokens` totals; details at the end of the file.

# kernel: usage

← [kernel](readme.md)

`llm call`, `--from`, exit codes: see main. log: see aos-spec/proc. Below, L is the endpoint of the llm kernel.

## usage in the reply

The reply of `llm call` may carry `"usage": {"in": N, "out": N}`: the tokens sent in and produced this time.

- If the upstream does not give it, the key is left out.
- Other keys may be added, for example `"cached"`.

## Ledger

Each time an `llm call` ends (it replied, it was not answered, the caller disconnected), one JSON line is appended to `L/llm/ledger/<date>`. Wrong calls (exit code 2) are not recorded. The date is UTC `YYYY-MM-DD`, one file per day.

```
{"t": time, "from": given name, "preset": preset name or null, "model": model name, "in": N, "out": N, "sec": seconds taken, "rc": exit code}
```

Append only, never change. No conversation content, no keys.

## llm tokens

```
llm tokens [--day <YYYY-MM-DD>]
```

Prints the totals for that day (today in UTC if not given), one group per line:

```
model name TAB given name TAB count TAB in TAB out
```

The last line is `total TAB - TAB count TAB in TAB out`. Totals are computed from the ledger every time, not stored.

## Usage is recorded, not enforced

Calls are sent no matter how much was used: this spec does not make L refuse anyone because of usage; an implementation may (how it decides is its own).

## Details

### Ledger

- `"t"` is when this call ended, written as `2026-12-07T14:46:38Z` (same as "Format" in the log of aos-spec/proc).
- `"sec"` counts from when L received the call to the end, including hooks and the queue.
- Without usage, `in` and `out` are null. When the caller disconnected and nothing was returned, `rc` is null.
- The ledger is not a log (see "log is not the source of truth" in aos-spec/proc).
- Who cleans old files and how long they are kept is not covered; deleting them only makes totals smaller.

### llm tokens

- The count is the number of lines in the ledger; calls not answered and calls blocked count once each.
- Lines in the ledger that cannot be read are skipped, and one more line `(N bad lines skipped)` is printed before total.
- Calls without usage still count, with `in` and `out` taken as 0.
- The subcommand for usage is `tokens`; there is no `llm usage`.
