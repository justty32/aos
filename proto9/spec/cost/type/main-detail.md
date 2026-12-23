These details specify operation replies, failure checks, and sample matching.

# type: main details

← [type](readme.md)

## Exit codes and reasons

An exit 1 reply has a `reason` with one of these values:

- `missing`: a required input is absent, or a field that compare, scalar, or convert needs is `null` or absent. Report the paths of the missing values.
- `unsupported`: the operation has neither a program nor a rule.
- `no_conversion`: the descriptor does not declare the requested target. Report the source format in `from` and the target format in `to`.

An exit 2 reply has `"reason": "invalid"`. The other keys allowed in failure replies are `missing` (a list of paths such as `a.value.out` or `inputs.price`), `from`, `to`, and `detail`.

A program is broken if it is not executable, exceeds the timeout, writes anything other than one JSON object to stdout, exits with a code other than 0, 1, or 2, or gives a reason not allowed for its exit. A broken program does not return a failure reply.

## Failure order

- If an operand has the wrong format, its `value` is not an object, or a declared field has the wrong JSON type, return `invalid`.
- For `convert`, return `invalid` if the request's `to` is not a string. If the target is not declared under `to`, return `no_conversion` with `from` and `to`, even if `.convert` exists.
- If neither a program nor a rule exists, return `unsupported`.
- If required inputs are absent, return `missing` with their `inputs.<name>` paths. Check `inputs.<op>` and, for `convert`, `to.<target>.inputs`.
- Run the program if present, otherwise the rule. It may itself report `missing`.

## samples.json

`samples.json` is a JSON array. Each item has `op` (one of the six operation names), `request` (the program request shape, with `inputs` allowed to be omitted), `exit` (`0`, `1`, or `2`), and `reply` (a JSON object). An item may have `note`.

On exit 0, the expected and actual replies must be equal as JSON values, with numbers compared by value. On exit 1 or 2, every key in the expected reply must have the same value in the actual reply. The actual reply may have more keys, such as `detail`.

Check the scalar law for each compare sample that answers `smaller` or `bigger`. Skip the law check if either scalar is `unsupported` or `missing`, or if the units differ.

The check gives each program the same default timeout, but the check as a whole still has a time limit (see "Time limit" in aos-spec/base/decl), so samples must finish within it.
