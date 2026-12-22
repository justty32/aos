Argon's Round 2 response for resource-framework-1221: addendum updates, revised design, peer review, forks.

# Resource Framework (Argon, R2)

## 1. Against the addendum

1. **Prereqs & timing split**: *Change*: R1 §4 had flat `est`/`max`/`uses` by `on`; add `prereq` and 5
   timing buckets (`startup`, `per_time`, `run`, `on_event`, `overall`). *Stay*: static JSON, format-bound
   values, claim-not-fact. *Conflict*: none.
2. **Traits (six axes)**: *Change*: add open `traits` using the six axes (`side_effects`, `idempotent`,
   `touches_outside`, `continuous`, `has_entry`, `deterministic`, `affects`) as starter keys, not a closed
   schema. *Stay*: free-form JSON. *Conflict*: none.
3. **Assessed by others**: *Change*: generalize `S/cost.json` to an **assessment** with `source` (`by`,
   `method: self|src|run|human`, `at`, `target`). `S/cost.json` is `self`; external ones live with
   assessor/kernel (or `S/assessments/`). *Stay*: no registry. *Conflict*: R1 single-cost model.
4. **Measuring is a function (program/agent/human)**: *Change*: add one callable **measurer** contract
   (`exec`/`req` -> assessment JSON, or exit 3 pending). *Stay*: explicit calls, no daemon. *Conflict*: none.
5. **Proc/kernel fit (interfaces, not inheritance)**: *Change*: add kernel `manages` (`formats`, `reads`,
   `acts`) + structural matching on shared formats. *Stay*: no discovery/inheritance/enforcement.
6. **Resource as JSON or aos object (`.add`/`.sub`)**: *Conflict*: overturns R1 §8 / Fork 2A. *Change*:
   keep declarative JSON as fast in-process path, AND support aos-object `.add`/`.sub`/`.merge`/`.cmp`
   (opt-in `allow_exec` so untrusted code never runs implicitly). *Stay*: 5 numeric kinds.

## 2. Revised design

Unchanged from R1 §1, §8: optional formats + small lib; no discovery, inheritance, registry, policy,
enforcement, or unit conversion; `aoslimit.py` and existing ledgers stay intact.

### 2.1 Stat, snapshot, diff (updates R1 §2, §5)

- **Stat**: `{"format":"<fmt>","value":{...}}` (finite numbers, labels, or `null` = unmeasured).
- **Snapshot**: adds `series` (subject/slice ID, astra), `epoch` (continuity ID or `{field:str}`), `at`
  (UTC RFC3339). Exposed via `aos req X <domain> stat [--who <id>|--all]` + `stat --format` (fable),
  `X/<domain>/stat.json`, or in-process dict.
- **Diff (`diff(fmt, before, after, *, on_reset='error')`)**: requires matching `format`, `series`, and
  `after.at >= before.at` -> `{format, from, to, dt, value, flags?}`. On epoch change or counter drop:
  `'error'` refuses incomparable pairs (astra); `'lower_bound'` emits `after` + `flags.reset`. Unrebased
  `peak` and `null`/absent omit (`unrebased`/`missing`, unless `"default":0`). `rate_of` gives `delta/dt`
  (`dt > 0`); day roll-over same as R1 §5.

### 2.2 Resource as JSON or aos object (interface of interfaces)

- **Plain JSON (fast path)**: format file (`proto9/spec/<domain>/stat-format.json` -> `$AOS_HOME/iface/`, or
  any path) uses R1 §3's 5 kinds (`counter`, `gauge`, `peak`, `last`, `floor`) + `label` (fable: equal on
  `sub`/`add`, grouped by `merge(..., by=())`), plus optional `unit`, `limit`, `better`, `rate_of`, `default`,
  and per-op overrides (`add`/`sub`/`merge`, astra). In-process math, zero forks.
- **aos object (custom/non-numeric: dep sets, trust lattices, rubrics)**: folder `R/` (value: `R/value.json`
  or `aos read R`) or `F/` (format) holds executables **`.add`**, **`.sub`**, optional **`.merge`**,
  **`.cmp`** (or maps them via `.aosm` `"mapping"` to shared `F/`). Stdin is JSON (`{"a":x,"b":y}`,
  `{"before":x,"after":y}`, `{"items":[...]}`, `{"value":x,"limit":row}`); stdout is result JSON; exit `0`
  ok, `1` unsupported/incomparable, `2` bad. `aosres.py` runs declarative JSON by default and invokes
  `.add`/`.sub` only with `allow_exec=True` or a trusted `F/`. Optional `decl/`: `add(e, diff(e, l)) == l`.

### 2.3 Assessments: multi-source, timing split, prereqs, traits

One JSON shape covers **self-declaration** (`S/cost.json` on exec-able `S`) and **external assessments**
(kept by assessor/kernel, e.g. `K/assessments/<id>/*.json`, or `S/assessments/`):

```json
{"target":"proto9/src/agent","source":{"by":"bench-1","method":"run","at":"2026-12-21T14:20:00Z"},
 "prereq":{"env":["AOS_HOME"],"needs":["llm.usage/1"]},
 "traits":{"side_effects":true,"idempotent":false,"touches_outside":true,"continuous":true,
  "has_entry":true,"deterministic":false,"affects":["workspace"]},
 "cost":{"startup":[{"format":"eca.slot/1","est":{"running":1,"mem":400000000}}],
  "per_time":[{"format":"eca.slot/1","per":"sec","value":{"cpu_sec":0.18,"mem":550000000}}],
  "run":[{"format":"llm.usage/1","est":{"calls":8,"out":6000},"uses":["in"]}],
  "on_event":{"req agent say":[{"format":"llm.usage/1","est":{"out":1200},"max":{"sec":300}}]},
  "overall":[{"format":"human.read/1","value":{"understandability":4}}]}}
```

