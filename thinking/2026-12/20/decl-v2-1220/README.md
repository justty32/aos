This file is the working brief of line decl-v2-1220: the decided design of .decl v2 (use_way included) and the plan for writing it into proto9/spec and retiring v1.

# decl-v2-1220: .decl v2 into proto9, v1 retired

← [12-20](../README.md)｜investigation [decl-require-1220](../decl-require-1220/README.md) (rulings 1–8)｜prototype [proto](../decl-require-1220/proto/README.md)

The prototype (`decl-check`, `declref.py`, `declrun.py`, `aos-inst`, `specs/`) is the reference behaviour. Everything below is decided; workers do not change it. Where a choice was made by convention it says so.

## D1 The format

A decl file is one JSON object. Known keys: `envs` (object; each value a string or an array of strings, joined with no separator), `requires` (array, required, may be empty), `use` (string or array of strings), `use_way` (absent, or the string `"shell"`; any other value = bad file). Other keys (such as `_note`) are ignored. `{"$ref": "file#/pointer"}` (file relative to the decl file; an array of refs merges) is resolved by the checker anywhere in `envs`, `use`, `requires`.

## D2 Where a spec folder Y keeps them

`Y/decl/*.json`, `Y/decl.json`, `Y/.decl/*.json`, `Y/.decl.json`, all of them, in that order (in a folder: sorted by bytes, only the folder itself, names starting with `.` skipped, only `*.json`). None at all = does not fit. A bad file (not JSON, not an object, `requires` missing or not an array, bad `envs`/`use`/`use_way`, bad `$ref`) = that file fails; the others still run. With `--test` only `Y/test/*.json` is read (ruling 2: checks that change things or wait, run only when asked).

## D3 The two ways (ruling 8)

- **inst way** (no `use_way`): each require is an argv array or an inst object (`argv`, `envs`, `cwd`, `timeout_ms`); the checker sends it as one JSON line on stdin to `use`, default `aos-inst`. `aos-inst` resolves `{"$env": NAME}` (with `$path`, `$prefix`), joins arrays of strings, runs argv with stdin from /dev/null in its own process group, forwards SIGTERM/SIGINT/SIGHUP to it, and exits with its code (could not start: 127 not found, 126 other; bad inst: 1 with a message).
- **shell way** (`"use_way": "shell"`): each require is a string or an array of strings (joined); the checker runs `<use> -c <string>` with stdin from /dev/null. Default `use` is `/bin/sh` (sh convention). A require of another type fails as `not run`. Preferred style for specs (ruling 7).

## D4 Finding `use` (execvp convention, both ways)

Absolute path as is; a name with a `/` that is not absolute (`./sh`) resolves against the folder of the decl file it is written in; a bare name is looked up in the PATH of the environment the require runs in. Not found or not executable: each require of that file fails `no use: <use>`.

## D5 Environment, time, result

- Layers: the caller's environment < `AOS_OBJ` (X, absolute), `AOS_SPEC` (Y, absolute) < the file's `envs` < (inst way) the require's own `envs`. The checker then sets `AOS_DECL_CHECKER` (the real path of the checker program, for sub-checks: `"$AOS_DECL_CHECKER" "$AOS_OBJ" --spec "$AOS_SPEC/../req"`, like make's `$(MAKE)`) and `AOS_DECL_BUSY` (newline-separated `X<TAB>Y` pairs being checked on the chain; a pair met again counts as passed: cycle).
- Limit per require: 2000 ms; inst way with `timeout_ms` N: N + 1000 ms. On the limit: SIGTERM to the group, 0.5 s, SIGKILL.
- Result of a require: its exit code only (ruling 6, hard rule). 0 = passed. Killed by signal n = 128+n. The reason column (last stderr line, else last stdout line) is for people and never decides.
- Every require of every file runs (no stop at the first failure).

## D6 The command and its report

`aos decl --check X --spec Y [--test] [-v]` runs the checker; the program is installed as `bin/aos-decl-check` (file `lib/base/decl-check`, by install-bin's rule) and can be run directly. Anything else after `aos decl` = usage error, exit 2. Report: one TAB-separated line per require (`ok`/`fail`, `<file>#/requires/<i>`, `exit N` / `timeout Nms` / `not run` / `no use: …`, `Nms`, reason), `pass - cycle: already being checked` for a cycle, `fail <file> bad file: …`, `-v` adds `sent` lines; last line `summary fits|does not fit X Y "P passed, F failed, N files, B bad" Nms`. Exit 0 fits, 1 does not fit, 2 usage.

## D7 What retires (ruling 1)

Nothing writes `X/.decl` any more (the three writers procown, kerntop, agentdecl and their callers; webchat, llm kernel, eca kernel `declare`; install `decl-src`). Gone: v1 `calls` and all its fields, `include`, `at`, `--claims`, `aos decl X [words]` printing, `aos help` printing from a declaration for an object not running, the declaration's cost as `aos cost`'s fallback (`.cost` only), `aos call` choosing a side by the declaration (now: files only; exactly one side answers → that side; both → the caller must name the side), `aos which call` "by the declaration", `tooldef.json` read as a declaration, the tools `aos_decl` and `aos_call` (and their aostool modules). Timer's usage text moves out of `spec/agent/timer/decl.json` into its own file in lib (`lib/agent/timer/timerusage.py`, a plain table; convention: help tables live in lib as Python). The metatable key `.decl` in aosmt and `iface/` stay.

## Done (12-20)

| Step | Commit |
|---|---|
| Rulings 7, 8; prototype `use_way` (shell way), examples rewritten | fde950508, 4daf132e9 |
| Spec: base/decl.md, decl-detail.md, cmd/decl.md rewritten; decl-fields, decl-include, cmd/decl-check deleted; references, spec checker, the four decl.json, timer test/ | 4805c2b82 |
| Writers stopped: procown, kerntop, agentdecl, webchat, llm and eca kernels, install decl-src | 27422bfc2 |
| v1 library and `aos decl` printing gone; checker and aos-inst in lib/base; aos call / which / cost / help; timer usage table | 2fdfdeea2 |
| Tools aos_decl, aos_call gone; handbook; tests (check harness, 39 cases) | 15657214b |

Checked: `proto9/test/run` 53 pass 0 fail on a fresh scratch; in scratch an fsm-text agent fits `iface/agent/timer` (and `--test`), `base/req`, `proc`, `base/ext`; the kernel root does not fit timer; help output byte-for-byte the same as before.

## What v1 calls carried that is now gone (for call-abi-rest)

- The typed `args` of a call and the tool `aos_call`, which built words by name from them: deleted. The first typing batch (5b23b3eb9: `SAY_TYPES`, `SEND_TYPES`, `STATUS_TYPES`) is deleted with it.
- "tooldef generated from the declaration": no declaration left to generate from; tooldef.json stay hand-written.
- The tool `aos_decl` in eca-claude, fsm-text, fsm-image: deleted (gone from those agents after the next reinstall).
- The eca's declared cost (`req eca open` a slot, `say`/`ask`): it lived only in the declaration; `aos cost` now reads `.cost` only and nothing writes one for an eca, so `aos cost X req eca open` says no cost is declared.
- `aos help` from the declaration for an object not running, and v1 `aos decl --check` (verify-1220's 14 objects): gone, by ruling 1.
