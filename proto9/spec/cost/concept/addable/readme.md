This spec defines the addable concept for cost types.

# addable: sums

← [concept](../readme.md)

An addable type sums counter and gauge fields with `add` in sequence and `merge` side by side. It has at least one counter or gauge. Other fields follow the type's rules.

## Main

### Merge is order-free

With the same inputs, changing the order of items does not change the result of `merge`.

### Time used adds up

Merging `cost.time/v1` adds the time used: two parallel jobs that each use 10 seconds use 20 seconds in total. This is not wall time, which is the span between a diff's `from` and `to` (aos-spec/cost/time).

### Uses of sums

Add and merge are needed for totals, budgets, and totals by label.

### Checking addable

The type's `samples.json` has at least one `add` or `merge` sample with exit 0. For each such `add` sample, the check merges its two operands in both orders. For each such `merge` sample, it merges the items in the given order and in reverse. It uses the sample's inputs and checks that the two results are equal.

Runnable files: `decl/check-addable` takes a type folder as X. The declaration also sub-checks X against aos-spec/cost/type.

## Contents

| File | What it is |
|---|---|
| `decl/` | The merge order check and the cost type sub-check. |
