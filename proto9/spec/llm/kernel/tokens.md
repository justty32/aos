This file is the "Usage" branch of the llm kernel spec: reply usage, the ledger, and `llm tokens` totals, recorded but not enforced; details are at the end.

# kernel: usage

← [kernel](readme.md)

`llm call`, `--from`, exit codes: see main. log: see aos-spec/proc. Below, L is the endpoint of the llm kernel.

## usage in the reply

An `llm call` reply may carry `"usage": {"in": N, "out": N}`: input and output token counts for this call.

- Omit the key if the upstream provides no usage.
- Other keys may be added, for example `"cached"`.

## Ledger

Whenever an `llm call` ends (answered, unanswered, or disconnected by the caller), append one JSON line to `L/llm/ledger/<date>`. Do not record calls L itself finds wrong (exit code 2); record a call that was sent and got 2 from behind. Use UTC dates in `YYYY-MM-DD` format, one file per day.

```
{"t": time, "from": the caller's name (`--from`, or `"agent"` in stdin; `-` if neither), "preset": preset name or null, "model": model name, "in": N, "out": N, "sec": seconds taken, "rc": exit code}
```

Append only; never change existing lines. Include no conversation content or keys.

## llm tokens

```
llm tokens [--day <YYYY-MM-DD>]
```

Print that day's totals (today in UTC if omitted), one group per line:

```
model name TAB given name TAB count TAB in TAB out
```

The last line is `total TAB - TAB count TAB in TAB out`. Recalculate totals from the ledger each time; do not store them.

## Usage is recorded, not enforced

This spec does not require L to refuse calls because of usage: send calls regardless of prior usage. An implementation may enforce usage limits; it decides how.

## Details

### Ledger

- `"t"` is the call's end time, written as `2026-12-07T14:46:38Z` (see "Format" in the log of aos-spec/proc).
- `"sec"` covers receipt by L through completion, including hooks and queueing.
- Without usage, `in` and `out` are null. If the caller disconnects and nothing is returned, `rc` is null.
- The ledger is not a log (see "log is not the source of truth" in aos-spec/proc).
- Retention and cleanup are unspecified; deleting files only lowers totals.

### llm tokens

- Count ledger lines, including unanswered and blocked calls, once each.
- Skip unreadable lines and print `(N bad lines skipped)` before total.
- Count calls without usage, taking `in` and `out` as 0.
- The subcommand is `tokens`; there is no `llm usage`.
