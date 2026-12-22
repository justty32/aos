Round-2 text by astra (GPT astra), saved verbatim by opus from its reply.

**1. Against the Addendum**

- **Prerequisites and timing.** R1's `held/used/call` answers how a limit counts something, not when an exec consumes it. Keep those distinctions in the limit interface. Give an assessment separate prerequisites and timing descriptions, including the object's own overall estimate.
- **Traits.** Missing in R1. Add an open record of observable properties and possible effects. The six axes supply examples, not six mandatory questions. A trait need not be a number or have arithmetic.
- **Several sources.** Replace the single authoritative-looking cost record with independent assessments of the same subject. Self-declaration is one assessment. Reading source, running an experiment and asking a person can produce others. None overwrites another.
- **Measurement as a function.** R1 treated measurement as internal kernel work. Make its input and output usable independently. A measurer can itself be an exec-able object with prerequisites, cost and traits.
- **Proc/kernel match.** R1 named formats but left the two parties implicit. Let an object describe the interfaces its proc offers and a kernel describe the interfaces through which it manages procs. Matching is agreement on a contract, not a class relationship or search procedure.
- **JSON or object.** R1's numeric JSON implementation stays. Its locally supplied Python alternative is insufficient: a resource object must also be able to supply its own operations, accessible to non-Python callers. Adopt executable operations now, not as a speculative later extension.

**2. Revised Design**

Three independent questions: what can we say about an exec, what can we measure about a proc, and what can we do with a measurement? An assessment answers the first, a stat the second, a resource format the third. Each can be used without the other two.

**Assessment**

One JSON object describes one source's assessment of one subject. A file or reply can hold an array of these objects. Example for a CLI launcher:

```json
[
  {
    "subject":{"object":"/tools/chat","op":"exec","rev":"r17"},
    "source":{"by":"/tools/chat","method":"self"},
    "needs":{"commands":["claude"],"network":true},
    "traits":{
      "lifetime":"one-shot",
      "deterministic":false,
      "idempotent":false,
      "effects":["network","write:session-cache"]
    },
    "cost":[
      {"when":"start","format":"cli.io/1","value":{"read_bytes":800000}},
      {"when":"rate","per_sec":1,"format":"cli.work/1","value":{"cpu_sec":0.3}},
      {"when":"run","format":"cli.work/1","value":{"calls":1}},
      {"when":"event","event":"compact","format":"cli.work/1","value":{"out":600}},
      {"when":"overall","format":"cli.work/1","value":{"cpu_sec":12,"out":4000}}
    ]
  },
  {
    "subject":{"object":"/tools/chat","op":"exec","rev":"r17"},
    "source":{"by":"/agents/reader","method":"source"},
    "traits":{"effects":["write:session-cache","read:home-config"]}
  },
  {
    "subject":{"object":"/tools/chat","op":"exec","rev":"r17"},
    "source":{"by":"/meters/scope","method":"run"},
    "context":{"input":"short-prompt","elapsed_sec":20},
    "cost":[
      {"when":"rate","per_sec":1,"format":"cli.work/1","value":{"cpu_sec":0.18}}
    ],
    "traits":{"effects":["network"]}
  },
  {
    "subject":{"object":"/tools/chat","op":"exec","rev":"r17"},
    "source":{"by":"user:guanyu","method":"human"},
    "traits":{"understandability":{"score":4,"out_of":5}}
  }
]
```

`subject` identifies the object and operation; revision and context help readers decide whether observations still apply. `source` records who and how, not proof of identity. Everything else is optional. Several assessors may disagree, including two runs of the same program.

`needs` describes prerequisites, not consumption. A tool may need a writable directory and never write it. `traits` is open JSON; a domain can also describe entry points, external file access, persistence, interruption or whatever else matters. Unknown is not false.

The timing words describe different views:

- `start`: expenditure on startup.
- `rate`: expenditure over the stated number of seconds, not a lifetime total.
- `run`: expenditure for one complete invocation, independent of its duration as a reporting unit.
- `event`: expenditure attributable to a named event during execution, per occurrence.
- `overall`: the assessor's rough combined estimate for the invocation under consideration.

These views **can overlap**. Never automatically add them. A whole-run observation may already include startup and compaction. A format can also describe occupancy such as held slots or peak bytes; these are not amounts to integrate over time.

An exec-able folder may ship its self-assessment in `X/cost.json`. An independent assessor can keep the same shape elsewhere or return it directly; nobody needs permission to edit X to assess it. A kernel receives records or explicitly reads a file. No path search, prefix dispatch or execution merely to read a declaration.

**Measurement**

The small functional interface is `measure(subject, context) -> assessment`. An optional `aos req M measure` takes one JSON input object containing those arguments and returns one assessment. A local function or manually written answer is equally useful.

A source reader examines the specified revision. A run meter takes two snapshots, records their interval and any observed effects, then reports the result. A human-facing agent might show the source, ask a person to rate understandability against a supplied rubric, and return that person's answer and rubric. The agent is the intermediary, not necessarily the assessor.

Measurement need not be free, automatic, or numeric. Executing the subject to measure it is distinct from asking for an existing assessment. Nothing in this interface authorizes an experiment or requires an assessment before exec.

**Stat and Operations**

Keep R1's separation between a reading and its metadata. A proc may answer `aos req P D readings`, following the existing limit vocabulary. A kernel may instead construct the same snapshot itself.

```json
{"format":"eca.scope/1","series":"scope:734","epoch":"birth:91",
 "at":"2026-12-21T08:00:00Z",
 "value":{"cpu_usec":8120000,"mem":913000000,"mem_peak":950000000}}
```

