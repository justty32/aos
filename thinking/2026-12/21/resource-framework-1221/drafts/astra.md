Round-1 draft by astra (GPT astra), saved verbatim by opus from its reply.

## 1. Summary

Give a kernel three independently usable things: a **stat** (a reading in a named format), a **format description** (what arithmetic on those readings means), and a **cost** (what an object expects one operation to take, expressed in stat formats). Ship a small Python implementation of arithmetic for numeric records. A kernel can take two readings itself, ask a proc for them, or adapt an existing ledger. The framework need not know which. Keep `aoslimit` beside this library: one describes quantities, the other already describes rules about quantities.

## 2. Stat interface

A stat is a JSON object with `format` and `value`. The format owns the shape of `value`. For a snapshot suitable for comparison over time, add `series`, `epoch` and `at`.

```json
{
  "format": "eca.scope/1",
  "series": "/home/u/aos/run/opus/eca/scope",
  "epoch": "scope-734",
  "at": "2026-12-21T08:00:00Z",
  "value": {
    "cpu_usec": 8120000,
    "mem": 913000000,
    "mem_peak": 950000000
  }
}
```

`series` identifies what was measured, including any selection (caller, model, window, etc.). `epoch` identifies one continuous accounting history within that series. Both are opaque strings chosen by the producer. `at` is the observation time, not necessarily the last event time.

An optional `aos req P stat [args...]` returns one JSON line. A kernel part can likewise offer `aos req K eca-kernel stat ...`. The producer defines the arguments. A kernel reading cgroups directly can construct exactly the same object without a request. No proc-wide list of resources is necessary.

## 3. Interface of interfaces

A stat format is itself something that can implement an interface: given two values of this format, which operations make sense, and how are they done?

Start with a standard implementation for flat numeric records. In the spec folder defining a format, keep a data file, e.g. `scope-stat.json`:

```json
{
  "format": "eca.scope/1",
  "fields": {
    "cpu_usec": {"unit":"us", "add":"sum", "sub":"counter"},
    "mem": {"unit":"byte", "add":"sum", "sub":"change"},
    "mem_peak": {"unit":"byte"}
  }
}
```

- `sum`: add contributions from disjoint subjects. The caller determines disjointness.
- `counter`: later minus earlier; a decrease invalidates the difference.
- `change`: signed subtraction. A drop in current memory is meaningful.
- No operation declared: omit the field from that operation. Neither summing independent peaks nor subtracting lifetime peaks gives the peak of interest.

The format's prose defines the quantities, including coverage and units. Equal field names or units alone do not establish compatibility. A change in meaning gets a new format name.

The reader explicitly supplies the description it understands. A format name is not a path to search or code to load. The usual spec decl files can show how to check a format or producer; the JSON above is data, not a new decl syntax.

A nonnumeric format can supply its own implementation of `add` or `sub` with the same argument/result convention. No expression language in JSON.

## 4. Cost interface

For an exec-able folder X, offer an optional ordinary `X/cost.json` describing **one exec of X**. Example for a CLI launcher:

```json
{
  "held": {"format":"eca.load/1","value":{"running":1,"mem":null}},
  "used": {"format":"eca.work/1","value":{"cpu_sec":12}}
}
```

`held` estimates concurrent occupancy, `used` consumption attributable to the operation, `call` a property of the individual request. Each is optional and is a stat without snapshot metadata. `12` is an estimate, not a ceiling or a reservation. Null means unknown; absence makes no claim.

For input-dependent cost, a producer can instead offer `aos req X cost ...` returning the same object, with the operation's own arguments. A producer need not expose both. The kernel chooses explicitly whether to read a file or ask an endpoint; it can also accept such an object directly from a caller.

Unlike the removed `.cost`, there is no word-prefix dispatch, metatable lookup, arbitrary executable reader, or universal `aos cost` command. A consumer can actually add a held estimate to a compatible current reading. It can ignore the estimate, too. **Never book a prediction as a measurement.** The actual cost comes from readings or an event recorded by the accountant.

