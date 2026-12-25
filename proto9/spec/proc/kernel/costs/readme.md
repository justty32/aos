This folder defines what a kernel tells about what runs below it and how to read it.

# costs: kernel costs

← [kernel](../readme.md)

A kernel of any kind (a process kernel, plain or carried by an agent; an llm kernel; an eca kernel) answers at its root:

```json
[{"format":"kernel.use/v1","via":"readings"}]
```

## Typed readings

`X readings kernel.use/v1 [-t <seconds>]` replies with one JSON snapshot per line and one line per series, as in aos-spec/cost/type stat.md ("Stacked readings"). `-t` is a number of seconds from 0 to 60, 1 when not given. Bare `readings`, an unknown format or other words exit 2 and name the format offered.

## Contents

| File | What it is |
|---|---|
| [use/](use/readme.md) | Who uses what at which kernel. |
