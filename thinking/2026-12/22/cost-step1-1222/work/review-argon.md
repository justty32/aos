Independent bug review of resource-framework step 1 (`proto9/spec/cost/`, `proto9/lib/base/aos_stat.py`, `proto9/test/misc/p-cost.sh`) by argon.

# Step 1 Review (argon)

Unqualified functions are in `proto9/lib/base/aos_stat.py`; paths are under `proto9/spec/cost/` unless noted.

## (A) Review

### Wrong results

1. `diff()` L353-363: fabricates `null` for counters absent on both snapshots.
   `.get(name)` merges absent and `None` into `holes`, overriding `sub` so omitted counters become `null` (`claim/readme.md:33`) instead of absent (`type/main.md:68`).
   Input: `llm.tokens/v1` snapshots omitting `out` (`{"in":10}`, `{"in":15}`): `sub` gives `{"in":5}`, `diff` gives `{"in":5,"out":None}`.
   Fix: Use `_ABSENT`; `continue` when both are `_ABSENT`.

2. `diff()` L345-350: returns `None` on malformed snapshots with missing/differing `format`.
   `earlier.get('format') != later.get('format')` returns `None` before checking either operand.
   Input: `diff(t, {}, valid_snap)` or `diff(t, valid_snap, {"format":"cost.money/v1","value":"bad"})` returns `None`.
   Fix: Validate snapshot shape (dict, `_format`, dict `value`, str `series`/`epoch`, valid `at`) on both and `check()` when format matches first.

3. `_AT` / `diff()` L17, L349: accepts impossible UTC timestamps.
   `_AT` checks digit counts only, not calendar/clock bounds.
   Input: `diff(t, snapshot("2026-02-31T25:61:61Z",{"count":1}), snapshot("2026-99-99T99:99:99Z",{"count":2}))` succeeds.
   Fix: Validate month/day (leap years) and `00..23`/`00..59`/`00..59` after `_AT.fullmatch`.

### Crashes or uncaught exceptions

4. `money/.convert` L31-33,73-76 & `time/.convert` L32-34,76-79: uncaught `ValueError` and huge allocations on large exponents.
   `parse_float=Decimal` accepts exponents up to `MAX_EMAX` (`9.99e17`). `ctx.prec = max(digits, a.adjusted()+b.adjusted()+PLACES+3)` exceeds `MAX_PREC`,
   raising `ValueError` (even on `0`) past `except DecimalException:`; `1e900000` sets `prec=900009` (~900 KB out or `divmod` timeout).
   Input: `money/.convert` `amount:1e999999999999999999, rate:1` (or `amount:0`); `time/.convert` `sec:1e999999999999999999` or `1e900000`.
   Fix: Return `0.000000` for `0` operands, cap `a.adjusted()+b.adjusted()` (e.g. `<=308`) before `ctx.prec`, catch `(DecimalException, ValueError)`.

### Wrong exit codes or replies

5. `Bound._call()` L436-437 & `OpError.reply()` L37-41: non-string `to` gives `no_conversion`; `to=""` is dropped.
   Non-string `target` gives exit-1 `no_conversion` with non-string `to` (vs `.convert` exit-2, `_refuse:368`); `reply()` drops `to=""` (`type/main-detail.md:13`).
   Input: `bound.convert(a, 123)` -> exit-1 `no_conversion` (`to=123`); `bound.convert(a, "")` omits `"to"`.
   Fix: Raise `invalid` if `not isinstance(target, str)`; keep `frm`/`to`/`detail` in `reply()` when `is not None`.

6. `run_sample()` L509-528 & `_check_inputs()` L266: explicit `"inputs": null` becomes `{}`.
   `**request` turns `"inputs": null` into `inputs=None` (`{}`); `type/main.md:90` and `.scalar`/`.convert` return exit-2 `invalid`.
   Input: `money` scalar sample with `"inputs": null` expecting exit 2 gets exit 0.
   Fix: Map explicit `"inputs": null` in `run_sample()` to an invalid sentinel; omitted `inputs` stays `{}`.

7. `_program_reply()` L387-394: cross-type `.convert` skips flat-value check.
   When `reply['format'] != t['format']`, only `isinstance(reply['value'], dict)` runs, allowing bools/lists/dicts instead of `Broken` (`type/stat.md:9`).
   Input: `time/.convert` exiting 0 with `{"format":"cost.money/v1","value":{"amount":true,"bad":[1,2]}}` passes.
   Fix: Require each value in `reply['value']` to be `None`, `str`, or `_number(v)` when formats differ, else `Broken`.

### Rounding and decimal errors

