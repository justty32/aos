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

A line of a call that L knows was never sent to a model also has `"sent": false`, and its `in` and `out` are null. A line without the key was sent, or L cannot tell.

A line with usage also has `"cache_read"` (input read from cache) and `"cache_write"` (input written to cache), each only when the usage gives it as a non-negative integer (see "Five extra usage keys" in aos-spec/agent/tokens). Whether `in` includes them is up to the provider (see "agent reads usage" there).

A caller in a box that comes through the door is named by its box, not by its own word (see [door.md](door.md)).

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

## llm readings

The calls running and waiting are not here: `L readings kernel.use/v1` at the root gives them (aos-spec/proc/kernel/costs).

```
llm readings <format>
```

The kernel offers this interface list: `[{"format":"llm.tokens/v1","via":"readings"}]`. Bare `llm readings` and an unknown format exit 2 and name the offered format without reading the ledger. If the format is supported but the ledger folder does not exist, print nothing and exit 0.

For `llm.tokens/v1`, read all daily ledger files and skip unreadable lines. Skip a day file that vanishes between listing and reading it. Any other read error exits 1 with a reason starting `readings: cannot read the ledger:`.

Print one JSON snapshot per caller and model pair, one per line, sorted by `series` (see aos-spec/cost/type stat.md).

- `format` is `llm.tokens/v1`.
- `series` is a string containing the JSON array of the caller name from `from` and the model name, in that order, such as `["alice", "fake"]`. Keep non-ASCII characters as characters in this array text. No two pairs share a series. Readers treat it as opaque; a measurer may parse it.
- `at` is the time of the reading, in UTC with milliseconds (`YYYY-MM-DDTHH:MM:SS.fffZ`).
- `epoch` is the token on the first line of `L/llm/ledger.epoch`. The second line holds the oldest day file name seen and is empty before any day file is seen.
- `value` contains the `model` label and the counters `calls`, `unknown`, `in`, and `out`. Count every valid ledger line for the pair in `calls`. Count lines with `null` usage in `unknown`, but not lines with `"sent": false`: those calls spent nothing. Sum `in` and `out` only from calls that reported usage. Drop `t`, `preset`, `rc`, `sec`, `sent`, `cache_read`, and `cache_write`.

Renew the epoch if its file is missing or empty, if the ledger folder is made again, if the oldest day file now present is not the recorded one, or if no day file is left after one was recorded. Also renew it when a call begins the day file recorded as the oldest anew: that file was deleted earlier the same day. When remaking the ledger folder, unlink the old epoch file before writing the new one so a failed write cannot leave a stale token. An earlier day than the recorded one means the ledger was replaced, for example by putting back a deleted file: renew the epoch then too. The check is made at each reading, and a renewal records the oldest day file then present, or nothing. If no day was recorded yet, record the first one that appears and keep the token. A restart alone keeps the token. Deleting a middle or newest day without changing the oldest day, putting back a day that is not older than the recorded one, or editing lines by hand, is not detected. Readings on the two sides of a renewal have no diff; readings after it do (see aos-spec/cost/type stat.md).

If a pair has no line in an earlier reading of the same epoch, it had no calls then: its counters were zero. This does not change how diff works.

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
