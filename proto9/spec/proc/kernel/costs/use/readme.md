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

## Contents

| File | What it is |
|---|---|
| [`type.json`](type.json) | Declares the fields. |
| [`samples.json`](samples.json) | Gives operation requests and expected replies and exits. |
