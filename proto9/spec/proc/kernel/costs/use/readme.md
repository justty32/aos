This spec defines the lines a kernel writes about itself and each of its procs.

# use: kernel use

← [costs](../readme.md)

`kernel.use/v1` is a cost type under aos-spec/cost/type.

## Fields

A line always has `kernel` (the root of the kernel that tells it), `who` (a proc's root, or the kernel's own) and `what`. The others are there as needed.

- `state`: of a `proc` line: `running`, `stopped`, `sleeping` or `added`.
- `since`: unix seconds: when the state last changed; for the kernel itself, when it started. An added proc has none.
- `used`: in use now, in `unit`. `spent`: used since the epoch began, in `unit`; it never falls within an epoch and never counts twice, and may lag.
- `max`: the limit of `used`. `unit`, `sum`, `note`.
- A value that was not measured is `null`, never 0.

A process kernel writes for itself and for each proc a `proc` line (`state`, `since`), a `cpu` line (`spent`, `usec`) and a `mem` line (`used`, `B`: resident less shared). An ended proc has the last two only while processes of it are left; an added proc has the `proc` line only.

## Kernels below

A kernel asks each running proc it started whose `meta.json` has `{"format":"kernel.use/v1","via":"readings"}` in `interfaces`, all at once, each with `-t` 0.8 of its own; with its own `-t` under 0.05 it asks none. Its reply is its own lines, then theirs, unchanged. A reply is taken only whole, in time, at most 1 MiB, every line of this format with `kernel` the proc's root or below it.

A reply with a `proc` line for the proc's own root tells that proc's processes: the asking kernel writes of them only the `proc` line and, for a proc shut in namespaces, `cpu` and `mem` of the processes around it that it cannot see (those in the asking kernel's mount namespace). These are series of their own, apart from the ones of the proc counted whole; add only the lines of one reply. Otherwise all below the proc is counted as that proc.

A `below` line (`what`, `used: null`, `state`, `note`) says why a proc was not told from below:

| `state` | When |
|---|---|
| `no answer` | it was not reached, or did not answer in time |
| `bad answer` | it failed, or its reply is over 1 MiB or has a line that is not allowed |
| `not offered` | its `ext` has `kernel`, its `interfaces` do not list the format |
| `not asked` | there was not time enough to ask |

## Contents

| File | What it is |
|---|---|
| [`type.json`](type.json) | Declares the fields. |
| [`samples.json`](samples.json) | Gives operation requests and expected replies and exits. |
