Fact-check brief A for line cost-step1-1222: check step 1 of the resource-framework plan against today's proto9 spec checker, decl, test and install code before anything is written.

# Brief A (sol7): spec checker, decl, tests, install

You only read and write one report. Do not change any other file. You have no shell: use read_file, list_dir, json_get. Big files: read only the parts you need.

Context: read `thinking/2026-12/22/resource-framework-1222/plan.md` section "Step 1" and "Ground rules", and design.md §2 and §12. Step 1 adds a new spec folder `proto9/spec/cost/` with subfolders `type/`, `claim/`, `money/`, `time/` and a page `hourly.md`. `money/` and `time/` hold `type.json`, `samples.json`, hidden executable programs `.scalar` and `.convert` (Python), and a `decl/` folder with executable Python check files. `type/` holds `decl/check-type`, an executable that is given a type folder as `AOS_OBJ`.

Answer each question with the file path and line numbers you read, and quote the deciding lines. Say "not found" when you looked and it is not there; do not guess.

1. `proto9/spec/spec/.exec`, `speccheck.py`, `specread.py`: what does the checker require of a spec folder (readme size, `## Contents` rows, first line, file kinds allowed, names)? Would it reject or warn on: `type.json`, `samples.json`, files starting with a dot like `.convert`, a `decl/` subfolder, a page `hourly.md` at a folder top, a folder with no `main.md`? Quote the code that decides each.
2. `proto9/spec/spec/structure-run.md` and `writing-decl.md`: what do they say about runnable files in a spec folder (`.exec`, other files), and about `decl/` executable files (where, names, Python, `AOS_OBJ`, time limit)? Find one existing spec folder that already has a `decl/` folder with executable files and list its files and first 30 lines of one of them.
3. `proto9/spec/base/` decl pages: how is a `decl/` folder run (what env vars, timeout 2000 ms?, exit codes, which names are skipped — confirm dot names are skipped and quote it).
4. `proto9/test/fit` (folder or script): what it does, how a spec folder's decl is run under it, how to add a new folder to it, and how a failing fixture is shown.
5. `proto9/test/run` and `proto9/test/README.md`: how a harness is registered. Find an existing `proto9/test/misc/p-*.sh` harness that drives Python lib code (e.g. something testing `aoslimit`); give its path and its first 40 lines, and how it finds `proto9/lib` (sys.path or PYTHONPATH).
6. `proto9/install/`: which file copies `proto9/lib/base/*.py` and `proto9/spec/`; does it keep the x bit on spec programs and copy hidden (dot) files? Quote the lines.

Write your report to `thinking/2026-12/22/cost-step1-1222/work/facts-a.md` (first line: one sentence saying what the file is; English; under 8 KB). Then answer "done" with one line per question.
