Joint design of fable, astra and argon for resource-framework-1221 after four rounds and one review: formats and one small lib for stats, claims and measurements, with four forks left for the user.

# Resource framework: joint design

## 1. Summary

Three questions, each usable alone:

- What can be done with a measurement? A **resource** format answers.
- What can be measured about a proc? A **stat** answers.
- What can be said about an exec? An **assessment** answers, made by the object itself or by anyone else.

One lib, `aosstat.py`, does the arithmetic. An object and a kernel **match** when both name the same interface. Nothing here is policy, discovery, enforcement or a registry. Every part is optional, and a kernel that ignores all of it is still valid. `aoslimit.py` and `limits.json` stay as they are.

## 2. Resource: JSON or an object

A resource is a format name (`eca.scope/1`) plus the rules for its values. A change of meaning takes a new name. A reader is handed the format (a path or a dict); a name is never searched for.

**JSON form.** A file in the spec folder that defines the format: field → `{"kind","unit"}`.

```json
{"format":"eca.scope/1","fields":{
 "cpu_usec":{"kind":"counter","unit":"us"},
 "mem":{"kind":"gauge","unit":"byte"},
 "mem_peak":{"kind":"peak","unit":"byte"}}}
```

| kind | `sub(earlier, later)` | `add` (two amounts, one span after the other) | `merge` (side by side) |
|---|---|---|---|
| `counter` | later − earlier | sum | sum |
| `gauge` | later − earlier, signed | sum | sum |
| `peak` | none | larger | larger |
| `last` | later | the later one | none |
| `floor` | none | smaller | smaller |
| `label` | must be equal | must be equal | kept if equal; groups with `by=` |

- A `label` value is a string; every other kind is a number. `null` means not measured, and `null` in an operand gives `null` in the result.
- "None" means the field is left out of the result: unsupported is not the same as unknown.
- `add` combines amounts over consecutive spans: diffs, or per-run rows. Adding two snapshots of a gauge is not elapsed use.
- A field that is not in the format is ignored, not rejected.
- There are no other format keys. A format that needs other arithmetic is a resource object.

**Object form.** The resource brings its own programs `.add` and `.sub` (optionally `.merge`). Each prints one fresh result stat and changes nothing in place; exit 0 done, 1 unsupported or incomparable, 2 bad input. They run only when the caller asks; reading a claim never runs them. Where they live, and so how the operands arrive, is fork B. Under its first option each reads one JSON object on stdin naming both operands (`{"a","b"}`, `{"earlier","later"}`, `{"items"}`).

## 3. Stat and snapshot

A **stat** is `{"format", "value"}`. `value` is a flat object of the format's fields. An existing ledger row can be carried as a `value` unchanged, so no ledger is rewritten; its extra keys are ignored, and some rows need a small projection before the arithmetic means anything (§9). Whether a stat may point at an object-backed value in place of `value` is fork D.

A **snapshot** is a stat that can be compared over time. It adds three keys:

```json
{"format":"eca.scope/1","series":"scope:734","epoch":"birth:91",
 "at":"2026-12-21T08:00:00Z",
 "value":{"cpu_usec":8120000,"mem":913000000,"mem_peak":950000000}}
```

- `series`: what was measured, including any selection (caller, model, window).
- `epoch`: one unbroken counting history within that series. Both are opaque strings chosen by the producer.
- `at`: when it was read, UTC.

A proc may answer `aos req P D readings [<format>]` (the word is fork C). With no argument it prints one snapshot per line for every format it offers; each line carries its `format`, so the reply itself says what is offered live. With a format it prints only that one. A kernel that reads cgroups or its own ledger builds the same object without any request. A producer that cannot promise continuity gives a plain stat, not a snapshot.

## 4. Diff

`diff(fmt, earlier, later)` returns a stat, not a snapshot: `{format, from, to, value}`, where `from` and `to` are the two `at` times.

