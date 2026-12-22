This spec defines when a cost type can be expressed as time used for work.

# be-time: reach time

← [concept](../readme.md)

A type fits `be-time` if it is `cost.time/v1` or can convert directly to it. Time here is work time, not elapsed wall time (aos-spec/cost/time).

## Main

### Reach time in one hop

A type other than `cost.time/v1` declares that target under `to`. A successful conversion to it returns a stat that fits the time type's descriptor. A missing rate or other required input gives `missing` at call time; it does not mean the type fails to fit the concept.

### Uses of time conversion

Conversion to time is needed to compare costs of different types in work seconds.

### Checking be-time

For `cost.time/v1` itself, no conversion sample is needed. For another type, its `samples.json` has at least one `convert` sample to `cost.time/v1` with exit 0. The check runs each such sample with its inputs and checks the reply against the time type's descriptor.

Runnable files: `decl/check-be-time` takes a type folder as X. The declaration also sub-checks X against aos-spec/cost/type.

## Contents

| File | What it is |
|---|---|
| `decl/` | The conversion check and the cost type sub-check. |
