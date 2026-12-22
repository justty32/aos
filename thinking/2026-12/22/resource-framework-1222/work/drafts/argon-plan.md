Argon's review of plan.md (resource-framework-1222): seven errors/gaps and five proposals.

# Plan review: resource-framework-1222 (Argon)

## (A) Review

A1. **Step 3 (`plan.md:48,50`) wrongly assumes bare `readings` exists on `llm`/`eca-kernel`.** Per
    `facts-proto9.md:10,44`, only `attention` ships `readings` today; "bare reply byte-identical" fails
    in Step 3. *Fix*: define bare `readings` on `llm`/`eca-kernel` (exit 2 or flat totals), and test
    byte-identical bare `readings` on `attention` in Step 4.
A2. **Step 4 (`plan.md:54,56`) conflates per-item `attention.read/1` with persisted totals.**
    `chars`/`lines`/`terms`/`figures`/`options` are per-item scores (`facts-proto9.md:23`), whereas
    persisted readings are `asks`/`notes`/`high`/`do`/`chars_used`/`tr_chars` + `waiting` (:10).
    *Fix*: split `attention.read/1` (per-item/convert) from `attention.used/1` for live `readings`.
A3. **Step 1 (`plan.md:19,22,33`) breaks `cost.money/1` decimal math and non-droppable `currency`.**
    Shipping only `.convert` leaves `money` `add`/`sub`/`merge`/`compare` on binary floats
    (`0.1+0.2!=0.3`, violating `design.md:89`); and `plan.md:19` defines no `type.json` key marking
    `currency` non-droppable for `merge_by`. *Fix*: add a `type.json` label flag (e.g. `"keep":true`)
    and exact `Decimal` ops for `money/` (programs or `Decimal` parsing in `aosstat.py`).
A4. **Step 1 (`plan.md:20,22,35`) skips `speccheck.py`, `readme.md` `Contents`, and `install` checks.**
    `speccheck.py` checks names/`Contents` (`facts-spec.md:11`); `.convert`, `type.json`, `samples.json`
    in `spec/` may fail it or be skipped by `proto9/install` (along with `aosstat.py`). *Fix*: check
    and update `speccheck.py`, parent `readme.md` tables, and `proto9/install` in Step 1.
A5. **Unit and schema drifts in Steps 2-3 (`plan.md:39,47`).** Step 3 leaves `eca.scope/1` undecided
    ("`cpu_usec` or `cpu_sec`"), risking a 1e6x mismatch (`design.md:115,176` uses `cpu_usec`). Step 2
    adds `from`/`sec` to `llm.tokens/1` (absent in `design.md:22`) without noting `from` is optional in
    `.convert` after `merge_by`. *Fix*: lock `eca.scope/1` to `cpu_usec`; clarify `from` optional.
A6. **Step 1 (`plan.md:28,33`) leaves `ops()` exec errors, default timeout, and key tests open.**
    One exception for protocol `reason`s (exit 1/2) leaves bad JSON, exit 7, and timeouts ambiguous;
    no default `timeout` is set. Line 33 omits tests for `part` (nested `event`), `match`, `limit_reading`,
    `required:false`, unequal-label `incomparable`, and `.F.cost.json` inside `decl/`. *Fix*: split
    `OpError` vs `ExecError`, pick a default timeout (e.g. 5s), and add those tests.
A7. **Missing test registrations and Step 4 tests (`plan.md:33,42,50,56`).** Step 1 omits `test/run`
    and `test/README.md`; Steps 2-4 omit test paths (Step 4 lists none). *Fix*: name each harness and
    its `test/run`/`README.md` registration.

## (B) Proposals

B1. **Move `cost.time/1 -> cost.money/1` into Step 1 with a generic rate type.** Avoids patching
    `<home>/time/` in Step 4 and avoids coupling `cost.time/1` to `user.hour/1` (reusable for compute).
B2. **Add an end-to-end `aos-C` walkthrough test in Step 2.** Fixture test of `alice.cost<be_money>()`
    `> 100 USD` (with price, missing price, and unconvertible type) proves the full stack early.
B3. **Add pure `claim_path(path, is_dir)` to `aosstat.py`.** Centralizes `X/cost.json` vs `.F.cost.json`
    with zero I/O so kernels, measurers, and `decl` tools do not reimplement it differently.
B4. **Run `proto9/test/fit` on new cost-type `decl/` folders in Steps 1-4.** Exercises `decl/check-type`
    under real `AOS_OBJ`/`AOS_SPEC`/`AOS_DECL_CHECKER` env and the 2000 ms timeout.
B5. **Test ledger deletion (`llm` `epoch`) and `--again` (`eca` `series`) in Step 3.** Line 50 only
    tests restart; these are the two main continuity traps guarded by `design.md:80-84`.
