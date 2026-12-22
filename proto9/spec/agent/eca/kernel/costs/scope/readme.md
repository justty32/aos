This spec defines CPU and memory costs for one eca slot's cgroup.

# scope: eca cgroup costs

← [costs](../readme.md)

`eca.scope/v1` is a cost type under aos-spec/cost/type.

## Fields

- `cpu_usec` counts CPU time in microseconds.
- `mem` is a gauge of current memory in bytes.
- `mem_peak` is peak memory in bytes.

A `null` value means the field was not measured. The value may also carry `cli`, `how`, and `from` as string keys outside the descriptor. They are not labels: add, sub, and merge drop them, and compare ignores them. Group by these keys before add or merge if the groups must stay separate.

## Compare

Compare uses only `cpu_usec`. A diff drops `mem_peak` and can still be compared. There is no scalar or conversion.

## Ledger projection

Project one ledger row to a per-run stat, not a snapshot. Reject a row that is not a JSON object or has missing or `null` `sec`. Require finite, non-negative numbers for `sec` and any non-null `cpu_sec`, and a non-negative integer for any non-null `mem_peak`. Booleans are not numbers. Require strings for `cli`, `how`, and `from`.

The projected value has `cpu_usec`, `mem_peak`, `cli`, `how`, and `from`. Multiply `cpu_sec` by 1,000,000 in decimal arithmetic and round to an integer, half to even. Copy `mem_peak` and the three strings. Keep `null` for an unmeasured CPU or peak. Do not include `mem`, `t`, `wait`, `sec`, `rc`, or `measured`.

The ledger's CPU reading is rebased after `--again` and misses the last seconds of the run. Never add projected ledger values to live diffs of the same work.

## Contents

| File | What it is |
|---|---|
| [`type.json`](type.json) | Declares CPU, memory, peak memory, and compare. |
| [`samples.json`](samples.json) | Gives operation requests and expected replies and exits. |
| `decl/` | `check-scope` checks a folder claiming this type. |
