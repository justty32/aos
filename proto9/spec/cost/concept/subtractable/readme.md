This spec defines the subtractable concept for cost types.

# subtractable: changes

← [concept](../readme.md)

A subtractable type gives the change from an earlier stat to a later one with `sub(earlier, later)`.

## Main

### Sub undoes add

On counter and gauge fields, `sub(a, add(a, b))` gives back the values in `b` when the values in `a`, `b`, and `add(a, b)` are numbers. For a field declared with `decimal: N`, values count as equal if they differ by at most half a unit at the last decimal place.

### Uses of sub

Subtraction is needed to find what is left of a budget and to find changes between readings. A diff also checks the continuity of the readings before using `sub` (aos-spec/cost/type stat.md, "Diff and continuity").

### Checking subtractable

The type's `samples.json` has at least one `sub` sample with exit 0. The check tests the law on each `add` sample with exit 0.

Runnable files: `decl/check-subtractable` takes a type folder as X. The declaration also sub-checks X against aos-spec/cost/concept/addable.

## Contents

| File | What it is |
|---|---|
| `decl/` | The subtraction law check and the addable sub-check. |
