This folder defines the eca kernel's load and scope cost types and how to read them.

# costs: eca kernel costs

← [kernel](../readme.md)

The eca kernel offers these interfaces, in this order:

```json
[{"format":"eca.load/v1","via":"readings"},{"format":"eca.scope/v1","via":"readings"}]
```

## Typed readings

`K readings kernel.use/v1` at K's root gives its slots and their memory: aos-spec/proc/kernel/costs.

`eca-kernel readings <format>` replies with one JSON snapshot per line and one line per series, as in aos-spec/cost/type stat.md. `eca.load/v1` gives the kernel's load; `eca.scope/v1` gives readings by cgroup.

Bare `readings`, an unknown format, or extra words return exit code 2 before any read. The reply starts with the kernel's prefix and names both formats: `readings: give one format; offered: eca.load/v1 eca.scope/v1`.

## Contents

| File | What it is |
|---|---|
| [load/](load/readme.md) | Counts held slots and their current memory. |
| [scope/](scope/readme.md) | Measures a cgroup's CPU and memory and defines the ledger projection. |
