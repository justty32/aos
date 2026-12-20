This folder holds the harnesses `fit` and `fit-test`: they check every spec folder that has decl files against a fixture of live objects (a cross table).

# proto9/test/fit

Files: `fit.sh` (harness fit), `fit-test.sh` (harness fit-test), `fitlib.sh` (shared: boot, builders, tables, cells), `tree-core.sh` (core builder), `kinds-core.tsv` (core table), `tree-agent-timer.sh` (needs only: the timers an agent source carries).

## Harnesses in `fit/`

| Name | Files | What |
|---|---|---|
| fit | fit.sh, fitlib.sh | Every spec x every object: `aos-decl-check <object> --spec <proto9/spec/Y>`, 8 cells at a time. A pair listed in a table must fit, every other pair must not. `TIME fit: ...` is not a PASS/FAIL line |
| fit-test | fit-test.sh, fitlib.sh | Each listed pair whose spec has `test/*.json`: the same with `--test`, one at a time (they change things), must fit |

Both boot one root at `<work>/<name>/r`, source the builders, and shut the root (and any pid given to `rec_pid`) down in a trap. A third argument `--real` also sources `tree-real-*.sh` (fixtures on the cheapest real model; `test/run` never passes it).
Specs crossed: every folder under `proto9/spec` with a decl file in one of the four places. A spec with no object listed to fit is a FAIL.

## Builders: `tree-*.sh`

Sourced in sorted order, `tree-core.sh` first, after the boot. They see `R` (root), `W` (work), `H` (home), `SPEC` (proto9/spec), and use:

- `obj NAME PATH`: register a live object; names are unique (a duplicate is a FAIL).
- `need NAME CMD...`: CMD must exit 0 (`PASS tree NAME: words` / `FAIL`); assert each optional word the object must carry.
- Builders run in one shell: prefix a builder's own variables and functions (`LLM_`, `llm_`); `tree-core.sh` uses `FAKE`, `K`, `N`, `A`, `S`, `req`, `stopped`.
- `waitfor SECS CMD...`: poll CMD until it exits 0; wait for procs to be ready before asserting. `rec_pid PID`: a pid the trap kills.

## Tables: `kinds-*.tsv`

First line a `#` sentence. Lines `spec<TAB>object` (spec relative to `proto9/spec`, e.g. `agent/timer`); `#` and blank lines are skipped. A listed pair must fit; every unlisted pair must not. An unknown object or a spec without decl files is a FAIL.

## Add a fixture object or a spec row

A later line adds only its own `tree-<subtree>.sh` and `kinds-<subtree>.tsv`; it never edits `run` or the harness. New object: `obj` plus `need` lines in the builder. New spec: its row for each object that must fit in the table.
