This spec defines the eca kernel's load in slots and bytes.

# load: eca kernel load

← [costs](../readme.md)

`eca.load/v1` is a cost type under aos-spec/cost/type.

## Fields

- `running` counts held and orphan slots, one unit per slot. It does not count waiting slots or the asker.
- `mem` is current memory in bytes, summed once per distinct cgroup folder of the counted slots. It is `null` if any counted slot has no scope or its current memory cannot be read.

Both fields are gauges. These are not the readings used to judge limits.

## Compare

Compare uses both `running` and `mem`. If either field is `null` or absent in either operand, compare returns `missing`. There is no scalar or conversion.

## Contents

| File | What it is |
|---|---|
| [`type.json`](type.json) | Declares slots, memory, and compare. |
| [`samples.json`](samples.json) | Gives operation requests and expected replies and exits. |
| `decl/` | `check-load` checks a folder claiming this type. |