- The pair must have the same format, series and epoch, and be in time order. Otherwise it is incomparable and there is no result. Nothing is guessed about what was spent before a reset.
- A counter that went down inside one epoch means the epoch was broken: the whole pair is incomparable. There is no per-field `null` and no lower bound.
- A counter missing or `null` on either side gives `null`, never 0. A producer that knows a counter started at zero writes the 0.
- The producer changes `epoch` on every reset, even when the counter has already passed its old value. A total saved across a restart keeps its epoch; a recreated cgroup does not. A daily total changes epoch at UTC midnight.
- Deleting records that were already counted breaks continuity: the producer must change `epoch` or give a plain stat. Moving files without losing counted history keeps the epoch. The decrease check is only a backstop; it cannot see "lost 20, gained 30".
- eca: the booking epoch is not the scope's lifetime. `--again` rebases booked CPU at its first new sample while the cgroup counter may go on, so they are two series. A final reading taken before the run ends is not a whole-run measurement.
- A rate is the reader's own division of a diff by the time between `from` and `to`. The lib has no clock.
- `add(earlier, diff(earlier, later)) == later` holds only where a format promises it; a peak is left out of a diff, and an object's own ops may not allow it.

## 5. Assessment

One JSON object is one source's view of one subject. Several views of one object are several objects; none overwrites another.

```json
{"subject":{"object":"/tools/chat","op":"exec","rev":"r17"},
 "source":{"by":"/tools/chat","method":"self","at":"2026-12-21T08:00:00Z"},
 "needs":{"commands":["claude"],"network":true,"free":{"eca.load/1":{"running":1}}},
 "traits":{"effects":["network"],"idempotent":false,"long":false},
 "cost":{
  "start":{"eca.load/1":{"running":1,"mem":400000000}},
  "rate":{"eca.scope/1":{"cpu_usec":300000}},
  "run":{"llm.booked/1":{"calls":1,"out":null}},
  "event":{"compact":{"llm.booked/1":{"out":600}}},
  "overall":{"llm.booked/1":{"out":4000}}}}
```

- `subject`: the object and operation; `rev` lets a reader judge whether the view still applies.
- `source`: `by` who says so, `method` how they know: `self`, `source` (read the code), `run` (ran it and measured), `human` (a person judged). `method` is an open word. It records a statement, not proof of identity.
- `needs`: what must be there before exec. An open object: commands, network, env, and, if wanted, amounts that must be free. A need is not a use.
- `traits`: open names with plain values and no arithmetic. The six function axes are suggested names, not a schema. Unknown is not false.
- `cost`: five fixed timing keys, each mapping format name → value. `start` is used on coming up; `rate` is per second while running; `run` is one whole run; `event` maps an event name to what one occurrence uses; `overall` is the source's rough combined figure. The parts may overlap and are never added automatically.
- A claim value follows its format, like a stat's `value` (§2). `null` means used, size unknown. Absent means no claim. Ceilings stay in `limits.json`. Object-backed values: fork D.
- A human score is a value in a format (`human.read/1`, field `understandable`), because a score needs a unit and a scale.

**Self.** An exec-able folder may ship its own assessment as a plain file, `X/cost.json` (name: fork A). It is read without running anything, with no upward search and no prefix dispatch. Cost that depends on the input would be a dry-run word that returns an assessment. `attention check` is precedent for a dry-run word only: today it returns the real call's code and first line, not an assessment.

**Others.** An assessment made by someone else is kept by whoever made or asked for it. X's folder holds only X's own words, so a reader can assess a read-only object. A prediction is never booked as a measurement.

## 6. Measurer

A measurer is any callable that, given a subject, returns an assessment. A program that reads source, a program that runs the subject and diffs two snapshots, an agent, and a human reached through attention all fit with no special case.

- The call follows base `call.md`: `aos req M <domain> measure` or `aos exec M <domain> measure`, the same words both ways. The subject is the assessment's `subject` JSON on stdin; the assessment comes back on stdout.
- Exit codes follow base `call.md`. 3 means accepted, not finished yet. Where the result arrives later is the measurer's own way (attention has its item id and `listen`); nothing new is defined here.
- `source.by` is whoever judged. When a program relays a person's score, `by` is the person, not the program.
- A startup cost needs a known startup boundary. The first reading after launch is not one.
- A measurer is an object too, so it may carry its own claim: asking a human costs attention.
- Nothing here permits an experiment or demands an assessment before exec.

## 7. The match

Not inheritance. The object says "I have this"; the kernel says "I can manage procs through this"; when both name the same thing, they match.

The shared name is an **interface**: a format plus the way it is offered, either a claim (the file) or live `readings`. Naming a format in a claim does not mean offering it live.

