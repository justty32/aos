This spec defines money costs and exchange between currencies.

# money: money costs

← [cost](../readme.md)

`cost.money/v1` is a cost type under aos-spec/cost/type. One unit is one unit of the named currency, such as one US dollar for `USD`.

## Main

### Fields

`amount` is a counter in units of `currency`. `currency` is a string label that grouping must keep. Currency codes are free text; ISO 4217 codes such as `USD` and `EUR` are examples, not a requirement.

`basis` is an optional label with `keep` set to `true`. If `basis` is absent, the amount is cash. The only allowed value when present is `"api"`, meaning API-equivalent money converted from an `llm.price/v1` price with basis `api`. Show API-equivalent amounts separately; never add them to cash. Add, sub, and merge refuse unequal bases. `merge_by` must include `basis` in `by`.

### Rounding and compare

Add, sub, merge, and convert round the resulting amount to six decimal places, half to even. Compare uses the unrounded amounts. It answers `incomparable` for different currencies when both readings have an amount and a currency and are of one basis. Cash against an API-equivalent amount gives `missing` with the path of the absent `basis`.

### Scalar

`.scalar` returns the amount as `number`, without rounding. For cash, `unit` is the currency. With basis `api`, `unit` is `<currency> api` (for example, `USD api`), so cash and API-equivalent amounts in the same currency have different scalar units. A null or absent amount or currency gives `missing`.

### Exchange

`.convert` takes `cost.money/v1` to `cost.money/v1` in the target currency. `inputs.currency` is the target code, a non-empty string. `inputs.rate` is a plain number greater than zero, in target units per source unit. Both inputs are required; there is no default. The result carries `inputs.currency` and the amount times the rate, rounded as in Rounding and compare. Exchange preserves `basis`: it keeps `"api"` if present and leaves the label absent for cash.

After checking the inputs, `.convert` returns `missing` (exit 1) with every null or absent path among `a.value.amount` and `a.value.currency`.

Both `.scalar` and `.convert` return `invalid` (exit 2) if a number they take has an adjusted decimal exponent outside -30 to 30, inclusive.

### Operation samples

`samples.json` gives requests and expected replies for the six operations. The declaration checks these requests against the object claiming this type.

### Cost type contract

A folder claiming this type also fits aos-spec/cost/type; that is a separate check, run with aos-spec/cost/type as the spec.

## Contents

| File | What it is |
|---|---|
| [`type.json`](type.json) | The descriptor for amounts, currency, basis, compare, and exchange. |
| [`samples.json`](samples.json) | Operation requests and expected replies and exits. |
| [`.scalar`](.scalar) | Expresses the amount in its own currency. |
| [`.convert`](.convert) | Exchanges money at the supplied rate. |
| `decl/` | `check-money` checks a folder claiming this type. |
