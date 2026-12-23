This spec defines llm token costs and conversion to money at a supplied price.

# tokens: llm token costs

← [costs](../readme.md)

`llm.tokens/v1` is a cost type under aos-spec/cost/type. One unit is one token the model reports.

## Fields

`model` is a label holding the llm kernel's model name. `calls` counts all calls. `unknown` is a counter in units of `call` for calls whose usage was not reported; a call known never to have been sent is only in `calls`. `in` and `out` sum input and output tokens from calls with reported usage only.

There is no time field; time is `cost.time/v1`. The snapshot's `series` names the caller and the model. See `llm readings` in aos-spec/llm/kernel.

## Compare and scalar

Compare uses `in` and `out` and checks the `model` label under the declared compare rule. The scalar is `in + out` with `unit` set to `token`.

## Convert to money

`.convert` takes one request object of the form `{"a": <token stat>, "to": <format>, "inputs": {"price": <price reading>}}`. The only target is `cost.money/v1`. `inputs.price` is required and uses the [llm.price/v1 input format](../price.md). There is no default price.

Take the prices for `a.value.model`. Compute `A = (in * price.in + out * price.out) / 1000000` in exact decimal arithmetic and round only `A` to six decimal places, half to even. Exit 0 returns `{"format":"cost.money/v1","value":{"amount":A,"currency":price.currency}}`, with `A` written as a JSON number and the currency copied from the price reading's `value`. For an `api` price, the result also includes `"basis":"api"` in `value`; for a `cash` price, it omits `basis`.

An absent `unknown` counts as zero. A `null` or positive `unknown` prevents conversion because the result would only be a lower bound. A caller accepting that bound sets `unknown` to zero itself and records that choice.

### Failure order

Stop at the first applicable check. An `invalid` reply exits 2 with `reason` set to `invalid` and a `detail`. A `missing` or `no_conversion` reply exits 1 with `reason` set to that value.

- A malformed request is `invalid`: the request must be an object, `a` must be an `llm.tokens/v1` stat with an object for `value`, `model` must be a string when present and not `null`, and `to` must be a string. When present and not `null`, `calls`, `in`, `out`, and `unknown` must be non-negative JSON numbers.
- If `to` is not `cost.money/v1`, return `no_conversion` with `from` set to `llm.tokens/v1` and `to` set to the requested format.
- For `in` and `out`, an adjusted decimal exponent outside -30 to 30, inclusive, is `invalid`.
- If `inputs` is not an object, return `invalid`. If it has no `price` key, return `missing` with `["inputs.price"]`.
- A malformed price is `invalid`: it must have the required format, a non-empty currency string, a `cash` or `api` basis, and a `models` object with both non-negative JSON prices for each model. An adjusted decimal exponent outside -30 to 30, inclusive, in any price is also `invalid`.
- Return `missing` with all applicable paths at once: `a.value.model`, `a.value.in`, and `a.value.out` when `null` or absent, and `a.value.unknown` when `null` or positive. Otherwise, if the model has no entry in the price reading, return `missing` at `inputs.price.value.models.<model>`.

## Operation samples

`samples.json` gives requests and expected replies for the six operations. The declaration checks those requests against the object claiming this type.

## Contents

| File | What it is |
|---|---|
| [`type.json`](type.json) | The descriptor for calls, tokens, compare, scalar, and conversion. |
| [`samples.json`](samples.json) | Operation requests and expected replies and exits. |
| [`.convert`](.convert) | Converts tokens to money at the supplied price. |
| `decl/` | `check-tokens` checks a folder claiming this type. |