- Object's side: the formats in its claim file, and the formats its proc's `readings` reply carries (§3).
- Kernel's side: a list in its spec, JSON data if wanted, e.g. `[{"format":"eca.load/1","via":"claim"},{"format":"eca.scope/1","via":"readings"}]`. No runtime `manages.json`.
- The match is what both sides name. The caller is handed both sides; nothing is discovered. Empty is a valid result; what the kernel does then is its own rule.

One object can match several kernels. A kernel can manage an object that never heard of it by using a measured assessment in place of a claim; nothing stands in for live readings. Two stacked kernels that see the same work must not add their readings.

## 8. The lib

`proto9/lib/base/aosstat.py`, beside `aoslimit.py`. Plain functions on JSON values: no clock, no requests, and no file I/O except `ops`, which runs a resource object's programs. One file, inside the 900-line / 24 KB limit.

- `check(fmt, stat)`: format and value checks.
- `add(fmt, a, b)`, `sub(fmt, earlier, later)`, `merge(fmt, stats, by=())`: by kind (§2).
- `diff(fmt, earlier, later)`: continuity check, then `sub` (§4).
- `ops(resource, timeout=)`: the same operations through a resource object's programs, only because the caller called it. `diff` never runs them by itself.
- `part(assessment, when, format, event=None)`: the matching entries, never combined.
- `match(offered, managed)`: the interfaces both sides name.
- `limit_reading(row, used, cand=None)`: picks the number a `limits.json` row is judged on: the field named by the row's `"cost"` in `used`, plus the same field of `cand` when the caller passes it. It knows nothing of `per`; kinds do not map to `per`.

Out: judging, waiting, exit codes, windows, `per` rules, ledgers, sampling, choosing which source to believe.

## 9. The four users and migration

- **llm kernel**: `llm.booked/1` (`calls`, `in`, `out`, `sec` counters; `running` gauge; `from`, `model` labels), after projection: rows carry `t`, `preset`, `rc` and no `calls`, so a row counts as one call, and unknown tokens stay `null` (`llmkused` sums them as 0 today).
- **eca-kernel**: `eca.scope/1`, `eca.load/1` (`running`, `mem` gauges). Ledger rows record `cpu_sec`, not `cpu_usec`, so they need projection too. A claim's `start` memory could feed admission; that is eca policy, not migration.
- **attention**: `attention.item/1`; the road to a human measurer.
- **trust kernel**: reads several sources and `traits`; its evidence can be a resource object (`.add` = union).

Migration, each step useful alone: (1) lib and format files; (2) validators take field names from formats only where they exist, with no behaviour change; their `per` rules (`held`, `per call`, `stdin` bytes, eca `cpu` cores) stay theirs; (3) `readings` words; (4) claims and measurers.

## 10. Left out

Discovery, registries, inheritance, kernel selection, enforcement, reservation, a shared currency, storage layout, automatic rates, per-op overrides, a lower bound on reset, the old `.cost` lookup and `aos cost`.

## 11. Forks for the user

In A to C the first option is the one all three accept.

**A. Name of the self-declaration file.** Folder objects only; a bare executable file has no folder.
- `X/cost.json`: his word, like `limits.json`; understates `needs` and `traits`.
- `X/exec.json`: says what is inside; sounds like launch config.
- `X/profile.json`: neutral; a new noun.

**B. Where `.add`/`.sub` live.**
- In the format folder, taking both operands: one shared copy; works on plain JSON.
- On the value, which must then be an object (the other operand may stay JSON): each value owns its behaviour, closest to his words; plain JSON gets no custom ops.

**C. The request word.**
- `readings`: the word (not this wire shape) is already in `limit/ways.md` and `attention/main.md`.
- `stat`: his word; `aos req X D stat` and `aos stat X` do not collide but read alike.

**D. May a claim or a stat carry object-backed values?**
- Both (recommended): custom resources such as trust evidence fit in a claim; a reader that runs no ops treats the value as opaque.
- Plain JSON only: simpler readers; custom resources stay in stats or evidence outside claims.

## Dissent

- Fix 9 (fable): `call.md`'s own example `aos req X ctl stop` puts an action right after the object, so `<domain>` looks optional for a measurer. Applied as written.
