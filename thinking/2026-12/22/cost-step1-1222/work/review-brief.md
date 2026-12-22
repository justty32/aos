Review brief for line cost-step1-1222: argon's independent review of the resource-framework step 1 diff (new spec proto9/spec/cost/, lib aos_stat.py, test p-cost.sh).

# Review brief (argon)

This is separate from your agent-ops work. You are the independent reviewer of a finished change in ~/repo/aos: step 1 of the resource framework you helped design on 12-22 (design: thinking/2026-12/22/resource-framework-1222/design.md, plan.md "Step 1"). It adds a cost-type contract spec, money and time types with small Python programs, a pure Python lib, a decl check and a test harness. It must change no existing behaviour. Everything already passes: the spec checker, the decl checks, and 97 harness cases.

Read first the contract the writers followed: thinking/2026-12/22/cost-step1-1222/work/build-sheet.md. Then the files:

- proto9/lib/base/aos_stat.py (the lib, about 590 lines)
- proto9/spec/cost/readme.md, hourly.md; type/readme.md, type/main.md, type/main-detail.md, type/stat.md, type/decl/check-type; claim/readme.md
- proto9/spec/cost/money/: readme.md, type.json, samples.json, .scalar, .convert, decl/check-money
- proto9/spec/cost/time/: readme.md, type.json, samples.json, .convert, decl/check-time
- proto9/test/misc/p-cost.sh
- changed lines in existing files: proto9/spec/impl/std/limit/main.md line 14 now reads "Each cost keeps its own unit; combine costs only through declared conversions with named inputs, and keep the raw readings."; ways.md gains one bullet pointing to aos-spec/cost/type stat.md; proto9/spec/readme.md gains a cost/ row.

(A) Review for real bugs: wrong results, crashes or uncaught exceptions, wrong exit codes or replies, rounding and decimal errors, failure-order mistakes, contradictions between spec pages, between spec and code, or with the build sheet and design, and robustness problems in running programs. For each finding: file and function or line, what is wrong, a concrete input that shows it, the fix. Say "none" for a category with nothing. No style remarks.
(B) Up to 3 short proposals.

Write your review to thinking/2026-12/22/cost-step1-1222/work/review-argon.md (first line: one sentence saying what the file is; English; under 8 KB). Change no other file. Then answer with one line per finding.