A resource can be ordinary JSON. The format's spec can supply a JSON description of the arithmetic it supports:

```json
{"format":"eca.scope/1","fields":{
  "cpu_usec":{"unit":"us","add":"sum","sub":"counter"},
  "mem":{"unit":"byte","add":"sum","sub":"change"},
  "mem_peak":{"unit":"byte"}
}}
```

`counter` subtracts cumulative readings; `change` gives signed change. `sum` combines disjoint contributions. No operation on `mem_peak` is implied. A peak over an interval cannot generally be reconstructed from two lifetime peaks. Unsupported operations are distinct from missing measurements.

Alternatively a resource is an aos object R. Its value can travel by explicit reference, e.g. `{"format":"trust.evidence/1","object":"/run/report/42"}` instead of `value`. R can provide `.add`, `.sub` or other operations defined by its format. No compulsory conversion of the object into numeric JSON.

For a common executable convention, invoke `R/.add` or `R/.sub` with the other operand as one JSON stat on stdin; stdout is one result stat, inline or by reference. R is the left operand: `later/.sub` receives earlier. Return a fresh result, not an implicit mutation. An object snapshot must refer to a stable value, not a name that continually changes underneath the reader.

The format documents operand compatibility and result meaning. For example, evidence objects can implement union and set difference. A consumer explicitly chooses whether to invoke an object's operations; reading an assessment containing a reference never runs them.

**Diff and Library**

Keep R1's continuity rules. Compare snapshots of the same format, series and epoch in observation order. Counter decrease within an epoch gives unknown; missing or null inputs give unknown unless that format explicitly guarantees a sparse zero. A changed epoch makes the interval incomparable. Persisted totals can survive restart; daily totals change epoch at midnight. Storage rotation alone need not change it.

`proto9/lib/base/aosstat.py` retains `stat`, `snapshot`, `check`, `add`, `sub` and `diff` from R1. Replace the single-cost accessor with `costs(assessment, when, format)` returning matching entries without combining them. The arithmetic functions accept an explicitly supplied numeric descriptor or operation adapter. The library does not find or launch providers, choose an assessor, or decide which claim to believe.

**Proc and Kernel**

An interface belongs to a spec. Describe the two sides in their own documentation or optional machine-readable descriptions, for example:

```json
{"offers":["eca.slot/1","eca.scope-readings/1"]}
```

```json
{"manages":["eca.scope-readings/1"]}
```

Here the first describes what X's proc offers; the second says K can manage a proc through its scope readings. Their common name identifies the same contract, including request arguments, units and semantics. The kernel need not understand slots to use readings. A proc offering only slots still works with a slot manager.

A declaration about X before exec is not a live endpoint. The caller supplies X, P, K or other needed arguments explicitly. A spec's ordinary decl files can demonstrate conformance; no new inheritance, runtime negotiation, mandatory check or registry.

**Existing Users**

- LLM exposes booked counters and can assess token expenditure per event or run. Agent totals remain a distinct format. Unknown token coverage stays visible.
- Eca measures scope CPU rates and memory, and can consume an estimated startup or held load separately from current measurements.
- Attention's existing `check` supplies an input-dependent assessment. A human rating obtained through attention is another assessment, not the attention cost of obtaining it.
- Trust can consume independent source reviews, measured effects and human judgements, with object-defined evidence operations instead of a universal numeric trust scale.

Keep the existing ledgers, `limits.json`, `aoslimit.py` and judgement semantics. Adapt readings incrementally. Matching an interface does not prescribe what the manager must do.

**3. Other Drafts**

**Fable**
- Adopt `readings`, domain-specific names, the distinction between combining simultaneous subjects and accumulating successive events, and the existing attention dry-run precedent.
- Adopt the idea of testing arithmetic laws where the format promises them. Do not require every format to reconstruct the later snapshot from a diff.
- Reject `sub(gauge)=later` as the default difference. Memory falling from 900 to 700 is a change of -200, not a cost of 700.
- Reject automatic zero for an absent earlier counter and skipping unknowns in all sums. A missing measurement followed by 80 does not establish 80 units of consumption.
- Reject longest-prefix cost lookup and limiting claims to numeric predicted diffs. Neither fits independent assessments, prerequisites or human-scored traits.

**Argon**
- Adopt separate metadata, format-bound cost blocks, signed gauge subtraction, explicit epochs and static reading without execution.
- Adopt fork 2B in object form: operations live under the resource, not solely in a Python kind table. Keep declarative arithmetic as the inexpensive common case.
- Reject returning the later counter as a lower bound on every decrease. Retention can lower a ledger total from 100 to 80 with zero intervening usage. A known reset to zero is a narrower case.
- Reject coupling `better`, limit validation and trust floors to generic arithmetic. A quantity can be desirable in one decision and undesirable in another.
- Defer automatic rates and per-field epochs. A meter can divide a valid delta by observed elapsed time; split readings with independent lifetimes when necessary.

**4. Open Forks**

1. **Is the self-description primarily a cost or an exec description?** Recommend `X/exec.json` for the expanded assessment, since prerequisites and effects are not costs. Alternatively retain `X/cost.json` as illustrated: fewer new names, but the name understates its contents.
2. **What owns executable arithmetic?** Recommend operations on the resource instance, with the other operand supplied explicitly. This directly supports opaque objects. Alternatively put operations on a separate format object receiving both operands: easier sharing across many values, but values need a separately supplied operator.
3. **How much vocabulary should be common?** Recommend standardizing the source, subject and timing skeleton and leaving trait names open. Alternatively ship a small named trait vocabulary for the six axes immediately: easier cross-object comparison, but each axis needs a precise meaning before different assessors can agree.
