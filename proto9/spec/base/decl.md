This file covers the branch "declarations" of the base spec: the decl files a spec folder keeps, how each require is run against an object X, and what counts as fitting; edge cases are in decl-detail.md.

# base: declarations

← [base](readme.md)

A spec folder explains what an object must do. Its decl files are mainly explanation: they give commands that show how to check each rule. A reader picks which requires to run, from a quick probe to all of them in a sandbox. X is the object and Y is the spec folder.

Object, exec, `AOS_OBJ`: see main ([main.md](main.md)). Request: see aos-spec/base/req. `aos req` and `aos exec`: see [cmd/](cmd/readme.md).

## A spec folder

Y is a spec folder when it holds decl files. No other mark is needed, and no object writes a declaration about itself: nothing writes `X/.decl`.

- X fits Y when every required require of every decl file of Y passes on X and no file or entry is bad. A failing optional require is listed but does not stop X from fitting.
- A folder with no decl file is not a spec: nothing fits it.
- A decl file belongs to Y, not to X. The same X may be checked against any number of folders.

## Places of decl files

Y keeps decl files in four places, read in this order for a full check:

```
Y/decl/*.json   Y/decl.json   Y/.decl/*.json   Y/.decl.json
```

- In a folder, only its own regular files whose names end in `.json` count, sorted by bytes. Names starting with `.` and subfolders are skipped.
- A test run reads only `Y/test/*.json`, in the same way, instead of the four places. Checks that change things or wait go there (see "When a check runs").
- None found: X does not fit.

## One decl file

A decl file holds one decl entry. An entry is a string, an array or an object.

- A string is one required Bash command, run as `/usr/bin/bash -c <string>`.
- An array holds entries (strings, arrays or objects). All run in order. A failing element fails only itself: the others still run, as with separate decl files.
- An object has the keys in the table.

| Key | Meaning |
|---|---|
| `requires` | Array, required, may be empty: the commands that show how to check the rules (see "The two ways") |
| `use` | String, or array of strings joined with no separator: the program that runs each require (see "Finding use"); defaults to `/usr/bin/bash` in the shell way and `aos-inst` in the stdin way |
| `use-way` | `"shell"` or `"stdin"`; defaults to `"shell"`. Both this spelling and the older `use_way` are read. If both are present with different values, the entry is bad |
| `envs` | Object: each value a string, or an array of strings joined with no separator; added to the environment (see "Environment"); defaults to adding nothing |

`use`, `use-way` and `envs` may all be left out. The defaults are `/usr/bin/bash`, `"shell"` and nothing added.

The recommended object form:

```json
{"use": "/usr/bin/bash", "use-way": "shell", "envs": {"WORD": "help"}, "requires": ["aos req \"$AOS_OBJ\" \"$WORD\""]}
```

A string file:

```json
"aos req \"$AOS_OBJ\" help"
```

An array file:

```json
["aos req \"$AOS_OBJ\" help", {"requires": ["aos req \"$AOS_OBJ\" state"]}]
```

- Other keys, such as `_note`, are ignored.
- `{"$ref": "file#/pointer"}` may stand for any value in `envs`, `use` or `requires`, or for a whole entry. The file is relative to the decl file; an array of refs merges. The runner resolves it before anything in the entry runs.
- A bad entry fails without running; other entries and files still run (see details).

## The two ways

### Shell way

`"use-way": "shell"`, or `use-way` absent. Each require is a string, or an array of strings joined with no separator. The runner runs `<use> -c <string>`; `use` is `/usr/bin/bash` when absent. stdin is `/dev/null`. This is the preferred way.

```
{"use-way": "shell", "requires": ["aos req \"$AOS_OBJ\" help", "aos req \"$AOS_OBJ\" state"]}
```

- A require of any other type fails without running.

### Stdin way

`"use-way": "stdin"`. Each require is an inst: an argv array, or an inst object with `argv` and optional fields `envs`, `cwd`, `timeout_ms` and `optional`. The runner sends it as one JSON line on stdin to `use`, which is `aos-inst` when absent.

```
{"use-way": "stdin", "requires": [["aos", "req", {"$env": "AOS_OBJ"}, "help"]]}
```

- The runner provides a program that does what "aos-inst" says.
- Only this way lets one require carry its own `envs`, `cwd` and a longer time limit.

### aos-inst

`aos-inst` reads one inst from stdin: an array is an `argv`, an object has the fields above.

- A string in `argv`, `envs` or `cwd` may be an array of strings (joined) or `{"$env": NAME}`, which becomes the value of that variable. `"$path": P` after it appends P as a path (one `/` between); a `$path` starting with `#` is appended as it is; `"$prefix": S` puts S in front.
- It runs `argv` with stdin from `/dev/null` in its own process group, and forwards SIGTERM, SIGINT and SIGHUP to that group.
- It exits with the code of the command. A command it cannot find: 127; one it cannot start: 126; a bad inst: 1, with one line on stderr. A command killed by signal n gives 128+n.

## Required and optional

An inst object in a stdin-way entry may carry `"optional": true`. Every other require is required. A string entry, string require or array require is always required. To make a shell command optional, write it as an inst object in a stdin-way entry:

```
{"use-way": "stdin", "requires": [{"argv": ["sh", "-c", "..."], "optional": true}]}
```

## Finding use

`use` is found as `execvp` finds a program, in both ways.

- An absolute path is used as it is.
- A name with a `/` that is not absolute (`./sh`) counts from the folder of the decl file it is written in.
- A bare name is looked up in the `PATH` of the environment the require runs in (see "Environment").
- If `use` is not found or not executable, each require of that entry fails.

## Environment

A require runs with these layers, a later one over an earlier:

- The caller's environment.
- `AOS_OBJ`, the absolute path of X, and `AOS_SPEC`, the absolute path of Y.
- The entry's `envs`.
- In the stdin way, the `envs` of the inst.

The runner then sets two reserved names. Neither can be changed by `envs`.

| Name | Value |
|---|---|
| `AOS_DECL_CHECKER` | The program running the check. A sub-check calls it: `"$AOS_DECL_CHECKER" "$AOS_OBJ" --spec "$AOS_SPEC/../req"` |
| `AOS_DECL_BUSY` | The pairs being checked on the chain, one `X<TAB>Y` a line (see "Cycles") |

## Time limit

Each require has 2000 ms. In the stdin way with `timeout_ms` N, N + 1000 ms. On the limit the runner sends SIGTERM to the require's process group, waits 0.5 s, then SIGKILL; the require fails.

## Result of a require

Its exit code, and nothing else: 0 passes, anything else fails. A require killed by signal n has code 128+n.

- Output is never read to decide. What the require prints is for people.
- To decide by output, or by who answered, the require wraps that itself (`sh -c`, `grep -q`). A pipe that hides the exit code of its first command is the writer's own matter.

## Cycles

A require may check another X against another Y with the runner, as `make` calls `$(MAKE)`.

- Each check adds its pair to `AOS_DECL_BUSY` before running requires.
- A pair found already there counts as passed. Two specs that require each other end.

## When a check runs

Aos ships no command that runs decl files. A reader runs the requires they choose, by hand or with a program of their own. Nothing checks on start or on call, and a caller need not check first.

- A require may do anything the writer wants. What it changes is the spec writer's own matter, as with `make check`.
- Requires that change things or wait for time go in `Y/test/` and run only when a reader asks for them; the four places stay read-only.
- A stopped X, an X that is a plain folder, and a missing X are checked the same way: the requires fail if they need X running.
