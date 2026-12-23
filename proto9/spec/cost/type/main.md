A cost type declares its fields, operations, and conversions.

# type: main

← [type](readme.md)

## Descriptor

### The type folder

A type's `readme.md` says what one unit means and how it is counted. `type.json` names the type and declares its fields, rules, inputs, and conversion targets. Optional programs replace individual rules. `samples.json` gives requests and expected replies, and `decl/` checks the type against this contract.

### type.json

`type.json` is a JSON object. Only these top-level keys are allowed:

- `format` (required): a name matching `^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+/v[0-9]+$`.
- `fields` (required): a non-empty object mapping field names to field declarations. Each declaration has a `kind` from Kinds and may have a string `unit`. Only a label may have `"keep": true`. Only a number field may have `decimal`, an integer from 0 to 18. Only a label may have `enum`, a non-empty list of distinct strings.
- `compare`: `{"fields": [...]}`, a list of non-label field names.
- `scalar`: `{"unit": "...", "sum": [...]}`, with a string `unit` and a list of non-label field names in `sum`.
- `inputs`: an object mapping operations (`add`, `sub`, `merge`, `compare`, `scalar`, `convert`) to objects mapping input names to input declarations.
- `to`: an object mapping target formats to objects that may have `inputs`, an object mapping input names to input declarations for that target.

An input declaration has a boolean `required` and may name a string `format`. With a `format`, the input is `{"format": "<that format>", "value": {...}}`. Without one, it is a plain JSON value that the type's `readme.md` describes.

Example `type.json`:

```json
{
  "format": "llm.tokens/v1",
  "fields": {
    "model": {"kind": "label"},
    "calls": {"kind": "counter", "unit": "call"},
    "in": {"kind": "counter", "unit": "token"},
    "out": {"kind": "counter", "unit": "token"}
  },
  "compare": {"fields": ["in", "out"]},
  "scalar": {"unit": "token", "sum": ["in", "out"]},
  "to": {
    "cost.money/v1": {"inputs": {"price": {"format": "llm.price/v1", "required": true}}}
  }
}
```

## Rules without programs

### Kinds

Kinds give the rules for `sub`, `add`, and `merge`. Each rule returns one stat. The rules drop fields not named in the descriptor. An empty list for `merge` is `invalid`.

| Kind | `sub` (`earlier`, `later`) | `add` (`a`, `b`, in sequence) | `merge` (side by side) |
|---|---|---|---|
| `counter` | Later minus earlier | Sum | Sum |
| `gauge` | Later minus earlier, signed | Sum | Sum |
| `peak` | Drop the field | Larger | Largest |
| `last` | Take `later` | Take `b` | Drop the field |
| `floor` | Drop the field | Smaller | Smallest |
| `label` | Require equal | Require equal | Require all equal |

`add` combines diffs or per-run rows, not gauge snapshots.

### Labels

A label is a string or `null`. In the kind rules, unequal labels make the operation `invalid`, with `detail` naming the label. An absent label and a present label are unequal, even if the present label is `null`. A `keep` label cannot be dropped when merging by labels. A label with `enum` may be absent; a present value outside the list, `null` included, is `invalid`.

### Null and absent

`null` means not measured. In the kind rules, for a field the operation keeps, any `null` gives `null` when the labels agree. A number field absent from some operands and present in others is treated as `null` where absent. A field absent from all operands stays absent.

### Decimal

A field with `decimal: N` takes its value from the number's shortest decimal text, or the exact integer value for an integer. Round its results to `N` places, half to even, and write them as JSON numbers. Programs also round the decimal fields they produce. Compare uses the unrounded decimal values.

Reading a JSON number as a double keeps about 15 significant digits.

### Declared compare

Kinds alone give no ordering. A declared `compare` checks every listed field and every label in the descriptor on both operands. If any is `null` or absent, the result is `missing` with all such paths. A label absent from both operands is skipped. Otherwise, any unequal label gives `incomparable`.

Compare the listed fields one by one. If all agree, the order is `equal`. If some are smaller and none is bigger, it is `smaller`; if some are bigger and none is smaller, it is `bigger`. If both occur, it is `incomparable`.

### Declared scalar and the scalar law

A declared `scalar` adds the fields in `sum` and returns the number with the rule's `unit`. If any summed field is `null` or absent, the result is `missing` with the paths to those fields. Sum fields with a `decimal` setting as decimals and round the result to the largest such setting, half to even.

A scalar can lose information and does not replace compare. If compare says `bigger`, the first scalar must not be smaller; if it says `smaller`, the first scalar must not be bigger. This law applies when both scalars answer in the same unit.

## Calling operations

### Programs and the wire

A dot program replaces the rule for its operation. Run it with no arguments, in the type folder, with a default timeout of 5 seconds. It reads one JSON object on stdin and writes one JSON object on stdout. Operands are stats. Every request also has `inputs`, an object that is empty when there are no inputs.

| Program | Request keys besides `inputs` | Reply on exit 0 |
|---|---|---|
| `.add` | `a`, `b` | One stat |
| `.sub` | `earlier`, `later` | One stat |
| `.merge` | `items` (a list of stats) | One stat |
| `.compare` | `a`, `b` | An object with `order`: `smaller`, `equal`, `bigger`, or `incomparable` |
| `.scalar` | `a` | An object with `number` (a JSON number) and `unit` (a string) |
| `.convert` | `a`, `to` (the target format) | One stat in format `to` |

### Exit codes and reasons

Exit 0 means the program answered. `incomparable` is an answer, not a failure. Exit 1 means the operation cannot answer: `missing`, `unsupported`, or `no_conversion`. Exit 2 means bad input: `invalid`. A broken program is a separate error with detail; do not fall back to the rule. See [main-detail.md](main-detail.md) for failure replies and what makes a program broken.

### Failure order

Check operands first, then the conversion target, operation support, and required inputs. Stop at the first failure. Only then run the program or rule. See [main-detail.md](main-detail.md) for the checks and their replies.

### Inputs and purity

A caller takes variable readings such as prices and rates first, then passes them as data. There are no default inputs. An absent input with `required: false` means that factor does not apply. An input format has no `type.json` and is never run.

An operation depends only on its operands and inputs. It does not use a clock, network, or changing file. This is a rule for the operation, not a sandbox.

### Conversion

Conversion takes one hop, declared under `to` and named by the caller. It has no built-in rule, only a program. There is no search or preferred hub. A hub is an ordinary cost type that other types choose as a target.

To compare across types, the caller chooses a common type, converts what is not in it, then uses that type's compare. Keep raw readings in their original units. Never add two readings of the same spend in different types. A decision worth replaying records the operands, the target, the inputs used, and the result.

### samples.json

A sample records an operation request and its expected exit code and reply. The type's check runs each sample through the operation as a caller would. See [main-detail.md](main-detail.md) for the sample shape and how replies are checked.
