Argon's Round 1 design draft for aos's optional kernel resource framework.

# Resource Framework (Argon, R1)

## 1. Summary

Three optional JSON interfaces plus one stdlib Python module (`aosres.py`), with no discovery, policy,
enforcement, or registry. Procs expose **stat snapshots**; a **stat format** (interface of interfaces)
defines `sub`/`add`/`merge`/limits via five kinds (`counter`, `gauge`, `peak`, `last`, `floor`);
exec-able folders may ship static `cost.json` in those formats. Kernels may ignore it or pair
`aosres.py` with `aoslimit.py`.

## 2. Stat interface

A **stat snapshot** separates metadata from readings:

```json
{"format":"llm-usage.v1","t":"2026-12-21T14:05:00Z","epoch":"run:2026-12-21T08:00:00Z",
 "values":{"calls":18,"in":94200,"out":12450,"sec":63.2,"running":1,"waiting":0}}
```

- `values` (req): `{field: finite_number | null}` (`bool`/`NaN`/`Inf` invalid; `null` = unmeasured).
- `format`, `t`, `epoch` (opt): format ref; UTC RFC3339 (`dt`/rates); lifetime string or `{field: str}`.
- Exposed via `aos req X <domain> stat [--who <id>|--all]` (JSON/JSONL; exit 0/1; free),
  `X/<domain>/stat.json`, or in-process dict.

## 3. Interface of interfaces

A **stat format** JSON file (`proto9/spec/<domain>/stat-format.json` -> `$AOS_HOME/iface/`, or any
path; no registry) defines `sub`/`add`/`merge`/`limit` via five field **`kind`** values:

| `kind` | `sub` (`diff`) | `add` | `merge` | `better` |
|---|---|---|---|---|
| `counter` | `b-a` (reset-aware) | `a+b` | `sum` | `low` |
| `gauge` | `b-a` (signed) | `a+b` | `sum` | `low` |
| `peak` | `b` if reset/`b>a` else omit | `max` | `max` | `low` |
| `last` | `b` (`t2`) | `b` | omit | `low` |
| `floor` | omit | `min` | `min` | `high` |

Opt keys: `unit`, `limit` (`used|held|call`), `better` (`low|high`), `rate_of` (counter for `delta/dt`),
`default` (`0`, sparse counters); top-level `ops` (derived if omitted). `decl/` may check conformance.

```json
{"format":"eca-slot.v1","fields":{
 "running":{"kind":"gauge","unit":"slot","limit":"held"},"mem":{"kind":"gauge","unit":"byte","limit":"held"},
 "mem_peak":{"kind":"peak","unit":"byte"},"cpu_sec":{"kind":"counter","unit":"sec","limit":"used"},
 "cpu":{"kind":"gauge","unit":"core","limit":"held","rate_of":"cpu_sec"}}}
```

## 4. Cost interface

An exec-able folder `S` may ship static **`S/cost.json`** (array of format-bound blocks):

```json
[{"format":"eca-slot.v1","on":"exec","est":{"running":1,"mem":500000000},
  "max":{"running":1,"mem":1500000000},"uses":["cpu_sec","mem_peak"]}]
```

Keys: `format` (req), `on` (default `"exec"` or `"req <words>"`), `est`/`max` (numbers in `format`),
`uses` (touched fields, unknown size).

- **Read**: `read_cost(path)` reads JSON directly -- never runs code (safe before trusting `S`), no
  upward walk/`AOS_MTPP`; absent = no claim. Running managers (`attention check`) may answer
  `aos req X <domain> cost <words...>` in the same shape.
- **Vs old `.cost`**: drops prose/`[lo,hi]`/`null`, executables, and metatable lookup for static,
  numeric, format-bound claims.
- **Estimate vs actual**: `cost.json` is an unverified claim; actuals come from `diff`/measurement.
  Shared format enables pre-screening and drift checks while quotas stay on actuals.

## 5. Diff across time

`diff(fmt, before, after)` -> `{format, from, to, dt, values, flags?}` (`after - before`; `ValueError`
on format mismatch or `after.t < before.t`; empty `flags` omitted):

- **Resets**: `counter` with changed `epoch` or `after < before` emits `after` (lower bound) + `reset`.
  `peak`: changed `epoch` -> `after` (`reset`); else `after` iff `after > before`, or omit (`unrebased`).
  `gauge` subtracts signed.
- **Day roll-over**: daily counters use `epoch: "day:YYYY-MM-DD"`, catching midnight even if new > old.
  Prefer monotonic `total`/`run` counters to avoid gaps.
- **Missing/`null`**: `null`/absent omits the field (`missing`), unless `"default": 0` (e.g. `cache_read`).
- **Rates**: `gauge` with `rate_of` yields `delta(counter)/dt` when `dt > 0`.

