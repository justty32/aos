Round-3 text by fable: final position on each of the 13 open points, marked agree, hold or user, then what the other two round-2 texts got wrong.

# Resource framework (fable, R3)

1. **Stat shape — agree** (envelope; astra, argon). `{format, series, epoch, at, value}` with `value` flat. I drop the flat form: `at`/`since` can collide with field names, and a value held as an object needs somewhere to sit. One condition, which I think both meet: an existing ledger row is a valid `value` as it stands.

2. **Reset / continuity — agree** (opaque `epoch`; strict by default, opt-in lower bound; argon). A start time is one valid epoch string, so `since` is covered. Astra is right that later's value is not always a lower bound (retention can lower a total). Prometheus `rate()` takes the later value on a drop, which is the precedent for keeping the opt-in.

3. **Missing earlier counter — agree** (unknown; astra, argon). I drop "counts as 0". Prometheus likewise computes no increase from a series' first sample. Zero only where the format says a missing field means zero.

4. **Field arithmetic — agree** (kinds plus per-op overrides; argon). Kinds follow OpenMetrics metric types; astra's `add`/`sub` words are the overrides. Built in: `counter`, `gauge` (signed sub), `peak`, `last`, `floor`, `label`. I take `peak` over my `max`, which collides with `max` in `limits.json`. Keys: `unit` and `default` in. `limit`, `better`, `rate_of` out; astra and I both reject them: the first two are judging, a rate is the reader's own division.

5. **Timing parts — agree** (fixed keys; fable, argon), with astra's words as the keys: `start`, `rate`, `run`, `event`, `overall`. They are the shortest and sit between my names and argon's. Each key maps format name → value; `event` maps event name → that; `rate` is per second. Parts may overlap and are never added automatically (astra).

6. **Prerequisites — agree** (astra's `needs`: open, non-resource; argon's `prereq` is the same thing). I drop my `need` as a timing part: "must be free before exec" is what a kernel already reads from the current-value fields of `start`, so it said one thing twice.

7. **`est`/`max` in a claim — agree** (one value per field; fable, astra). cgroups precedent: the process side reports `memory.current`, the manager sets `memory.max`. Ceilings stay in `limits.json`. `null` means used, size unknown, which replaces `uses`.

8. **Self-declaration file name — user.** A name he will see. My pick is `X/cost.json`: his word ("cost interface"), same family as `limits.json`, and two of us hold it. `exec.json` describes the contents better but sits too close to `.exec`.

9. **Where others' assessments live — agree** (with whoever made or asked for them; all three). Unix precedent: you do not write into another owner's folder. `S/assessments/` is out.

10. **Who owns `.add`/`.sub` — agree** (argon's 3A: the format folder owns them and takes both operands; a value object may bring its own). A plain JSON value has no folder to hold programs, so value-only cannot be the rule. Astra's case, an opaque value object, is the override.

11. **Kernel side of the match — agree** (the shared name is a format name; argon, fable). The kernel's side is a list of formats in its spec, written as JSON data if wanted, plus which of the two ways it reads each: claim or live readings. That last part answers astra's point that offering a format in a claim is not offering it live. Not a runtime file `K/manages.json`: existing aos decl practice keeps such text in the spec folder. `acts` out: it describes policy.

12. **Request word — agree** (`readings`; fable, astra). Existing aos specs settle it: `limit/ways.md` and `attention/main.md` already say `readings`, and `stat` is a base operation with its own meaning. The interface can still be called the stat interface.

13. **Lib surface — agree.** Module `aosstat` (fable, astra); it sits beside `aoslimit` and is about stats. In: `check`, `add`, `sub`, `diff`, `merge(by=)`, `costs` (astra's: returns matching entries, never combines), `limit_reading`. Out: `over_limit` and `.cmp` (judging belongs to `aoslimit`); `pick`, `spread`, `match` (mine and argon's; each is a one-line filter or intersection and not worth a name).

## Not in the list

- **A missed point: where a human score goes.** `traits` (astra) or a format value (argon, fable). I hold format value: a score needs a unit and a scale, and only a format states them.
- **argon**: exit 3 for "pending" from a measurer. The base spec already owns exit codes 0 to 3; a domain meaning must be 4 or higher.
- **argon**: `$AOS_HOME/iface/` and "resolvable format names" are still in r2. A shared folder that names resolve through is a registry, which the brief rules out; the reader is handed the format.
- **astra**: `rate` carries `per_sec: N`. That gives two ways to write one rate (0.3 per 1 s, 3 per 10 s). Fix it at per second.
- **astra**: r2 says "R is the left operand" of `.sub`. With the format folder owning the ops (point 10), both operands go on stdin and order is named, not implied.
