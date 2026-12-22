Round-2 draft by fable: my round-1 design checked against the user's 12-21 addendum, the revised design, my answers to astra and argon, and the forks left.

# Resource framework (fable, R2)

## 1. Against the addendum

1. **Self-declared, split by when.** *Changes:* r1 had one stat per call word. Now a declaration has six timing parts: `need`, `start`, `rate`, `run`, `after`, `about`. *Stays:* every part is a stat in a named resource's format, so the same `add`/`sub` works on claims and on measurements. *Conflict:* r1 left nulls out; a part must be able to say "I use this, size unknown", so null comes back.
2. **Traits.** *New:* r1 had none. A declaration gets `traits`: plain values, no arithmetic, the six axes as suggested names.
3. **Assessed by others.** *Changes most:* r1 had one cost per object. Now the unit is an **assessment**: one declaration plus `of`, `by`, `how`, `at`. The object's own file is just the assessment with `how:"self"`. *Stays:* "estimate and actual are both stats"; a measured assessment is made with `sub`.
4. **Measuring is a function.** *New:* a measurer is any exec-able thing that takes an object and returns one assessment line. An agent or a human fits without a special case. A measurer may declare its own cost (asking a human costs attention).
5. **Interfaces, not inheritance.** *Stays:* r1 already had no inheritance and no registry. *Changes:* r1 never said what the match is. Now it is said plainly: the shared thing is the resource's name; the object names it in its declaration, the kernel names it in what it manages by; the match is the intersection.
6. **Resource as JSON or aos object.** *Conflict:* r1 said the kind table is the whole contract and new kinds are Python entries. That is too closed. A resource may now be a JSON format file or a folder with its own `.add`/`.sub`. I drop my objection to argon's fork 2B, as an option beside kinds.

## 2. Revised design

Four data shapes (resource, stat, assessment, and the match) plus one lib. Still no policy, discovery, enforcement or registry; every part is optional.

### 2.1 Resource: JSON or an aos object

A **resource** is a name plus the rules for its stats. Two forms, same contract:

- **JSON**: a format file, field → `{"kind","unit"}`, kinds as r1 §3 (`counter`, `gauge`, `max`, `label`).
- **aos object**: a folder with `.add` and `.sub` (optionally `.merge`). Each reads two stat lines on stdin and prints one. It may also hold a format file; its own programs win.

The lib's `ops(resource)` returns `add`/`sub`/`merge` for either form, so callers do not care which. A missing op means "not supported", which is itself the declaration the user asked for. The reader is handed the resource (path or dict); a name is never searched for (astra's rule).

### 2.2 Stat

Same as r1 §2: one flat JSON object, optional `at` and `since`, read with `aos req X D readings`.

### 2.3 Assessment: one shape for every source

```json
{"of":"/src/claude","by":"/src/claude","how":"self","at":"2026-12-21T08:00:00Z",
 "need":  {"eca":{"running":1,"mem":900000000}},
 "start": {"eca":{"cpu_sec":2}},
 "rate":  {"eca":{"mem":900000000,"cpu":0.3},"llm":{"out":40}},
 "run":   {"eca":{"mem_peak":1200000000},"llm":{"calls":null}},
 "after": {"req say":{"llm":{"calls":3,"out":4000}}},
 "about": {"eca":{"running":1},"llm":{"out":20000}},
 "traits":{"effects":true,"idempotent":false,"outside":["net"],"long":true,"deterministic":false}}
```

- `of` what is assessed, `by` who says so, `how` they know: `self`, `read` (read the source), `run` (ran it and measured), `score` (judged). `how` is an open word.
- Timing parts, each a map resource → stat:
  - `need`: must be free before exec; nothing is used yet.
  - `start`: used once on coming up.
  - `rate`: while running. A gauge field is what is held; a counter field is per second.
  - `run`: the whole run, start to exit.
  - `after`: event name → what one such event uses. A request's words are the usual event; this replaces r1's call-word table.
  - `about`: the rough overall figure. A kernel that wants one stat reads this.
- A number is an estimate. `null` means "used, size unknown". Absent means no claim.
- `traits`: open names; values are true/false, a word, or a list. The six axes are the suggested names (`effects`, `idempotent`, `outside`, `long`, `entry`, `deterministic`). No arithmetic; an unknown name is ignored.
- The object's own claim is a plain file in X, read without running anything. Assessments by others are lines kept by whoever made or asked for them. X's folder holds only X's words.

### 2.4 Measurer

A measurer is anything exec-able that, given an object, prints one assessment line with itself as `by`. Nothing else is fixed.

