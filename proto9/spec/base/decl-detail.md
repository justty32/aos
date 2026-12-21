This file holds the details of the branch "declarations" of the base spec: edge cases of the rules in decl.md, mostly what happens when a file or a require is written wrong; each heading is the heading of that rule.

# base: declaration details

← [base](readme.md)

## A spec folder

- Y is made absolute from the current folder of the runner. Links are not resolved.
- X is made absolute the same way. X need not exist: a require decides.
- An empty `Y/decl/` folder holds no decl file.

## Places of decl files

- Links at `Y/decl` and `Y/.decl` are followed to the end. A link to a folder is a folder place; a link to an executable file is a check. A regular file without the execute bit is ignored.
- `Y/decl.json` and `Y/.decl.json` count only when they are regular files (or links to one).
- Inside a folder place, a link to a regular file counts as that file, using the link's name. Links to folders and links to nothing are skipped. Only real subfolders are entered, so the walk cannot loop.
- A `.json` file is a decl file whatever its mode and is never run.
- A folder that cannot be listed adds nothing. That is not an error by itself.
- All files of the subtree are sorted by the bytes of their paths relative to the folder place. Example: `a.json`, `b`, `sub/c.json`, `sub/d`, `z`.
- A test run with no `Y/test/*.json`: X does not fit, as for any spec with no decl file or executable check.

## Executable checks

An executable check runs in the runner's current folder, as a require does. One that cannot be started (for example, when its interpreter is missing) fails without an exit code.

## One decl file

A file is bad when it cannot be read or is not JSON. Nothing in a bad file runs; other files can still run.

An entry is bad when it is not a string, array or object, or when it is an object whose keys do not fit:

- `requires` is missing or not an array.
- `envs` is not an object, or a value is not a string or an array of strings.
- `use` is not a string or an array of strings, or is empty.
- `use-way` or `use_way` is present with a value other than `"shell"` or `"stdin"`.
- Both `use-way` and `use_way` are present with different values.
- A `$ref` cannot be resolved (see below).

A bad entry counts against X even when all its requires are optional. Nothing in a bad entry runs; other entries and files still run.

An empty `requires` passes with nothing to run.

A require's place in a file is a JSON Pointer from the file root: `file#/requires/1`, `file#/2/requires/0`, or `file#/1` for a string element.

References:

- `file#/pointer`: the file is a `.json` file given relative to the decl file (or empty, for the same file); the pointer is JSON Pointer (`~1` for `/`, `~0` for `~`). An array index is a decimal number.
- An array of refs merges: all results are objects (later keys win), or all are arrays (joined).
- A ref that points to itself, directly or through others, is bad.
- A ref object may also carry `$path` and `$prefix` (as in `aos-inst`) when it resolves to a string.
- In the shell way a resolved require must be a string or an array of strings, or it fails without running.

## The two ways

### Shell way

- The strings of an array are joined with no separator, so a newline is written inside a string (`\n`). A space at the end of one string and the start of the next is the writer's.
- A require has no `timeout_ms`: a long one is written in the stdin way.
- `use` is the program given `-c <string>`; a `use` that is not a shell fails when it does not take `-c`.

### Stdin way

- An inst that is not an array or an object does not run: the program gets it and says `bad inst`.
- An inst object holds `argv` (a non-empty array), and optionally `envs` (object), `cwd` (string) and `timeout_ms` (a non-negative integer). Other fields, including `optional`, are ignored by `aos-inst`.
- `envs` of the inst are laid over the environment the program was given; a `$env` in them reads that environment, and one in `argv` or `cwd` reads the result.
- A `$env` naming a variable that is not set is a bad inst. So is a directive that is not a string once resolved.
- A custom `use` receives the same JSON line and may read it as it likes; the time limit, and the result by exit code, are the same.

### aos-inst

- An `argv` entry that is not a string once resolved is a bad inst.
- `cwd` not a folder: 126.
- The command's exit code is passed on; a command that runs past `timeout_ms` receives SIGTERM, then, after 2 s, SIGKILL.

## Finding use

- Not found or not executable also covers a path that is a folder and a file without the execute bit.
- A name without `/` is looked up with the `PATH` the require would get, not the runner's own, so an `envs` `PATH` changes which program is found.
- A `use` made from an array is joined first.

## Environment

- A variable in `envs` is a string. The value is not expanded by the runner: `"$AOS_OBJ"` in a shell-way require is expanded by the shell, which has the variable already.
- `envs` of the entry see no other variable of the entry; the `$env` directive of an inst reads the environment of that layer.
- A set `AOS_DECL_CHECKER` or `AOS_DECL_BUSY` in the caller's environment or `envs` is replaced.
- `AOS_DECL_BUSY` of the caller is read at the start and extended with the pair of this check. A line that is not `X<TAB>Y` never matches.

## Time limit

- The limit counts from the start of the require.
- Children of the require are in its process group and get the same signals; a child that left the group is not stopped.

## Result of a require

- The exit code is the code the shell or the program returns. A shell-way require ends with the exit code of its last command.
- A require whose `use` cannot start fails without an exit code. A `use` that starts and returns 126 or 127 fails by exit code, like any other nonzero exit.
- After `$ref` resolution, `optional` with any value other than `true` leaves the require required.
- The report is the runner's own matter. No format is required.

## Cycles

- The pair is compared as the two absolute paths, byte for byte. The same X written two ways is two pairs.
- A cycle passes without running any requires.

## When a check runs

- Two checks of one X at the same time are the writer's matter: nothing locks X.