## 5. Diff across time

Take the snapshot in section 2, then another in the same series and epoch with `cpu_usec=9120000`, `mem=900000000`, `mem_peak=970000000`. `diff` gives:

```json
{"format":"eca.scope/1","value":{"cpu_usec":1000000,"mem":-13000000}}
```

A difference is a stat, not another snapshot. It says nothing about the highest memory between observations.

- Require matching format, series and epoch, and ordered observations. Reject incomparable pairs rather than guessing how much was spent before a reset.
- A restart changes the epoch only if it breaks continuity. A saved agent total can continue; a recreated cgroup cannot. A proc registration ID alone is not a launch ID.
- A daily counter gets a new epoch at UTC midnight. To span midnight, sample a continuous total or obtain separate complete intervals from the ledger. Rotation of storage alone need not reset a counter.
- A missing or null operand yields null for that supported field. A decreasing counter also yields null. A producer must change epoch on reset even if the new reading has already overtaken the old one. Without reliable continuity, expose a plain stat, not a comparable snapshot.

## 6. Shared lib

`proto9/lib/base/aosstat.py`, operating on ordinary Python JSON values:

- `stat(format, value)` — construct a stat.
- `snapshot(stat, series, epoch, at)` — attach observation metadata.
- `check(desc, stat)` — optional format and numeric checks.
- `add(desc, a, b)` — combine compatible contributions.
- `sub(desc, later, earlier)` — apply declared field subtraction.
- `diff(desc, earlier, later)` — check snapshot continuity, then subtract.
- `cost(obj, kind, format)` — extract a matching estimate or return `None`.

Arithmetic returns a fresh stat. Reject incompatible formats or malformed operands with `ValueError`; unknown readings are data, not errors. The numeric implementation accepts finite numbers, not booleans. File I/O, requests, clocks, locks, choice of accounting window and comparison with a limit stay with the caller.

## 7. Four users

**LLM kernel.** Declare `llm.booked/1` for ledger `calls/in/out/sec`, distinct from agent successful-call totals. Adapt the existing per-model/caller cache to `snapshot`; use `diff` for a caller's interval. Describe token totals as reported tokens, not proof of complete usage.

**Eca-kernel.** Declare `eca.scope/1` above and `eca.load/1` for current aggregate load. Use `diff` on scope CPU, divide by elapsed time locally, and optionally `add` a launcher's predicted slot to current slots. Keep the existing sampler and slot lifecycle.

**Attention.** Declare `attention.item/1` for the existing reading score, lines, terms, figures and options. Expose that score as `call` cost without admitting anything; adapt charged totals separately for `diff`. A fronting agent can quote its own cost without changing the user's accountant.

**Trust kernel.** A first format might report a module's claimed dependencies as a set, with union implemented locally and no subtraction. A router can inspect a declared cost of using an external library without pretending trust is additive or prescribing a trust score.

Migration is by adapters, one reading at a time. No ledger conversion. Keep `limits.json`, `aoslimit.py`, and existing judgement semantics unchanged; their `cost` strings remain local reading names.

## 8. Deliberately left out

Resource discovery, kernel selection, registration, enforcement, reservation and settlement protocols, automatic parent/child aggregation, global unit conversion, a shared price or trust scale, and a mandatory storage layout. In particular, seeing the same work at two stacked kernels is not permission to add their readings.

## 9. Forks for the user

1. **Where should a static exec cost live?** Recommend an ordinary `X/cost.json`: inspectable without executing anything, but only directly applicable to folders. Alternatively make cost solely a callable interface: one shape for static and dynamic answers, but querying an unstarted object then needs a separately callable provider.
2. **How far should the first arithmetic interface reach?** Recommend numeric descriptors plus locally supplied implementations for other formats. Alternatively standardize callable format objects with `add` and `sub` requests now: language-independent custom arithmetic, at the cost of another endpoint and a decision about whose arithmetic code to run.
