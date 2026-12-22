Argon's R1 draft for resource-framework-1222: cost types as specs, hubs, purity, bare-exec claims.

# Resource Framework 1222 (Argon, R1)

## 1. Summary

Yesterday's formats and resource objects unify into **cost types as spec folders** (`spec/cost/money/`,
`spec/llm/costs/tokens/`, `spec/user/attention/`): prose, `decl/`, optional `format.json`, and pure ops
(`.add`/`.sub`/`.merge`/`.compare`/`.scalar`/`.convert`) with explicit `ctx`. Hubs (**money**, **time**)
allow optional cross-unit comparison without N(N+1)/2 converters or auto-search; bare executables
(including `decl`) use dot-sidecars. Still no policy, discovery, enforcement, or registry.

## 2. Cost type as a spec

A cost-type folder holds prose (`readme.md`/`main.md`), `decl/`, optional `format.json` (fields, kinds,
units, ops/inputs), and optional op programs (`.add`/`.sub`/`.merge`/`.compare`/`.scalar`/`.convert`).
Missing op = unsupported. Pure, no args, JSON stdin, one JSON line stdout:

| Op | Stdin JSON | Exit `0` stdout |
|---|---|---|
| `.add` | `{"a":s,"b":s,"ctx":{}}` | `stat` (consecutive) |
| `.sub` | `{"earlier":s,"later":s,"ctx":{}}` | `stat` (diff) |
| `.merge` | `{"items":[s,...],"by":[...],"ctx":{}}` | `[stat,...]` |
| `.compare` | `{"a":s,"b":s,"ctx":{}}` | `{"cmp":-1|0|1}` (`<`,`=`,`>`) |
| `.scalar` | `{"value":s,"ctx":{}}` | `{"number":n,"unit":"<u>"}` |
| `.convert` | `{"value":s,"to":"<fmt>","ctx":{}}` | `stat` (format `to`) |

Exit (`base/call.md`): `0` ok; `1` cannot answer -> `{"error":"incomparable"|"missing_input"|`
`"no_conversion"|"unsupported","missing"?:[...],"detail":"..."}`; `2` bad input. `scalar` always names
`unit`; cross-format merge converts to a hub then runs hub `.add`/`.merge`. Kernels may bind faster
Python/C++ modules with the same contract. Example (`spec/llm/costs/tokens/format.json` + `.convert`):

```json
{"format":"llm.tokens/1","fields":{"from":{"kind":"label"},"model":{"kind":"label"},
  "calls":{"kind":"counter","unit":"call"},"in":{"kind":"counter","unit":"token"},
  "out":{"kind":"counter","unit":"token"},"sec":{"kind":"counter","unit":"sec"}},
 "ops":{"convert":{"targets":["cost.money/1"],"inputs":{"prices":{"required":true}}},"scalar":null}}
```

## 3. Relation to yesterday's formats

- **Kind table**: kept as a **declarative shorthand** in `aosstat.py`. `format.json` gives in-process
  `add`/`sub`/`merge` (plus single-field `compare`/`scalar`) with zero code; `.op` executables in the
  spec folder override/extend it (e.g. `llm.tokens/1` ships only `.convert`).
- **Resource object**: unified with **cost type**. Yesterday's format folder carrying `.add`/`.sub` *is*
  a cost-type spec; opaque value folders travel as `{"format":"...","object":"/path"}` for type ops.

## 4. Hubs and conversion

- **Hubs**: `spec/cost/money/` (`cost.money/1`: `amount`, `currency` label) and `spec/cost/time/` (`sec`).
  Domain types convert to a hub (O(N) converters); `time` converts to `money` via `ctx.usd_per_sec`.
