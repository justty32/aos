This page defines the `llm.price/v1` input format for per-model token prices.

# llm costs: token prices

← [costs](readme.md)

## Price value

```json
{"format":"llm.price/v1","value":{"currency":"USD","basis":"cash","models":{"<model>":{"in":3,"out":15}}}}
```

`currency` is a non-empty string. `models` is an object keyed by the llm kernel's model names. Each entry gives `in` and `out` prices as JSON numbers greater than or equal to zero, in the named currency per 1,000,000 input and output tokens, respectively.

`basis` is `cash` or `api`. A `cash` price is what is paid per token. An `api` price is the API list price, used to show what use under a subscription or quota would cost on the API.

## Using prices

The caller supplies the price reading as `inputs.price` to the [token conversion](tokens/readme.md). An `api` price gives a `cost.money/v1` result with `"basis":"api"`. The money type keeps that amount apart from cash, so the caller does not have to track the basis separately.

## Price producer

This is an input format: it has no `type.json` and is never run. This spec does not define who produces a price reading, and aos has no producer for this format yet.
