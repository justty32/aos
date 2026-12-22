A cost type names what a measurement means and defines the operations on it.

# type: cost types

← [cost](../readme.md)

A cost type is a spec folder with a `readme.md`, a `type.json` descriptor, optional programs, a `samples.json` file, and checks in `decl/`.

Runnable files: `decl/check-type` takes a type folder as `X` (`AOS_OBJ`); our implementation finds `proto9/lib/base/aos_stat.py` by walking up from the check's real path.

## Contents

| File | What it is |
|---|---|
| [main.md](main.md) | The type descriptor and operation rules. |
| [main-detail.md](main-detail.md) | Failure replies, failure order, and sample checks. |
| [stat.md](stat.md) | The stat branch: snapshots, diffs, readings, and merging by labels. |
| [value/](value/readme.md) | The check that a stat file fits a type folder handed in env. |
| `decl/` | The check that a cost type fits this contract. |
