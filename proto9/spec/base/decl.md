This file covers the branch "declarations" of the base spec: the decl files a spec folder keeps, how each require is run against an object X, and what counts as fitting; edge cases are in decl-detail.md.

# base: declarations

← [base](readme.md)

Object, exec, `AOS_OBJ`: see main ([main.md](main.md)). Request: see aos-spec/base/req. `aos decl`, `aos req`, `aos exec`: see the branch [cmd/](cmd/readme.md). Below, X is the object checked and Y the spec folder.

A spec folder says what an object must do to be one of its kind, as a list of commands that must exit with 0. A caller or a writer runs them on X and learns whether X fits. Nothing is read from X to do this.

## A spec folder

Y is a spec folder when it holds decl files. No other mark is needed, and no object writes a declaration about itself: nothing writes `X/.decl`.

- X fits Y when every require of every decl file of Y passes on X (see "Result of a require").
- A folder with no decl file is not a spec: nothing fits it.
- A decl file belongs to Y, not to X. The same X may be checked against any number of folders.

## Places of decl files

Y keeps decl files in four places, all of them read, in this order:

```
Y/decl/*.json   Y/decl.json   Y/.decl/*.json   Y/.decl.json
```

- In a folder, only its own regular files whose names end in `.json` count, sorted by bytes. Names starting with `.` and subfolders are skipped.
- With `--test` only `Y/test/*.json` is read, in the same way, and the four places are not. Checks that change things or wait go there (see "When a check runs").
- None found: X does not fit.

## One decl file

A decl file is one JSON object.

| Key | Meaning |
|---|---|
| `requires` | Array, required, may be empty: the commands that must pass (see "The two ways") |
| `use` | String, or array of strings joined with no separator: the program that runs each require (see "Finding use") |
| `use_way` | Absent, or the string `"shell"`: how a require is handed to `use` |
| `envs` | Object: each value a string, or an array of strings joined with no separator; added to the environment (see "Environment") |

- Other keys, such as `_note`, are ignored.
- `{"$ref": "file#/pointer"}` may stand for any value in `envs`, `use` or `requires`. The file is relative to the decl file; an array of refs merges. The checker resolves it before anything runs.
- A file that is not a JSON object, or has a key that does not fit, is a bad file: that file fails and the others still run (see details).

## The two ways

### Shell way

`"use_way": "shell"`. Each require is a string, or an array of strings joined with no separator. The checker runs `<use> -c <string>`; `use` is `/bin/sh` when absent. stdin is `/dev/null`. This is the preferred way.

```
{"use_way": "shell", "requires": ["aos req \"$AOS_OBJ\" help", "aos req \"$AOS_OBJ\" state"]}
```

- A require of any other type does not run (reported `not run`).

### Inst way

`use_way` absent. Each require is an argv array, or an inst object with `argv`, `envs`, `cwd` and `timeout_ms`. The checker sends it as one JSON line on stdin to `use`, which is `aos-inst` when absent.

```
{"requires": [["aos", "req", {"$env": "AOS_OBJ"}, "help"]]}
```

- `aos-inst` (shipped with the checker) is the program that runs an inst: see "aos-inst".
- Only this way lets one require carry its own `envs`, `cwd` and a longer time limit.

### aos-inst

`aos-inst` reads one inst from stdin: an array is an `argv`, an object has the fields above.

- A string in `argv`, `envs` or `cwd` may be an array of strings (joined) or `{"$env": NAME}`, which becomes the value of that variable. `"$path": P` after it appends P as a path (one `/` between); a `$path` starting with `#` is appended as it is; `"$prefix": S` puts S in front.
- It runs `argv` with stdin from `/dev/null` in its own process group, and forwards SIGTERM, SIGINT and SIGHUP to that group.
- It exits with the code of the command. A command it cannot find: 127; one it cannot start: 126; a bad inst: 1, with one line on stderr. A command killed by signal n gives 128+n.

## Finding use

`use` is found as `execvp` finds a program, in both ways.

- An absolute path is used as it is.
- A name with a `/` that is not absolute (`./sh`) counts from the folder of the decl file it is written in.
- A bare name is looked up in the `PATH` of the environment the require runs in (see "Environment").
- Not found, or not executable: each require of that file fails with `no use: <use>`.

## Environment

A require runs with these layers, a later one over an earlier:

- The caller's environment.
- `AOS_OBJ`, the absolute path of X, and `AOS_SPEC`, the absolute path of Y.
- The file's `envs`.
- In the inst way, the `envs` of the inst.

The checker then sets two reserved names. Neither can be changed by `envs`.

| Name | Value |
|---|---|
| `AOS_DECL_CHECKER` | The program running the check. A sub-check calls it: `"$AOS_DECL_CHECKER" "$AOS_OBJ" --spec "$AOS_SPEC/../req"` |
| `AOS_DECL_BUSY` | The pairs being checked on the chain, one `X<TAB>Y` a line (see "Cycles") |

## Time limit

Each require has 2000 ms. In the inst way with `timeout_ms` N, N + 1000 ms. On the limit the checker sends SIGTERM to the require's process group, waits 0.5 s, then SIGKILL; the require fails.

## Result of a require

Its exit code, and nothing else: 0 passes, anything else fails. A require killed by signal n has code 128+n.

- Output is never read to decide. What the require prints is for people: the report shows the last line of its stderr, else of its stdout.
- To decide by output, or by who answered, the require wraps that itself (`sh -c`, `grep -q`). A pipe that hides the exit code of its first command is the writer's own matter.
- Every require of every file runs, even after one fails.

## Cycles

A require may check another X against another Y with the checker, as `make` calls `$(MAKE)`.

- Each check adds its pair to `AOS_DECL_BUSY` before running requires.
- A pair found already there counts as passed (reported `pass` with `cycle: already being checked`). Two specs that require each other end.

## When a check runs

A check runs only when someone asks: `aos decl --check` or the checker run directly (see [cmd/decl.md](cmd/decl.md)). Nothing checks on start or on call, and a caller need not check first.

- A require may do anything the writer wants. What it changes is the spec writer's own matter, as with `make check`.
- Requires that change things or wait for time go in `Y/test/` and run only with `--test`; the four places stay read-only.
- A stopped X, an X that is a plain folder, and a missing X are checked the same way: the requires fail if they need X running.