- `source` defaults to `{"by":"self","method":"self"}` in `S/cost.json`; `method`: `self|src|run|human`.
- Items hold `value` (observed/scored), `est`/`max`, `uses` (unknown size), or a resource object path;
  input-based managers (`attention check`) keep `req X D cost ...`. `traits` is open JSON (six axes starter
  keys). One shape lets kernels compare `self`, `src`, `run`, and `human` directly.

### 2.4 Measurer interface (program, agent, human)

Any callable aos object `M` (script, agent, or human behind `attention`/`human`) is a measurer:
`aos exec M <target> [opts]` or `aos req M measure <target> [opts]` (optional rubric/workload on stdin)
-> assessment JSON on stdout (`0` ok, `1` unable/refused, `2` bad args, `3` pending for async runs/agents/
humans, delivered via `listen`/mail/file). Callers stay agnostic to whether `M` benchmarks `S` in scratch
(`diff` for `per_time`, sandbox for `traits`), reads `S` as an agent, or asks a human.

### 2.5 Object-kernel match & shared lib

- **Object (`S`/`P`)**: states what it has -- statically in `S/cost.json` (formats, `prereq`, `traits`),
  live via `stat` (and control words like `sleep`/`ctl pause`). No inheritance.
- **Kernel (`K`)**: optionally declares what it manages through (`K/manages.json` or spec/decl):
  `{"formats":["eca.slot/1"],"reads":["cost","stat","traits"],"acts":["admit","slot"]}`.
- **Match**: structural intersection on shared formats + interfaces. One proc matches multiple kernels
  orthogonally; stacked kernels must not double-count (astra). Unmatched procs still run if `K` allows.
- **Lib (`proto9/lib/base/aosres.py`, beside `aoslimit.py`)**: R1 §6 functions plus `allow_exec=False`
  hook to `.add`/`.sub`/`.merge`/`.cmp`, `merge(fmt, snaps, by=())`, `read_assessments(paths)`,
  `limit_reading` (fable), and `match(obj_decl, kernel_manages) -> dict`. Four users: same as R1 §7,
  except Trust can use a non-numeric aos object (dep/cap set, `.add` = union, astra) plus `src`/`run`/`human`
  assessments.

## 3. On the other round-1 drafts

### fable (`drafts/fable.md`)
- **Adopt**: `readings format` live format query (§2); `label` kind + `merge(..., by=())` (§3, §6);
  `add(e, sub(l, e)) == l` law (§3); open `KINDS` dict (§3); `limit_reading` (§6); ledger rows as diffs (§2).
- **Reject**: `gauge` `sub` -> `later` (§3) hides level drops and conflates `gauge`/`last` (`ctx`); flat
  dict mixing `at`/`since` with fields (§2) collides; timestamp `since` (§2, §5) breaks on sub-second
  restarts/scope IDs; absent `earlier` counter -> `0` (§5) fakes upgrade spikes; silent reset; single
  number in `X/.cost` (§4) cannot hold timing buckets, prereqs, traits, or multiple sources.

### astra (`drafts/astra.md`)
- **Adopt**: `series` + `epoch` continuity (§2, §5) -- fixes R1 slice-mismatch bug; `stat` vs `snapshot`
  split (§2, §5); strict `on_reset='error'` default (§5); per-op overrides and strict peak omission (§3);
  non-numeric Trust dep-set (§3, §7); anti-double-counting rule for stacked kernels (§8).
- **Reject**: omitting `merge` and `limit` helpers (§6) duplicates them across 4 kernels; banning opt-in
  lower-bound reset (§5) hurts `eca-kernel --again`; flat `{held,used,call}` `cost.json` (§4) misses timing
  split/prereqs/traits/sources; non-resolvable format names (§3) block aos-object ops.

## 4. Forks for the user

1. **Self-declaration file (`S/cost.json` vs `S/profile.json` vs `S/.cost`)**:
   - **A (rec): `S/cost.json`**. Matches "cost interface" and `limits.json`; no new noun (`prereq`/`traits`
     live inside `cost.json`).
   - **B: `S/profile.json`**. Fits `prereq` + `traits` + `cost`; adds one new noun.
   - **C: `S/.cost`** (JSON only, fable). Beside `.exec`; risks confusion with removed `.cost`.
2. **Live snapshot request word (`stat` vs `readings`)**:
   - **A (rec): `stat`** (`aos req X D stat`, `stat --format`). Matches your word/cgroups; no clash with
     base `aos stat X`; aligns `limit/ways.md` and `attention`'s unbuilt `readings`.
   - **B: `readings`** (fable). Already in `limit/ways.md` and `attention/main.md`; splits vocabulary.
3. **Where `.add`/`.sub` live (format + optional value object vs value object only)**:
   - **A (rec): Format folder `F/` owns `.add`/`.sub`; value folder `R/` may map/override**. Works for
     plain JSON and folder objects alike; tiny dispatch rule.
   - **B: Value object `R/` only**. Literal; plain JSON snapshots cannot use custom `.add`/`.sub`.
4. **Counter reset in `diff` (strict default vs always lower-bound)**:
   - **A (rec): Strict default (`on_reset='error'`), opt-in `'lower_bound'` (+ `flags.reset`)**. Never
     silently under-bills; `eca-kernel --again` can opt in. Adds one kwarg.
   - **B: Always emit `after` + `flags.reset`**. Simpler API; callers ignoring `flags` undercount.
