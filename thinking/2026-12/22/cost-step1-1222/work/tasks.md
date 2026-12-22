Writer tasks for line cost-step1-1222 (resource framework step 1), one section per sol.

# Tasks

Every writer: read `work/build-sheet.md` and `work/build-sheet-api.md` whole first (one sheet in two files; it was one file when the tasks went out); it wins over plan.md and design.md where they differ. Then the sources your section names. Write only your section's files (write_file: new, or replace after reading the file; change only the lines named). You cannot run code: re-read your files once against the sheet. When done, answer with the list of files written and anything in the sheet you found contradictory or could not follow.

## T1 (sol): the type contract pages

Files: `proto9/spec/cost/type/readme.md`, `main.md`, `stat.md`, and `main-detail.md` only if main.md would pass 8 KB.
Read: `proto9/spec/spec/main.md`, `structure.md`, `writing.md` (rules for spec pages); design.md §2–§6 and §12; plan.md "Step 1" (the list under `<home>/type/`); example page `proto9/spec/impl/std/limit/main.md`.
- readme.md: one-sentence first line; `# type: cost types`; `← [cost](../readme.md)`; intro (a cost type is a spec folder: readme, type.json, optional programs, samples.json, decl/); `## Contents` rows for main.md, stat.md (branch), main-detail.md if any, and `decl/`; a line "Runnable files: `decl/check-type` ..." saying it takes a type folder as X and that our implementation's check uses `proto9/lib/base/aos_stat.py` found by walking up.
- main.md: the rules, each a heading: the type folder; type.json (keys, input decl); kinds (the table); labels; null and absent; decimal; declared compare; declared scalar and the scalar law; programs and the wire (request and reply per program); exit codes and reasons (`missing`, `unsupported`, `no_conversion`, `invalid`, and a broken program); failure order; inputs and purity; conversion (one hop under `to`, named by the caller, hubs are ordinary types, raw units kept, never added across two types of the same spend); samples.json. Use one short JSON example of type.json (the `llm.tokens/v1` one from design §2 is fine, said to be an example).
- stat.md: stat, snapshot (`series`, `epoch`, `at`), diff and continuity (design §4), `readings <format>` (one snapshot per line, one line per series), bare `readings` (keeps today's line where one exists, else exit 2 naming the formats offered), the merge of several stats by labels (`merge_by`, `keep`).
- Spec words only: no lib names in rules (except the runnable line), no dates or history.

## T2 (sol2): cost entry, claim, hourly, and the small edits

Files: `proto9/spec/cost/readme.md`, `proto9/spec/cost/hourly.md`, `proto9/spec/cost/claim/readme.md` (+ `claim/main.md` if over 4 KB), and the edits: `proto9/spec/readme.md` (one Contents row for `cost/` between proc and llm, and add `cost` to the order sentence in "How to read" and to the first line), `proto9/spec/impl/std/limit/main.md` (line 13 only, text in the sheet), `proto9/spec/impl/std/limit/ways.md` (one bullet, text in the sheet), `proto9/lib/README.md` (add `aos_stat` to the base/ row, a few words).
Read: `proto9/spec/spec/structure.md`, `writing.md`; design.md §5 (hubs), §7, §8, §9, §12; build-sheet "time" for hourly.
- cost/readme.md: intro (cost types, stats, assessments; three questions usable alone; nothing here is policy, discovery, enforcement or a registry); `## Why` (2–3 sentences, present tense); `## Contents`: `type/`, `claim/`, `money/`, `hourly.md`, `time/` (one sentence each).
- hourly.md: the input format `cost.hourly/v1`, its value shape, that an input format has no type.json and is never run, that producers are separate and proto9 has none today.
- claim: assessment object (with the design §7 JSON example), `source.method`, `needs`, `traits`, the five timing keys, null vs absent, self-claim `X/cost.json` and hidden `.F.cost.json` (decl skips dot names), read without running and no upward search, others' assessments, measurers (`measure`, subject on stdin, assessment on stdout, exit codes as aos-spec/base call, 3 = accepted not finished), the match (interfaces `{"format","via"}`, both sides handed to the caller, empty is valid, stacked kernels do not add readings).

## T3 (sol3): the lib

File: `proto9/lib/base/aos_stat.py`.
Read: the sheet (its API block is the contract); `proto9/spec/impl/main.md`, `impl/py/main.md`; `lib/base/aos_limit.py` for style only.
- Implement exactly the sheet's API, rules and failure order. Programs run with `subprocess.run([path], input=..., capture_output=True, cwd=type_dir, timeout=timeout)`; timeout, non-executable file, stdout not one JSON object, exit not 0/1/2, or a reason not allowed for its exit → `Broken(detail)`.
- Under 600 lines; constants on top; docstrings (inputs, return, failures); no printing, no sys.exit.

## T4 (sol4): money and time folders

Files: `proto9/spec/cost/money/readme.md`, `type.json`, `.scalar`, `.convert`, `samples.json`, `decl/check-money`; `proto9/spec/cost/time/readme.md`, `type.json`, `.convert`, `samples.json`, `decl/check-time`.
Read: build-sheet sections money, time, decl checks, Shapes; design §5; `proto9/spec/spec/structure.md` (readme rules), `writing-decl.md`.
- Programs: Python 3 stdlib, shebang then a one-sentence `#` line, no lib import, Decimal per the sheet, named exit codes.
- readme.md per folder: the whole small spec (≤ 4 KB): unit, fields, convert inputs, rounding, the scalar; `## Contents` listing every file.
- samples.json: money at least: add 0.1+0.2 USD = 0.3; add USD+EUR → exit 2 invalid; sub; merge of three; compare smaller; compare USD vs EUR incomparable; compare with null amount → exit 1 missing; scalar; convert USD→EUR with rate 0.9; convert without rate → exit 1 missing `inputs.rate`; convert to `cost.time/v1` → exit 1 no_conversion. time: add, sub, compare, scalar, convert 5400 s at 30 USD/h = 45 USD, convert without rate → missing, convert with a bad rate format → exit 2 invalid.
- Mark the programs and decl checks executable: you cannot chmod, so list them in your answer and the lead will set the bit.

## T5 (sol5): check-type

File: `proto9/spec/cost/type/decl/check-type`.
Read: build-sheet "decl checks", "Shapes" (samples.json) and the lib API; `proto9/spec/spec/writing-decl.md`; `proto9/spec/base/decl.md` (how an executable check is run: AOS_OBJ, no args, 2000 ms).
- Python, imports `aos_stat` found by walking up from `os.path.realpath(__file__)`. One line per check, exit 0 only when all pass, 1 otherwise; `AOS_OBJ` unset or not a folder → one fail line, exit 1. Under 150 lines.

## T6 (sol6): the test harness

File: `proto9/test/misc/p-cost.sh` (bash, writes its Python driver to `$W/t.py` with a heredoc like `proto9/test/misc/p-attention.sh`).
Read: build-sheet whole; plan.md "Step 1" paragraph "Tests"; `proto9/test/misc/p-attention.sh` (first 100 lines and its end) and `proto9/test/decl/lib.sh` for `init`, `ok`/`bad`-style helpers and `finish`; `proto9/test/misc/misc.sh` for how parts are called (`bash p-x.sh <home> <work>`).
- The driver imports `aos_stat` from `$H/lib/base`, builds fixture type folders under `$W` (rules only; with a `.compare` program; broken: prints `not json`, exits 7, sleeps past a 0.5 s timeout), and covers the plan's list: every kind × add/sub/merge; null and absent; labels (invalid, incomparable); keep in merge_by; decimals (0.1 + 0.2, half-to-even rounding of 0.0000005 and 0.0000015); continuity (epoch change, series change, out of order, counter down, counter missing → null); declared compare and scalar; required: false input; ops on the fixtures; failure order (no_conversion before unsupported before missing); money exchange and time → money through `ops` on the real `$H/iface/cost/money` and `$H/iface/cost/time`; part with a nested event; match; limit_reading; claim_path.
- Then the decl checks with `$DECL_CHECK` (from `test/decl/lib.sh`): `$H/iface/cost/money` and `$H/iface/cost/time` fit `--spec $H/iface/cost/type`, and fit their own spec; one broken fixture type folder (a sample whose expected reply is wrong) does not fit `cost/type`.
- One PASS/FAIL line per case as lib.sh does; end with `finish`; under 20 s.
