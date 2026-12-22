This page defines how an assessment states risks and how accepted risk limits an exec.

# claim: risks and gates

← [claim](readme.md)

An assessment states risks one row per failure event, as in a failure mode and effects analysis (FMEA) table.

This spec does not define where accepted levels are kept, how gates are read before an exec, or how chance and loss are combined.

## Risks

The optional `risks` key maps each event name to an object:

- `level`: one of the words in "Risk levels".
- `p`: the chance per call, from 0 to 1, or `null` when unknown.
- `loss`: a map from cost type names to value objects, as in "Cost timing" in [main.md](main.md).
- `detect`: seconds from the event until it can be noticed, or `null`.
- `bearer`: a reference to whoever bears the loss (aos-spec/base ref.md, "References").
- `on` (optional): a `#` path in the same assessment to the cost timing key or `touches` entry the risk belongs to, such as `#/touches/write/0` (aos-spec/base ref.md, "Paths into files").

## Risk levels

- `undo`: the effect can be undone.
- `redo`: the effect cannot be undone, but the work can be done again or repaired at a cost.
- `never`: the effect cannot be recovered from.

## The never level is a gate

A `never` risk is not a price to weigh against costs. No cost pays for it. An exec with this risk goes ahead only with the consent of the authority its gate names. For example, deleting files or sending something out needs the consent of the person who owns the tree.

## Accepted risk

The bearer, the caller, and the kernel may each set which risks they accept. When several settings apply, the strictest wins. A setter can loosen only what it set itself.

## Details

### Risks

```json
{
  "risks": {
    "output-lost": {
      "level": "redo", "p": 0.01, "loss": {"cost.time/v1": {"sec": 30}},
      "detect": 5, "bearer": "/work/root", "on": "#/touches/write/0"
    },
    "sent-out": {
      "level": "never", "p": null, "loss": {}, "detect": null,
      "bearer": "/work/root"
    }
  }
}
```
