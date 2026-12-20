# proto9/test

Regression harnesses: `aos decl --check` and `aos-inst` in `decl/`, the namespace start in `ns/`, eca in `eca/`, the llm client and the hook seal in `llm/`. Not installed (install copies lib, src, tool only).

## Run

```
proto9/test/run <home> [--work <dir>] [--only NAME...] [--verbose]
```

- `<home>`: an installed scratch home (`proto9/install/install <home>`); it and `--work` must be under `~/aos/scratch/`.
- `--work`: default `<home>/../test-work`; each harness gets `<work>/<name>/` (wiped first) and writes its full output to `<work>/<name>.log`.
- `--only`: harness names from the table below.
- `--verbose`: print every harness line (PASS lines, failure details), not only FAIL lines.
- Environment: every `AOS_*` is removed and `~/aos/home/bin` is taken off PATH; then `<home>/bin` goes first and `AOS_HOME=<home>`.
  The harnesses never touch the live tree. `check` needs no aos-boot; those in `ns/` boot a kernel of their own under `--work`.

## Output contract

Each harness prints `PASS name` / `FAIL name` lines (failures followed by indented `want`/`got` or `diff` lines) and a last line
`<harness>: P pass, F fail`. The runner prints only the FAIL lines and that count line per harness, then
`test: P pass, F fail, S skipped` (S = skipped harnesses). Exit 0 all pass, 1 any fail, 2 usage. A harness with no count line counts as one fail.

## Harnesses in `decl/`

| Name | Files | What |
|---|---|---|
| check | check.sh, check-more.sh, check-build.sh | `aos decl --check` and `aos-decl-check`, offline (X a plain folder or missing, no aos running): shell way and inst way, exit code only, the four places, bad files, `use` lookup, `$ref`, cycle, the 2000 ms limit (one case, about 2 s), signal death, `--test`, `-v`, exit codes 0/1/2, the reserved names; `aos-inst` itself. Time columns are blanked, the rest is compared. Fixtures are built by check-build.sh under `<work>/check/f` |

`lib.sh` holds the shared helpers (`init`, `t`, `finish`; also sourced by the harnesses in `ns/`, `eca/`, `llm/`).

## Harnesses in `ns/`

| Name | Files | What |
|---|---|---|
| ns-exec-link | exec-link.sh | `kernel exec --ns` of a source folder whose `.exec` is a link, a link to a link, or goes through a folder link: it must start, and the folder the link leads out of must not be given. Boots `<work>/ns-exec-link/r`, shut down by a trap |
| ns-sock | sock.sh | A namespace list that names a socket inside another proc's instance under the same kernel gives that proc the socket (`sock-given`: it connects and gets the reply); the whole instance (`instance-refused`) and a FIFO in it (`fifo-refused`) are still refused. Boots `<work>/ns-sock/r`, shut down by a trap |
| ns-nest-ro | nest-ro.sh | A kernel started under a kernel shut in with `{"fs":{"rest":"ro"}}` (`nest-ro`; `/proc` must stay writable for the uid map) can still `exec --ns` a program; control `nest-hidden`: the same under `"rest":"hidden"` given `/usr` and the work folder. Boots `<work>/ns-nest-ro/r`, shut down by a trap |

## Harnesses in `eca/`

| Name | Files | What |
|---|---|---|
| eca-peek-llm | peek-llm.sh | `eca peek status` a2a line while the llm line points at a missing eca-llm: `a2a: off (…cannot be called…)`, a say ends in `waiting: … llm failed`, the stub `claude` (first on PATH, never a real CLI) is not run; with the line fixed: `a2a: on, wait 30 s`. Boots `<work>/eca-peek-llm/r`, shut down by a trap |

## Add a test

- A case: add a `t NAME RC STDOUT STDERR CMD...` line to a harness file (spec folders are built in `check-build.sh`). STDOUT/STDERR are compared without the last newline.
- A harness: a script that sources `lib.sh`, calls `init <name> <home> <work>`, ends with `finish`; list it in `HARNESSES` in `run`.
- Keep each file within 300 lines, 8 KB, 200 chars a line; kill any helper process you start by its recorded pid.

## Harnesses in `llm/`

| Name | Files | What |
|---|---|---|
| llm-edge | edge.sh, edge.py | `oaicli.body_text`: a key escaped in a UTF-16 JSON body never shows; `hook_seal` returns when a hook's lookup stalls. No kernel |
