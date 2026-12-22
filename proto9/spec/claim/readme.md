This folder defines assessments of execs, self-claims, measurers, and matches between cost interfaces.

# claim: assessments and cost interfaces

← [spec](../readme.md)

## Why

Predictions and measurements of the same exec often disagree. Keeping each source's view as a separate assessment keeps predictions apart from measurements.

## Main

### Assessment

An assessment is one JSON object giving one source's view of one subject. Keep separate assessments as separate objects; one does not overwrite another.

### Source

`source.by` names whoever made the assessment, not a relay. `source.method` states how they made it, but is not proof. The word is open: `self` for a self-claim, `source` for reading the code, `run` for a measurement, or `human` for a human assessment.

### Needs and traits

`needs` says what must be present before exec. `traits` has open names and plain values, with no arithmetic. Unknown is not false.

### Cost timing

`cost` has five timing keys:

- `start`: cost on coming up.
- `rate`: cost per second.
- `run`: cost of one whole run.
- `event`: cost of a named event.
- `overall`: a rough total.

`start`, `rate`, `run`, and `overall` map a type name to its `value` object. `event` maps an event name to a map of type names to `value` objects. Entries can overlap; the reader selects one rather than summing them by default.

A `null` cost field means the resource is used but the size is unknown. An absent field makes no claim. Ceilings stay in `limits.json`.

### Self-claim

A folder `X` puts its self-claim at `X/cost.json`. A bare file `F`, including an executable decl, puts it in the hidden sibling `.F.cost.json`. Decl skips names starting with a dot (see "Places of decl files" in aos-spec/base).

Read a self-claim without running anything. Do not search parent folders for it.

### Other assessments

An assessment by someone else is kept by whoever made it. Never book a prediction as a measurement.

### measure

A measurer takes a subject as one JSON object on stdin and returns an assessment on stdout. Call `aos req M <domain> measure` or `aos exec M <domain> measure`, where `M` is the measurer's path.

Exit codes follow "Common exit codes" in aos-spec/base (`call.md`). Exit 3 means accepted but not finished; do not send the call again. A measurer can have its own claim. This spec neither permits an experiment nor requires an assessment before exec.

### The match

An interface is `{"format":"<type name>","via":"claim"}` or `{"format":"<type name>","via":"readings"}`. The object offers types from its claim and live formats listed in its spec. The kernel lists the interfaces it can manage in its own spec. A kernel may use a measured assessment in place of a claim.

The caller is handed both lists; it does not discover either side. The result lists interfaces present on both sides with the same `format` and `via`, in offered order and without duplicates. An empty match is valid. The match is not inheritance. Stacked kernels must not add readings for the same work.

## Details

### Assessment

```json
{"subject":{"object":"/tools/chat","op":"exec","rev":"r17"},
 "source":{"by":"/tools/chat","method":"self","at":"2026-12-22T08:00:00Z"},
 "needs":{"commands":["claude"],"network":true},
 "traits":{"effects":["network"],"idempotent":false},
 "cost":{"start":{"eca.load/v1":{"running":1,"mem":400000000}},
  "rate":{"eca.scope/v1":{"cpu_usec":300000}},
  "run":{"llm.tokens/v1":{"model":"m","calls":1,"out":null}},
  "event":{"compact":{"llm.tokens/v1":{"model":"m","out":600}}},
  "overall":{"llm.tokens/v1":{"model":"m","in":20000,"out":4000}}}}
```

## Contents

No separate files.
