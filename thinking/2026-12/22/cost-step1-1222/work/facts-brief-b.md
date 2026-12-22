Fact-check brief B for line cost-step1-1222: check step 1 of the resource-framework plan against today's proto9 lib, limit spec and code rules before anything is written.

# Brief B (sol8): lib, limit spec, code rules

You only read and write one report. Do not change any other file. You have no shell: use read_file, list_dir, json_get. Big files: read only the parts you need.

Context: read `thinking/2026-12/22/resource-framework-1222/plan.md` section "Step 1" and design.md §10. Step 1 adds a Python lib module `proto9/lib/base/aos_stat.py` (new naming style aos_xxx; another line is renaming the old aosxxx modules right now) beside `aoslimit.py`, and edits one sentence in `proto9/spec/impl/std/limit/main.md` and one line in `ways.md`.

Answer each question with the file path and line numbers you read, and quote the deciding lines. Say "not found" when you looked and it is not there; do not guess.

1. `proto9/lib/base/aoslimit.py` (or `aos_limit.py` if already renamed): its public functions with signatures, the shape of a limits row it reads, and which function picks the number a row is judged on (design's `limit_reading(row, used, cand=None)` should match it: does it?).
2. `proto9/spec/impl/std/limit/main.md`: quote the exact sentence about not combining costs into one number. `ways.md`: quote the section "A cost interface" whole.
3. `proto9/spec/base/` call page (call.md or similar): what exit code 3 means and the "Common exit codes" list; quote.
4. `proto9/spec/impl/main.md` and `proto9/spec/impl/py/main.md`: list every rule a new Python lib module and a small Python program must follow (header line, entry point, imports, errors, output, sizes, comments, names). Short bullets with line numbers.
5. `proto9/lib/README.md` and `proto9/lib/base/`: is there a table of modules that a new module must be added to? How do other lib modules import each other (plain `import aoslimit`?), and how do programs find `proto9/lib/base` (sys.path set by whom)?
6. Under `proto9/`, search for existing words `readings`, `cost.json`, `aosstat`, `aos_stat`, `.cost`: list where they appear (paths only, first 20).

Write your report to `thinking/2026-12/22/cost-step1-1222/work/facts-b.md` (first line: one sentence saying what the file is; English; under 8 KB). Then answer "done" with one line per question.
