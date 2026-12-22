This page defines the `cost.hourly/v1` input format for a money-per-hour rate.

# cost: hourly rate

← [cost](readme.md)

## Rate value

An hourly rate has this shape, here for 30 USD per hour:

```json
{"format":"cost.hourly/v1","value":{"amount":30,"currency":"USD"}}
```

`amount` is a JSON number giving the money per hour, with six decimal places of precision. `currency` is a currency code string. The conversion in aos-spec/cost/time takes this object as `inputs.rate`.

## Rate producer

An input format has no `type.json` and is never run. A separate producer supplies the value, for example one that states what the user's hour is worth. Proto9 has no producer for this format.
