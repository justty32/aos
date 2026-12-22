Implementation plan for the resource framework of design.md (line resource-framework-1222): five steps, each useful alone; nothing is built until the user answers U1–U3 and says go.

# Plan: resource framework

← [README](README.md)｜design [design.md](design.md)｜review [adoption.md](adoption.md)

Paths are under `proto9/`. `<home>` is the folder the user picks in U1 (recommended `spec/cost/`). Type names are dotted (U2 recommended); with the other answer only the strings change. Version 3, after fable's reviews 1 and 2 and Argon's review; what changed and why is in [adoption.md](adoption.md).

## Amendments to design.md (agreed in review, already written into design.md)

1. A label field may carry `"keep": true`: `merge_by` refuses with `invalid` unless that label is in `by` (money's `currency`).
2. A number field may carry `"decimal": N`: the lib and programs read it through its shortest decimal text (`parse_float=Decimal` or `Decimal(repr(x))`), never as a binary float, round results to N places half to even and write a JSON number; a program rounds the decimal fields it produces (`check-type` samples test it); compare uses unrounded values. Money's `amount` is a JSON number with `"decimal": 6`.
3. A program that breaks (stdout not one JSON object, exit other than 0/1/2, over the timeout) raises a separate lib error `broken` with `detail`; it is never `unsupported` or `missing`, and the lib never falls back to the declared rule. Default timeout 5 s.
4. Time converts to money with `inputs.rate` of format `cost.hourly/v1` (money per hour, with currency). What the user's hour is worth is one producer of such a rate, not part of the time type.
5. Input formats (`llm.price/v1`, `cost.hourly/v1`) are a spec page each, no `type.json`, never run.
6. On a kernel that has no `readings` today (the llm kernel, the eca-kernel), bare `readings` exits 2 and names the formats it offers; where `readings` exists (attention) the bare reply stays byte-identical.
7. Money has no declared scalar (its unit is the currency); it ships a `.scalar` program returning `unit` = `currency`.
8. A snapshot has one `epoch`. `llm.price/v1` carries `currency`; tokens' `.convert` copies it to the result.

## Ground rules

- **No behaviour change in any existing reply, ledger, `limits.json` or exit code.** From step 2 on, only new words or new arguments. A kernel judging by a converted cost is policy and is not in this plan.
- Writers are sols (one sub-step each); opus leads and reviews every diff line by line; sonnet runs tests in a `wf/tools/scratch` copy (base = HEAD, new = HEAD plus the step's files). English. Files ≤ 900 lines / 24 KB; spec pages ≤ 8 KB, readme ≤ 4 KB.
- New spec folders write checks as executable `decl/` files, Python first (writing-decl.md "Where").
- Every new spec folder goes into its parent `readme.md` Contents; `spec/spec/speccheck.py` must pass. If it rejects `type.json`, `samples.json` or dot-programs in a spec folder, fix the checker in the same step. Check that `proto9/install` copies the new lib and the spec programs with their x bit.
- Each new test harness is registered in `test/run` and `test/README.md`. Each step is one commit via `wf/tools/commit-request`; the install is redone by the window.

## Step 1: contract, hubs, lib (no user-visible behaviour)

Spec `<home>/type/`:
- `main.md`: `type.json` (`format`; `fields` with kind, unit, `keep`, `decimal`; declared `compare` and `scalar`; `inputs` per operation; `to` with per-target inputs); the kind table and label rules; the six programs' wire, exit 0/1/2, `reason`, `missing`, `from`, `to`, `detail`, the order of failures, `broken`; purity; the scalar law; `samples.json` (request → expected reply and exit, per operation).
- `stat.md`: stat, snapshot (`series`, `epoch`, `at`), continuity and diff, the reply of `readings <format>` (one snapshot per line, one per series) and of bare `readings` (amendment 6).
- `decl/check-type` (Python), `AOS_OBJ` = a type folder: `type.json` valid; present programs executable; runs `samples.json`; for every sample pair runs compare and scalar and fails if compare says `bigger` and the scalar is smaller. Within decl's 2000 ms.

Spec `<home>/claim/` (its own folder, in U1 and design §12): assessment, timing keys (`event` one level deeper), `X/cost.json` and hidden `.F.cost.json` (U3 may rename), measurers (`measure`, subject on stdin, assessment on stdout, exit 3 per base `call.md`), the match lists.

Spec `<home>/money/`: `cost.money/v1` (`amount` with `decimal: 6`, `currency` label with `keep`), declared compare on `amount`; `.scalar` (amendment 7); `.convert` (currency exchange, `inputs.currency` and `inputs.rate` required); `samples.json`; `decl/`.
Spec `<home>/time/`: `cost.time/v1` (`sec`), compare and scalar on `sec`, `to` money with `inputs.rate` (`cost.hourly/v1`); `.convert`; `samples.json`; `decl/`. Spec page `<home>/hourly.md` (amendment 5).

Lib `lib/base/aosstat.py`: pure `check`, `add`, `sub`, `merge`, `merge_by`, `diff`, `compare`, `scalar`; `ops(type_dir, timeout=5)` with the six operations plus `diff`; `part`, `match`, `limit_reading`; `claim_path(path, is_dir)` → `X/cost.json` or `dir/.F.cost.json`, no I/O. Errors: `OpError` (reason, missing, from, to, detail) and `Broken` (detail).

Spec `impl/std/limit/main.md`: the sentence of design §12. `ways.md` "A cost interface": one line pointing to `<home>/type/stat.md`.

Tests `test/misc/p-aosstat.sh` with a Python driver: every kind × operation; `null` and missing fields; labels (add/sub/merge `invalid`, compare `incomparable`); `keep`; decimals (0.1 + 0.2, rounding); continuity (epoch change, decrease, out of order, missing counter); declared rules and the scalar law; `required: false`; `ops` on fixture types (rules only, a program, broken: bad JSON, exit 7, timeout); failure order; money exchange; time → money; `part` with nested `event`; `match`; `limit_reading`; `claim_path`. Also `test/fit` over money and time (`decl/` under the real environment) and one broken fixture failing.

Verify: `proto9/test/run` base vs new (only the new harness differs); speccheck; `wf/tools/end-check`.

## Step 2: LLM tokens

- `spec/llm/costs/tokens/`: `llm.tokens/v1` with `model` (label), `calls`, `in`, `out` (counters), as in the design. The caller is the snapshot's `series`; no `from` field, no `sec` (time is its own type). Compare on `in`,`out`; scalar `in+out` tokens; `to` money needing `inputs.price`; `.convert`; `samples.json`; `decl/`.
- `spec/llm/costs/price.md`: `llm.price/v1`, price per input and output token per model, with `currency` (an input format).
- `lib/llm/kernel/llmkstat.py`: ledger row → `llm.tokens/v1` value (one row = one call; unknown tokens `null`; `t`, `preset`, `rc`, `sec` dropped), and snapshots per series from the ledger.
- The llm kernel answers `readings llm.tokens/v1` (one line per caller and model) and bare `readings` per amendment 6. Epoch: a token in a file beside the ledger, made with it; a missing token or ledger makes a new one; whatever deletes ledger rows renews it. So a restart keeps the epoch. Hand edits are not detected, and the spec says so.
- Tests `test/llm/stat.sh`: projection of real-shaped rows; convert with and without the model's price; two readings around a fake-model call diff to that call; restart keeps epoch, deleting the ledger (renewing the token) changes it. One end-to-end fixture of the design §11 walkthrough: priced, unpriced (`missing inputs.price`), unconvertible type (`no_conversion`).
- Not here: who produces a price reading (proto9 has none; llm_proxy's table is outside aos).

## Step 3: eca

- `spec/agent/eca/kernel/costs/`: `eca.scope/v1` (`cpu_usec` counter, `mem` gauge, `mem_peak` peak; the ledger's `cpu_sec` is projected ×1e6), `eca.load/v1` (`running`, `mem` gauges).
- The eca-kernel answers `readings <format>` and bare `readings` per amendment 6. `cpu_usec` reads the cgroup counter only; epoch = the cgroup's life. Booked CPU (rebased by `--again`) is not offered live; it stays in the ledger.
- Tests `test/eca/stat.sh`: two readings around a fake slot diff to its use; across `--again` the epoch and the counter go on; a recreated scope changes epoch.

## Step 4: attention

- `spec/user/attention/` (his example folder): `attention.read/v1`, what one item costs to read (`chars`, `lines`, `terms`, `figures`, `options`): declared compare only, no scalar (no single unit); `to` time needing `inputs.speed` (seconds per unit of each field, format on a page beside it). `attention.used/v1`: the persisted totals (`asks`, `notes`, `high`, `do`, `chars_used`, `tr_chars`) as counters plus `waiting` as a gauge, compare declared on all counters, no scalar, with the projection from today's flat `readings` line.
- Epoch for `attention.used/v1`: the attention spec states when its persisted totals reset (rows dropped, file recreated) and that the epoch changes then.
- `attention readings attention.used/v1`; bare `attention readings` byte-identical (tested).
- Tests in `test/misc/p-attention.sh`. Producing a speed or an hour-value reading is a new feature: ask him first, not in this step.

## Step 5: claims and measurers in use (optional)

- `X/cost.json` for a few of our own objects whose costs we know, by hand; `.F.cost.json` for one executable decl, and a test that decl still passes with it there.
- One measurer that runs a subject under a scratch kernel and returns a `run` assessment from two `readings <format>` snapshots, only if he wants it.

## Not in this plan

Kernels admitting or refusing by converted cost; a price, speed or hour-value producer; aos-C; a general typed spec layer (his, 第 756 段); spec versions and inheritance; anything in `~/aos/run`.

## Size and order

Step 1 is the bulk: about 5 spec pages, 4 small programs, `aosstat.py` (~450 lines), one harness. Steps 2, 3, 4 each depend only on step 1, in any order; step 5 needs step 1 and, for the measurer, step 2 or 3.
