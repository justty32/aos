This spec defines the scalar concept for cost types.

# scalar: one number and unit

← [concept](../readme.md)

A scalar type can express a stat as one number with a unit. That number can lose information and never replaces `compare`.

## Main

### The scalar law

When `compare` says `smaller`, the first scalar must not be bigger. When it says `bigger`, the first scalar must not be smaller. The law applies when both scalars answer in the same unit (aos-spec/cost/type, "Declared scalar and the scalar law").

### When one number is enough

A scalar is useful for one-number dashboards or ranking when a single number is acceptable. A composite cost whose fields mean different things should not declare a scalar. For example, `eca.scope/v1` measures CPU time and memory and has no scalar (aos-spec/agent/eca/kernel/costs/scope).

### Checking scalar

The type provides a declared `scalar` rule or a `.scalar` program. Its `samples.json` has at least one `scalar` sample with exit 0. The check tests the law on compare samples that answer `smaller` or `bigger`. It skips the law if a scalar is `unsupported` or `missing`, or if the units differ.

Runnable files: `decl/check-scalar` takes a type folder as X. The declaration also sub-checks X against aos-spec/cost/concept/comparable.

## Contents

| File | What it is |
|---|---|
| `decl/` | The scalar law check and the comparable sub-check. |