8. `_arithmetic()` L188 & `_read_float()` L120-124: binary `float` truncates `decimal` fields past 15 digits.
   `type/main.md:18` and `check_type` L95 allow `decimal` 0..18, and `design.md:43`/`plan.md:12` forbid binary floats; per `build-sheet.md:47`, both cast to `float`.
   Input: `decimal: 18` `add(1, 1e-18)` -> `1.0`; `money.convert` `10000000000000001` x `1` prints `10000000000000001.000000`, rounded by `_read_float` to `1e+16`.
   Fix: Resolve `build-sheet.md:47`: carry `Decimal` (`int` for `decimal` 0), or note the binary64 limit in `type/main.md` and `design.md`.

### Failure-order mistakes

9. `Bound._call()` L431-452 & `_check_items()` L219-223: empty `merge` checks inputs before rejecting `[]`.
   Empty `items` fails in `_combine()` (step 5) after `_check_inputs()` (step 4), reversing `type/main-detail.md:19-25` and `build-sheet.md:52-59`.
   Input: Type with `inputs.merge.k.required=True`, no `.merge`; `bound.merge([])` raises exit-1 `missing` instead of exit-2 `invalid`.
   Fix: Reject `not operands[0]` at step 1 in `Bound._call()` for `merge` (`merge_by(t, [], by)` still returns `[]`).

### Contradictions (spec, code, build sheet, design)

10. `diff()`/`Bound.diff()` L362,478-480 vs `type/main.md:90` & `type/stat.md:9,25`: snapshots sent to `.sub`.
    Spec defines `.sub` operands as stats (`{"format","value"}`); `diff()` passes full snapshots (`series`, `epoch`, `at`) to `.sub`.
    Input: `.sub` checking `set(req['earlier']) == {'format', 'value'}` fails `bound.diff(earlier, later)` with exit-2 `invalid`.
    Fix: Strip to `{'format': s['format'], 'value': s['value']}` before calling `sub`/`sub_fn` at L362.

11. `type/stat.md:25` (`build-sheet.md:78`) vs `type/main.md:68`: counter absent on both snapshots.
    `main.md:68` keeps all-absent fields absent; `stat.md:25` says both "use the type's `sub`" and "absent on either side gives `null`" (Input: #1).
    Fix: Reword `stat.md:25`: null on either side or absent on one side gives null; absent on both stays absent. (See #8 for `float` vs `design.md:43`.)

### Robustness problems in running programs

12. `_run()` L404-409: timeout leaks process groups and blocks past `timeout`.
    `subprocess.run(..., capture_output=True, timeout=...)` kills only the direct child, then runs untimed `communicate()`; pipe-holding grandchildren block `_run()`.
    Input: `.compare` `#!/bin/sh\nsleep 30\n` with `timeout=0.5` blocks 30 s instead of `Broken` at 0.5 s.
    Fix: `Popen(..., start_new_session=True)`; on `TimeoutExpired`, `os.killpg(proc.pid, signal.SIGKILL)`, close pipes, `proc.wait()`, raise `Broken`.

13. `check-money` & `check-time` (`money|time/decl/`) L12-13,52-62: group leak, empty `AOS_DECL_CHECKER`, tight 2000 ms cap.
    `_contract_passes()` lacks `start_new_session`/`killpg` on `timeout=1.5`; `SAMPLE_TIMEOUT=1` + `CONTRACT_TIMEOUT=1.5` can overrun `decl.md:131`'s 2000 ms cap
    (healthy `check-money` spawns 14 Python procs); `checker is None` fails on `AOS_DECL_CHECKER=""`.
    Input: `money` with `.convert` sleeping 3 s hits outer `timeout 2000ms` instead of exit 1; `AOS_DECL_CHECKER=""` fails with `OSError`.
    Fix: `Popen(..., start_new_session=True)` + `killpg`, one shared ~1.8 s monotonic deadline, `if not checker:`.

14. `check-type` L72, `check-money`/`check-time` L35 (`type|money|time/decl/`): `samples.json` allows float overflow (and constants in money/time).
    `check-type` omits `parse_float` overflow check (`1e400` -> `inf`); `check-money`/`check-time` use bare `json.load`.
    Input: `samples.json` with `1e400` in an expected-invalid sample passes `check-type`.
    Fix: Use `aos_stat`'s strict JSON reader (`parse_float` + `parse_constant`) for `samples.json`.

## (B) Proposals

1. Pass `run_sample`'s `compare` order to `scalar_law(bound, sample, order=None)` so `check-type` runs `.compare` once per sample, easing `check-money`'s 2000 ms cap.
2. Extend `proto9/test/fit/fitlib.sh:49-50` to discover executable-only `decl/` specs (`tree-cost.sh`/`kinds-cost.tsv`) so `fit.sh` covers `cost/*` (`plan.md:44`).
3. Add `proto9/test/misc/p-cost.sh` tests for `Bound.diff` + strict `.sub`, all-absent `diff` counter, `Bound.merge([])` + required inputs,
   `Bound.convert(a,123)`/`""`, sleeping grandchild timeout, and `1e999999999999999999`/`1e900000` on `.convert`.