- **Open rates**: never hardcoded -- passed in `ctx` as readings (price table, `attention`'s time-value,
  or caller's converter). Anyone who disagrees brings their own.
- **X vs limit Y**: convert X -> Y (or both -> hub) via explicit **1-hop** `.convert` (no search; chain
  `attention->time->money` explicitly), then run Y's `.compare`. Missing -> exit `1` `no_conversion`.
- **Recording**: ledgers keep raw units; convert at compare time and log raw stat, hub, `ctx`, result.

## 5. Purity and inputs

- Ops are pure over `(operands, ctx)` -- no hidden clock, network, or file reads. Varying state (urgency,
  time, quota, live rates) is read by the caller and passed in `ctx`.
- `format.json` `ops.<op>.inputs` names required/optional `ctx` keys (with defaults, e.g. `urgency:1`).
- Missing required input -> exit `1`, `{"error":"missing_input","missing":[...],"detail":"..."}`.

## 6. Claims on executables

Fork A covered folders (`X/cost.json`), leaving bare executables (including `decl` scripts) out. Inside
`Y/decl/`, `check.py.cost.json` or a folder `check/` breaks `spec/base/decl.md` (which recurses folders,
parses every `.json` as a decl, and skips dot names).
- **Rule**: folder `X` -> `X/cost.json`; bare file `<dir>/<name>` -> `<dir>/.<name>.cost.json` (e.g.
  `decl/.check.py.cost.json`, `Y/.decl.cost.json`). Same assessment JSON, static read, skipped by `decl/`.

## 7. The aos-C walkthrough

For `if agent-alice-def.cost<be_money>() > 100 USD then ...`:
1. Read `agent-alice-def/cost.json` statically; `part(a,"overall",...)` -> stat `s` (e.g. `llm.tokens/1`).
2. Run `ops(tokens_spec).convert(s,"cost.money/1",ctx={"prices":...})` (`spec/llm/costs/tokens/.convert`).
   - No money converter: exit `1` `{"error":"no_conversion","from":"custom.foo/1","to":"cost.money/1",`
     `"detail":"..."}` -> AI reports missing conversion (or `missing_input` if `ctx.prices` lacks model).
3. Build `lit = {"format":"cost.money/1","value":{"amount":100,"currency":"USD"}}`; run
   `ops(money_spec).compare(alice_usd, lit, ctx={})` -> exit `0` `{"cmp":-1|0|1}`; branch on `cmp > 0`.

## 8. Spec format minimum

Minimum typed layer under `proto9/spec/spec/typed/` (general across aos, not kernel-only):
- `format.json` (fields with kinds or JSON Schema, units, `ops` with `targets`, `scalar` unit, `inputs`)
  plus a `decl/` check that declared `.op` executables exist and obey exit `0/1/2` JSON contracts.
- `/1` format names (`llm.tokens/1`, `cost.money/1`) suffice now; breaking changes use `/2`; spec
  inheritance (`v1.1`, `v1.2-yy`) stays deferred.

## 9. Changes to yesterday's design and forks A-D

- **Sections**: S1 **change** (cost types + hubs); S2 **change** (spec folder + 6 pure ops + `ctx`);
  S3 **keep** (+ `"object"` ref); S4-S6 **keep** (+ bare-file sidecar in S5); S7 **keep** (+ explicit hub
  conversion); S8 **change** (`ops` adds `compare`/`scalar`/`convert` + `ctx` + native hook); S9 **change**
  (hubs + token/attention converters); S10 **change** (allow optional hubs; keep *mandatory* currency,
  hardcoded rates, and auto-search left out).
- **Forks A-D**: **A update** (keep filename choice, add bare-exec sidecar for `decl`); **B drop** (para
  755 puts ops in the type spec); **C keep** (`readings` vs `stat`); **D keep** (opaque values carry
  `{"format":...,"object":"/path"}` while type specs own ops).

## 10. limits.json and migration

- **Stays**: `aoslimit.py`, `limits.json`, exit 5, and raw ledgers unchanged; hub limits convert at judge
  time with explicit `ctx` rates.
- **`limit/main.md` sentence becomes**: "Each cost keeps its own unit in ledgers and raw readings. Do not
  combine units implicitly; to compare or sum across units, convert explicitly via a declared cost type
  and its inputs (e.g. to money or time), recording raw readings and inputs used."
- **Standalone steps**: (1) `aosstat.py` 6-op contract + `spec/cost/{money,time}/`; (2) `spec/llm/costs/tokens/`
  + money converter (network spend + aos-C); (3) `spec/user/attention/` + rate/urgency converter; (4)
  `readings`, `cost.json`/sidecars on `decl`, optional typed-spec check.

## 11. Forks for the user

1. **Claim file & sidecar**: **A (rec)** `X/cost.json` + `.<name>.cost.json` (safe in `decl/`); **B**
   `X/exec.json` + `.<name>.exec.json` (fits `needs`/`traits`, sounds like launch config); **C** folders
   only, bare files in parent/external assessment (no dot-sidecars, does not move with file).
2. **Compare op**: **A (rec)** `.compare` -> `{"cmp":-1|0|1}` (exit `0`) or `incomparable`/`missing_input`
   (exit `1`) (C `strcmp`; one call handles all orderings); **B** `.bigger` (para 755, exit `0/1/4`; needs
   a second call to tell `<` from `==`).
3. **Conversion hops**: **A (rec)** explicit 1-hop `.convert` only; callers chain `attention->time->money`
   (no registry, no path ambiguity); **B** lib tries 1-hop then 2-hop via caller-passed hubs (less
   boilerplate, needs tie-breaking and multi-hop `ctx`).
4. **Request word**: **A (rec)** `readings` (in `limit/ways.md` and `attention/main.md`, distinct from
   base `stat`); **B** `stat` (your word; reads like `aos stat X`).