## 6. The shared lib

Keep `proto9/lib/base/aoslimit.py`. Add **`proto9/lib/base/aosres.py`** (~250 lines, stdlib, using
`aoslimit.num`/`fmt`):

1. `load_format(src) -> dict` -- validate path/dict descriptor, derive `ops`.
2. `check_snap(fmt, snap) -> dict` -- validate finite numbers and format.
3. `zero(fmt, *, t=None, epoch=None) -> dict` -- zero snapshot (`counter`/`gauge`).
4. `diff(fmt, before, after) -> dict` -- time diff (resets, epochs, missing, rates).
5. `add(fmt, a, b) -> dict` -- combine diffs/records (`+`/`max`/`last`/`min`).
6. `merge(fmt, snaps) -> dict` -- aggregate concurrent snapshots.
7. `read_cost(path, *, fmt=None, on='exec') -> dict | None` -- read `cost.json`.
8. `limit_row_why(fmt, row, *, more=()) -> str` -- validate `limits.json` row.
9. `over_limit(fmt, field, reading, bound, *, add_val=0) -> bool` -- check limit (`used|held|call`, `better`).

**Out**: policy, queues, wait/refuse/sleep, discovery, registries, ledgers, polling, RPC, pricing.

## 7. The four users

- **LLM**: `llm-usage.v1` (`calls/in/out/sec` counter/used, `running/waiting` gauge/held, `stdin` call);
  `llm stat [--who]`. Uses `limit_row_why(..., more=('model',))`, `over_limit`, `add`; callers `diff`.
- **ECA**: `eca-slot.v1` + `eca-cli.v1` (`fresh/cache_*/in/out/turns` counter, `ctx` last). Uses `diff`
  (cgroup `cpu_usec`, `--again` scope `epoch`), `merge`, `add` (replaces `ecallmusage.added`); sources
  ship `cost.json` (`est:{"running":1}`).
- **Attention**: `attention.v1` (`asks/notes/high/do/chars_used/tr_chars` counter/used, `waiting` held,
  `chars/lines/terms/figures/options` call). Uses `limit_row_why` + `over_limit` (adds finite check);
  butlers `diff` child stats and read `check` as cost.
- **Trust**: `trust.v1` (`trust` floor `better:"high"`, `decl_pass/decl_fail/ext_calls/risk_spent`
  counter/used). Reads `cost.json` statically, `merge`s chains (`min`), checks floors via `over_limit`,
  tracks drift via `diff`.

**Migration**: non-breaking; `limits.json`, `aoslimit.py`, JSONL ledgers, and `tokens`/`queue` stay;
kernels adopt `stat-format.json`, `stat`, and `aosres` incrementally.

## 8. Deliberately left out

- Discovery, inheritance, env routing, registry; policy, queueing, reservation, enforcement.
- Executable `.cost`, `aos cost` CLI, `AOS_MTPP` lookup (cost reading never runs code).
- Unit conversion / composite currency; ledgers, polling, RPC client, runtime `decl` checks.
- Executable op-plugins in v1 (five declarative kinds cover all four users; Fork 2).

## 9. Forks for the user

1. **Request word (`stat` vs `readings`)**:
   - **A (rec): `stat`** (`aos req X <domain> stat`). Matches your word and cgroups; no clash with
     `aos stat X`; aligns `attention`'s unbuilt `readings` and `limit/ways.md`.
   - **B: `readings`**. Already in `limit/ways.md` and `attention/main.md`; splits vocabulary.
   - **C: File-only (`stat.json`)**. Zero RPC; forces unread writes and per-caller files.
2. **Meta-interface (declarative JSON vs executable ops)**:
   - **A (rec): 5 declarative kinds in v1**. Fast, AI-readable, covers all 4 users; non-numeric
     algebras (sets/lattices) need a new kind or custom code later.
   - **B: Optional `"program"` (`add`/`sub`/`merge` over JSON stdin/stdout)**. Any algebra; adds
     subprocess cost, timeouts, and trust risk.
3. **Cost file (`X/cost.json` vs `X/.cost`)**:
   - **A (rec): Plain `X/cost.json`**. Matches `limits.json`/`timers.json`; static read, no metatable
     lookup; visible in `X`, folder-only.
   - **B: Hidden `X/.cost` via `AOS_MTPP`/`.aosm` (JSON only)**. Cleaner root; revives old lookup.
4. **Trust limits in `limits.json`**:
   - **A (rec): Allow `"min"` (exclusive with `"max"`) for `"better":"high"`**. Natural (`min: 0.7`),
     backward-compatible; small `aoslimit.py` change.
   - **B: Keep `"max"` only**. Zero `aoslimit.py` change; Trust limits `risk` or checks outside.
