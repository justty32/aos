This spec defines the comparable concept for cost types.

# comparable: partial order

← [concept](../readme.md)

A comparable type can compare two stats of its own type. The order is partial. `incomparable` is an answer for the caller to handle, not a failure.

## Main

### Laws of compare

Use the same inputs for these comparisons.

- A stat compared with itself is `equal` unless a needed value is missing.
- Swapping the operands swaps `smaller` and `bigger`, and leaves `equal` and `incomparable` unchanged.
- The order is transitive: if `a` is no bigger than `b` and `b` is no bigger than `c`, then `a` is no bigger than `c`.

### Uses of compare

Compare is needed to check a reading against a limit and to choose the smaller of two costs. To sort, group comparable stats first, then sort within each group.

### Checking comparable

The type provides a declared `compare` rule or a `.compare` program. Its `samples.json` has at least one `compare` sample with exit 0. The check runs each such sample with the operands swapped and compares each operand with itself. It skips a self-comparison that returns `missing`. It does not test transitivity.

Runnable files: `decl/check-comparable` takes a type folder as X. The declaration also sub-checks X against aos-spec/cost/type.

## Contents

| File | What it is |
|---|---|
| `decl/` | The compare law check and the cost type sub-check. |
