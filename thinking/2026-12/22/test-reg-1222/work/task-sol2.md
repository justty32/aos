Task for sol2 (line test-reg-1222): make the harness `fit` find spec folders whose checks are executables.

Repo: /home/guanyu/repo/aos (branch main; do not git add/commit; touch only the files named here).

## Background (read these parts only)

- proto9/spec/base/decl.md, sections "A spec folder", "Places of decl files", "Executable checks".
- proto9/spec/base/decl-detail.md lines 10-25 (links at Y/decl are followed; a regular file without the execute bit is ignored).
- proto9/test/fit/fitlib.sh, function fit_tables (lines 48-50): it lists the specs with `find ... -name decl.json -o -name .decl.json -o -regex '.*/\.?decl/[^/.][^/]*\.json'`. So a spec whose only checks are executables in decl/ (spec/cost/money/decl/check-money, cost/time, cost/type, llm/costs/tokens) is never crossed. The checker itself (test/decl/checker/decl-check) already runs executables; only the finder is wrong.
- proto9/test/fit/README.md (whole file, 89 lines).

## What to write

1. proto9/test/fit/fitlib.sh: a new function `fit_specs` (one comment line saying what it prints) that prints, one per line, sorted and unique, every spec folder Y under "$SPEC" (relative to $SPEC; the top itself as `.`) that holds a decl file or an executable check in one of the four places, exactly as base/decl.md says:
   - `Y/decl.json` or `Y/.decl.json` is a regular file (links followed);
   - `Y/decl` or `Y/.decl` (links followed) is a regular file with the execute bit;
   - `Y/decl` or `Y/.decl` (links followed) is a folder holding, at any depth, a regular file (links followed) that ends in `.json` or has the execute bit, where no part of its path below that folder starts with `.`.
   A folder that is itself inside a `decl` or `.decl` place is not a candidate Y. fit_tables then reads its SPECS from `fit_specs` instead of the find line. Keep the style of the file (bash, short functions, 200 chars a line). A small inline `python3 -I -c` or `find -L` is fine; pick what reads plainest. Do not change anything else in fitlib.sh.
2. proto9/test/fit/tree-cost.sh (new; first line after the shebang-less style of the other builders: look at tree-base.sh and copy its form): registers the cost type folders of the installed home as objects, `obj cost-money "$H/spec/cost/money"`, `obj cost-time "$H/spec/cost/time"`, `obj cost-tokens "$H/spec/llm/costs/tokens"`, each with one `need NAME test -f <path>/type.json`. No kernel, no procs. Prefix any variable with `COST_`.
3. proto9/test/fit/kinds-cost.tsv (new): first line `# kinds-cost.tsv: which cost type folders fit the cost specs (spec relative to proto9/spec, TAB, object); every pair not listed must not fit.` then the rows, TAB-separated:
   cost/type cost-money; cost/type cost-time; cost/type cost-tokens; cost/money cost-money; cost/time cost-time; llm/costs/tokens cost-tokens.
   (The lead will add or remove rows after a test run; write just these.)
4. proto9/test/fit/README.md: in "Harnesses in fit/" the sentence "Specs crossed: every folder under `proto9/spec` with a decl file in one of the four places." becomes "... with a decl file or an executable check in one of the four places (aos-spec/base decl, "Places of decl files")."; in the table "Builders and tables by line" add a row after the updatable row: `| `tree-cost.sh` | `kinds-cost.tsv` | test-reg-1222 | cost-money, cost-time, cost-tokens: the installed cost type folders |`. Nothing else.

## Check before you answer

You have no shell: the lead runs `bash -n` and the tests. Instead, read the old find line and your fit_specs side by side and say in your answer which folders under proto9/spec you expect the new list to add (list_dir spec/cost, spec/llm/costs, spec/agent/eca/kernel/costs to see them). This is harness code the lead assigns to you; writing it is your task.

Answer: files changed, the folders you expect to be added, anything in the spec you found unclear.
