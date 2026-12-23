Argon's review of the refined aos-C plan (plan.md, interfaces.md, agreed.md): prioritized findings, a-to-l audit, and readiness verdict.

# review-argon

1. **[P1] Stage 1 exams can pass without doing the job, `split.md` is missing, and `parse.md` fails a good result.**
   *Where:* `plan.md` Stage 1; `interfaces.md` §2 & Two source texts.
   *Wrong:* `aos_blueprint.py` is 89% of the 24 KB cap, so `end-check` already passes untouched; none of the listed exams (`blueprint-*.sh`, `end-check`, or the 4 guardian checks) verify that `aos_blueprint.py` shrank, so a no-op passes `split`. `split.md` (`job.md`) is absent. For `parse`, copying `parse(argv)` into `aos_blueprint_args.py` without changing `aos-blueprint` to import it passes all checks. Conversely, `parse.md` asks to update `docs/` (outside `claim.json`'s `write: ["tool/blueprint/"]` and not how `tool/blueprint/` stores docs).
   *Fix:* Add `split.md` with a frozen size bound on `aos_blueprint.py` only (e.g. `<= 70%` of cap); add a guardian check that `aos-blueprint` imports `parse` and drops its local def; change `docs/` in `parse.md` to `tool/blueprint/README.md`.

2. **[P1] `trial-1` decider contract is broken by `hold`, `--set required=money`, and missing `readings` keys.**
   *Where:* `interfaces.md` §4 & Five readings; `plan.md` Left open; `trial-1` contract.
   *Wrong:* `interfaces.md` claims `trial-1` is reused unchanged, but `plan.md` says `--set required=money` "turns the run into `hold`": `hold` is not a valid `trial-1` answer (`result` accepts only `yes`/`no`; `winner` only `new`/`old`/`ask`; returning `hold` triggers exit 3 failure). Also `interfaces.md` omits the Bin 1 key names `one-job` puts into `trial-1`'s `readings` object for the 5 aos-C readings, so `shipped` and `cheapest` have no agreed schema.
   *Fix:* Define the flat `readings` key names in `interfaces.md` §4 (Bin 1), and have `--set required=money` answer `no` (`result`) or `old`/`ask` (`winner`) with `why`, keeping `hold` strictly for decider failure.

3. **[P1] Stage 1 control is unfair/underspecified, and the 5-run stop rule contradicts itself.**
   *Where:* `plan.md` Stage 1; `agreed.md` #6.
   *Wrong:* Running deterministic `move_defs` with one human-chosen cut 5 times on one file is 1 trial, not 5. Unless the human's time to read `aos_blueprint.py` and pick the cut is logged into the control's `review`/`time`, the agent can almost never beat it on `time`, `money` (`null` vs `0`), or `review`. Also, stopping on "behind on correctness" after 5 runs contradicts "a near tie counts as not shown": `4/5` (38-96%) vs `5/5` (57-100%) is a near tie.
   *Fix:* Record human read-and-cut time on the control; run control once (marked deterministic); rewrite the stop rule for `n=5` (e.g. stop if agent scores `<= 3/5`, or `4-5/5` while beating control on neither total human time nor `clean`).

4. **[P1] Stage 1 omits installing the patched candidate into the scratch home before running tests.**
   *Where:* `plan.md` Stage 1.
   *Wrong:* `blueprint-cli.sh` and `blueprint-link.sh` run against an installed home. Copying files into a scratch repo without overlaying/installing the candidate into scratch `$AOS_HOME` tests the unmodified code and passes broken patches.
   *Fix:* Specify installing/overlaying the candidate into scratch `$AOS_HOME` before running exams, with one deliberate-break canary check before the first run.

5. **[P1] Stage 2 `team.md` fails §1 determinability and exact-shape comparison, and leaves task wiring untested.**
   *Where:* `plan.md` Stage 2; `interfaces.md` §1, §5, `team.md`, `./tree show`.
   *Wrong:* `team.md` gives no `target`, `cwd`, `env`, or `ext`, so a translator following §1 must refuse, or guess and fail exact shape comparison against the hand-written control. The exam checks shape + `decl-check` only, leaving `lead writes to it once` untested (`aos-blueprint read` drops `mail`, `src()` recipes, and comments out `kernel add` procs). Contradictions: `plan.md` says `+ team/dana` while `team.md` names the kernel `notes`; `./tree show` shows `7 calls, 55k tokens` though `plan.md` never says whether Stage 2 actually runs `clerk`.
   *Fix:* Provide a small names/defaults map beside `team.md` (mapping "cheap text agent" to `src/fsm-text`); state that `./tree back` diffs live `kernel ls -j` against `calls.jsonl` origins to report `+ notes/dana`; state explicitly whether Stage 2 runs `lead -> clerk` once or checks structure only.

6. **[P2] Policy stated as format in §1, and `Left open` table misses flags, `status` display, and language alignment.**
   *Where:* `interfaces.md` §1 & State in text; `plan.md` Left open; `trial-1`.
   *Wrong:* §1's `(the caller may only tighten this)` conflates child-vs-parent enforcement (Bin 1) with a human caller overriding a text's default cap (Bin 2). In `plan.md`'s table, `Caps` and `Prices` have no flags, `status` view and reverse text format share one `--view` flag, and `interfaces.md`'s `status` sample omits `--view`, `required`, `thresholds`, and post-run `caps` even though `status`/`first line` is listed as "Where seen". `plan.md` defaults `status` to English while `trial-1` defaults `language` to `zh`.
   *Fix:* Apply "only tighten" only to child claims; add `--cap`, `--prices`, and separate `--read-format`; show non-default settings and view/language on `status`'s header; align default language with `trial-1` (or explain the split).

7. **[P2] `move_defs` has no contract and `src/fsm-text` lacks a targeted edit tool for shared module state.**
   *Where:* `plan.md` Stage 1; `agreed.md` Corrected.
   *Wrong:* `move_defs(source, target, names)` does not specify whether it rewrites imports, adds re-exports, or detects module-global `_vars` rebound by `load()`. Because `src/fsm-text` only has whole-file `write_file` and no shell, fixing `_vars` forces rewriting ~20 KB verbatim.
   *Fix:* Specify `move_defs`'s contract (move defs, fix imports/re-exports, flag module-global rebinds) and add a small line-edit tool for `fsm-text`.

8. **[P2] Morning call (`770-771`) pre-call cost check and user-as-function are silently absent.**
   *Where:* `plan.md`; `pack.md` §1 (`770-771`).
   *Wrong:* `770-771` highlight checking cost *before* launching a call and wrapping the *user* as a callable function; `plan.md` defers pre-call cost checks until Stage 5 (`if` only) and uses a static `review.md` file instead of calling `me`/attention.
   *Fix:* Name both explicitly in `plan.md` ("Not now" or Stage 4) so the gap is visible rather than silent.

9. **[P2] Unexplained jargon, missing paths, and cross-file mismatches.**
   *Where:* `plan.md` intro & Stage 1; `interfaces.md` §2-3; `agreed.md`.
   *Wrong:* `"through the heavy gate"` is undefined for a tired reader; Duet's `measure.py` (`code.coupling`) and CSV's `call_agent`/`tree.py` have no paths (`measure.py` is unrun and CSV's cap trick is changing per `agreed.md`); `interfaces.md` uses `"aos-spec/base/cmd"` instead of `proto9/spec/base/cmd`, mixes `model_calls` (§2) with `calls` (§3), and fixes 5 interfaces while `agreed.md` says "two files fixed"; `parse.md` names `aos_blueprint_args` without marking it as a requested external import name (`agreed.md` #4).
   *Fix:* Replace `"heavy gate"` with plain words; add exact paths (make `measure.py` optional in Stage 1); align `proto9/spec/...`, `model_calls`, and "two files / five interfaces"; clarify `aos_blueprint_args` as requested API or drop the filename.

10. **[P3] Stage 3 old-commit replay fragility and Stage 4 `trust` keeper key mismatch.**
    *Where:* `plan.md` Stages 3-4; `trial-1` trust keeper.
    *Wrong:* Pre-split commits from `kernel/`/`eca/` may not run cleanly against current tests/guardian; in Stage 4, `trial-1`'s `trust` keeper refuses any key absent from `policy.json` (`first, task, model, tools, source`), so adding a child agent needs a priced key.
    *Fix:* Pre-filter Stage 3 commits to self-contained test suites; add a `children` price key to Stage 4's `policy.json`.

## User's words a to l

| | Status | Where / gap |
|---|---|---|
| a | answered | `plan.md` whole |
| b | partly | `768-778`: growth/templates/deferred GDB+panel covered; `770-771` pre-call check & user-as-function missing (#8) |
| c | answered | `plan.md` Stages 1 & 3 (`tool/blueprint`, past 29 splits) |
| d | answered | `plan.md` Stages 1, 3, 4 (1 agent -> measured growth behind `claim.json`) |
| e | answered | `interfaces.md` Five readings (`review`, `money`/`null`, `time`) |
| f | answered | `interfaces.md` Five readings (`end-check`, cap %, cycles, coupling, reader) |
| g | answered | `interfaces.md` Five readings (runs + Wilson range, untouched exam); Stage 1 exam gaps (#1) |
| h | answered | `interfaces.md` `cat run/status` before/during/after |
| i | answered | `plan.md` Stage 2 `./tree show` & `interfaces.md` (fix `notes/dana` & run ambiguity #5) |
| j | answered | `plan.md` Stage 2 `./tree back`, `interfaces.md` §5, Stage 4 compiler tree |
| k | answered | `plan.md` Stage 2 three-form prose check, `interfaces.md` §1 |
| l | partly | `interfaces.md` spine is interface-first, but lacks `readings` keys (#2), `move_defs` contract (#7), and `split.md` (#1) |

Not ready: fix P1 findings 1-5 first (doc edits only), then present to the user and start Stage 1.
