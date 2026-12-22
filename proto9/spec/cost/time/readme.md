This spec defines costs in seconds of work and conversion to money at an hourly rate.

# time: time costs

← [cost](../readme.md)

`cost.time/v1` is a cost type under aos-spec/cost/type. One unit is one second of time used for work, not one second of elapsed wall time.

## Main

### Fields

`sec` is a counter in seconds. It is a JSON number, which can include a fraction of a second.

### Time used and wall time

Time used adds up both in sequence and side by side, like person-hours. Two jobs that each use 10 seconds in parallel use 20 seconds in total.

A wall-clock span is not a `sec` value. It is measured between two instants: the `from` and `to` of a diff, or the start and end of a whole run. This is the distinction between `real` and `user`/`sys` in Unix `time`.

### Compare and scalar

Compare uses the unrounded `sec` values. The scalar is `sec` with `unit` set to `s`.

### Convert to money

`.convert` takes `cost.time/v1` to `cost.money/v1`. It requires `inputs.rate` in the `cost.hourly/v1` input format, defined in aos-spec/cost hourly.md. The rate gives money per hour and its currency. There is no default rate.

The result carries the rate's currency. Its amount is `sec / 3600` times `rate.value.amount`, rounded to six decimal places, half to even. The conversion does not round seconds or hours before computing that amount.

An absent rate gives `missing` at `inputs.rate`. A malformed rate gives `invalid`. A null or absent `sec` gives `missing` at `a.value.sec`.

`.convert` returns `invalid` (exit 2) if `sec` or the rate amount has an adjusted decimal exponent outside -30 to 30, inclusive.

### Operation samples

`samples.json` gives requests and expected replies for the supported operations. The declaration checks these requests against the object claiming this type.

### Cost type contract

A folder claiming this type also fits aos-spec/cost/type; that is a separate check, run with aos-spec/cost/type as the spec.

## Contents

| File | What it is |
|---|---|
| [`type.json`](type.json) | The descriptor for seconds, compare, scalar, and conversion. |
| [`samples.json`](samples.json) | Operation requests and expected replies and exits. |
| [`.convert`](.convert) | Converts seconds to money at the supplied hourly rate. |
| `decl/` | `check-time` checks a folder claiming this type. |
