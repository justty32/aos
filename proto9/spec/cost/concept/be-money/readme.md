This spec defines when a cost type can be expressed as money.

# be-money: reach money

← [concept](../readme.md)

A type fits `be-money` if it is `cost.money/v1` or can convert directly to it. Not every quantity has a money equivalent. A resource that cannot be bought with time or money need not fit this concept.

## Main

### Reach money in one hop

A type other than `cost.money/v1` declares that target under `to`. A successful conversion to it returns a stat that fits aos-spec/cost/money's type descriptor. A missing price or rate gives `missing` at call time; it does not mean the type fails to fit the concept.

### Uses of money conversion

Conversion to money is needed to compare costs of different types in one currency. The amounts still follow the money type's comparison rules.

### Checking be-money

For `cost.money/v1` itself, no conversion sample is needed. For another type, its `samples.json` has at least one `convert` sample to `cost.money/v1` with exit 0. The check runs each such sample with its inputs and checks the reply against the money type's descriptor.

Runnable files: `decl/check-be-money` takes a type folder as X. The declaration also sub-checks X against aos-spec/cost/type.

## Contents

| File | What it is |
|---|---|
| `decl/` | The conversion check and the cost type sub-check. |
