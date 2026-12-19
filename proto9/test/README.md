# proto9/test

Regression harnesses for `aos decl` (the `.decl` reader and the `--check` linker). Not installed (install copies lib, src, tool only).

## Run

```
proto9/test/run <home> [--base <old home>] [--work <dir>] [--only NAME...] [--corpus DIR...] [--verbose]
```

- `<home>`: an installed scratch home (`proto9/install/install <home>`); it and `--work` must be under `~/aos/scratch/`.
- `--base`: an older installed home; turns on the old-vs-new same-checks (without it they are skipped, and said so).
- `--work`: default `<home>/../test-work`; each harness gets `<work>/<name>/` (wiped first) and writes its full output to `<work>/<name>.log`.
- `--only`: harness names from the table below. `--corpus`: more folders searched for `.decl` by the same-checks.
- `--verbose`: print every harness line (PASS lines, failure details), not only FAIL lines.
- Environment: every `AOS_*` is removed and `~/aos/home/bin` is taken off PATH; then `<home>/bin` goes first and `AOS_HOME=<home>`.
  The harnesses never touch the live tree. No aos-boot is needed.

## Output contract

Each harness prints `PASS name` / `FAIL name` lines (failures followed by indented `want`/`got` or `diff` lines) and a last line
`<harness>: P pass, F fail`. The runner prints only the FAIL lines and that count line per harness, then
`test: P pass, F fail, S skipped` (S = skipped harnesses). Exit 0 all pass, 1 any fail, 2 usage. A harness with no count line counts as one fail.

## Harnesses (all in `decl/`)

| Name | Files | What |
|---|---|---|
| reader-include | reader-include.sh, reader-build.sh | include, at, addresses, unresolved, loops, the same key twice: exact stdout, stderr, exit code |
| reader-ops | reader-ops.sh, reader-build.sh | operation keys, wrong includes, `--claims`, a `.json` file as X |
| link | link-fixtures.sh, link-build.sh, link-serve.py | `aos decl --check` as linker; two tiny help servers are started, their pids kept in `<work>/link/pids` and killed by a trap |
| same-decl, same-cmds, same-check | same.sh | `aos decl`, `aos help/which/cost`, `aos decl --check` over every corpus folder, old home vs new, byte for byte |

`lib.sh` holds the shared helpers. Corpus of the same-checks: collected at run time, every folder holding a `.decl` under `<home>`
plus those under `--corpus` (listed in `<work>/corpus.txt`). Needs `--base`.

## Add a test

- A fixture: add a `t NAME RC STDOUT STDERR CMD...` line to a `*-fixtures`/`reader-*.sh` file (objects are built in the matching `*-build.sh`;
  `A`/`B`/`D`/`N` call aos with a fake home and/or fake interface folder). STDOUT/STDERR are compared without the last newline.
- A harness: a script that sources `lib.sh`, calls `init <name> <home> <work>`, ends with `finish`; list it in `HARNESSES` in `run`.
- Keep each file within 300 lines, 8 KB, 200 chars a line; kill any helper process you start by its recorded pid.