- **Program reading source**: `how:"read"`; fills `traits`, perhaps `need`.
- **Program running it**: takes `readings` before and after, `sub` gives `run`; divided by elapsed seconds gives `rate`; the first reading after launch gives `start`. `how:"run"`.
- **Agent**: asked by `say`; answers the same line. `how:"read"` or `"score"`.
- **Human**: asked through attention; the answer becomes a line with `how:"score"`, e.g. resource `human` with field `understandable` of kind `gauge`.

A measurer is itself an object, so it may carry its own claim: scoring by a human declares `{"attention":{"asks":1}}`.

Several assessments of one object are just several lines. `pick(lines, how=, by=)` selects; `spread(a, b)` gives the per-field gap between two (claim vs measured). Which source to believe is the reader's policy, and where trust enters.

### 2.5 The match

Both sides say a resource name; nothing else links them.

- The object says "I have this": resource names appear in its claim (`X/cost.json`), and it may answer `readings` for them.
- The kernel says "I can manage procs through this": its spec lists the resources it manages by. This is prose plus the format files beside its code, as decl already works.
- `match(assessment, resources)` returns the parts whose resource the kernel named. Empty is a valid result: the kernel then runs the object unmanaged, or refuses; that is its rule.

No base class, no registration, no lookup walk. One object can match three kernels; one kernel can manage objects that have never heard of it, using a measured assessment in place of a claim.

### 2.6 Diff and lib

Diff across time is r1 §5 unchanged, with one addition from astra: a producer that resets must change `since`, even when the counter has already passed its old value.

`proto9/lib/base/aosstat.py`, pure except that `ops` may run an object's `.add`/`.sub`:

- r1: `check_format`, `check_stat`, `sub`, `add`, `merge`, `limit_reading`, `KINDS`.
- new: `ops(resource)`, `check_assessment(a)`, `match(a, resources)`, `pick(lines, how=, by=)`, `spread(a, b)`, `part(a, when, resource, event=None)` (replaces `cost_for`).

`aoslimit.py` and `limits.json` stay as they are.

### 2.7 Users

As r1 §7, with these changes. **eca-kernel** matches `need.eca` against free slots and memory, and may fill a `how:"run"` assessment from its own ledger rows. **llm kernel** matches `after` and `about`. **attention** is both a resource and the road to a human measurer. **trust kernel** is the main reader of several sources: it compares `self` with `run` using `spread`, and reads `traits`.

## 3. On the other two round-1 drafts

**astra**

- Adopt: the reader is handed the format, never searches by name. A change of meaning gets a new name. "Never book a prediction as a measurement." A format may bring its own `add`/`sub`; the addendum confirms it. `X/cost.json` over my `X/.cost` (plain file, like `limits.json`). Null = unknown, absent = no claim. Signed subtraction for current values: my gauge becomes `sub` = later − earlier, `add` = sum, which also keeps my law.
- Reject: the `format`/`value` envelope with `series` and `epoch`. Ledger rows are flat already; labels say what was measured and `since` says which history. Reject per-field `add`/`sub` words: same content as kinds, two words where one will do. Reject `held`/`used`/`call` as cost parts: the field's kind already says it, and the user's timing split replaces it. Reject failing on a reset: later's values with a new `since` is still a true reading.

**argon**

- Adopt: `floor` (my open `min`) as a built-in kind. Fork 2B program ops, now as an option. `uses` (touched, size unknown), written as null. Reading a claim never runs code.
- Reject: `est` + `max` in a claim; a ceiling is a limit and belongs in `limits.json`. Reject `limit`, `better`, `rate_of`, `default` in the format: the first two follow from the kind, a rate is the kernel's own division, a default hides a missing reading. Reject `$AOS_HOME/iface/`: a shared install folder is a registry. Reject `over_limit` in this lib and `min` rows in `limits.json` for now: judging stays in `aoslimit`; trust can limit `risk` with `max`.

## 4. Forks for the user

1. **Timing parts.** (a, recommended) Six fixed names `need start rate run after about`: his list as he said it, one place to look. (b) An open list of parts each with a `when` word: nothing to rename later, but two objects may split differently and cannot be compared. (c) Only `about` and `after` first: smallest, but drops most of what he just asked for.
2. **Resource as an object.** (a, recommended) JSON kinds, plus a folder with `.add`/`.sub` as an equal option: his words; costs one subprocess per op and running the resource's code. (b) JSON kinds only in the first build: nothing to trust, but sets and trust need Python.
3. **Where others' assessments are kept.** (a, recommended) With whoever made or asked for them; X holds only its own claim. No shared place, so a reader must be told where. (b) A folder beside the object, one file per assessor: easy to find, but others write into X.
4. **Word for a reading.** (a, recommended) `readings`: already in `limit/ways.md`, and `stat` is a base operation. (b) `stat`: his word, and both peers chose it; I accept it if `aos stat X` and `aos req X D stat` are told apart in the spec.
