This file holds the details of the branch "declarations" of the base spec: edge cases of the rules in decl.md, mostly what happens when a file or a require is written wrong; each heading is the heading of that rule.

# base: declaration details

← [base](readme.md)

## A spec folder

- Y is made absolute from the current folder of the checker. Links are not resolved.
- X is made absolute the same way. X need not exist: a require decides.
- An empty `Y/decl/` folder holds no decl file.

## Places of decl files

- Links to regular files in a folder count as those files. Links to nothing and links to a folder are skipped.
- `Y/decl.json` and `Y/.decl.json` count only when they are regular files (or links to one).
- A folder that cannot be listed holds no decl files. That is not an error by itself: if no place yields a file, X does not fit.
- `--test` with no `Y/test/*.json`: X does not fit, as for any spec with no decl file.

## One decl file

A file is bad, and reported as `bad file: <reason>`, when:

- It cannot be read, or is not JSON, or is not an object.
- `requires` is missing or not an array.
- `envs` is not an object, or a value is not a string or an array of strings.
- `use` is not a string or an array of strings, or is empty.
- `use_way` is present and is not the string `"shell"`.
- A `$ref` cannot be resolved (see below).

A bad file adds one failure and runs nothing; the other files of Y still run.

An empty `requires` passes with nothing to run: the file counts in the totals and adds no passed or failed require.

References:

- `file#/pointer`: the file is a `.json` file given relative to the decl file (or empty, for the same file); the pointer is JSON Pointer (`~1` for `/`, `~0` for `~`). An array index is a decimal number.
- An array of refs merges: all results are objects (later keys win), or all are arrays (joined).
- A ref that points to itself, directly or through others, is bad.
- A ref object may also carry `$path` and `$prefix` (as in `aos-inst`) when it resolves to a string.
- In the shell way a resolved require must be a string or an array of strings, or it is reported `not run`.

## The two ways

### Shell way

- The strings of an array are joined with no separator, so a newline is written inside a string (`\n`). A space at the end of one string and the start of the next is the writer's.
- A require has no `timeout_ms`: a long one is written in the inst way.
- `use` is the program given `-c <string>`; a `use` that is not a shell fails when it does not take `-c`.

### Inst way

- An inst that is not an array or an object does not run: the program gets it and says `bad inst`.
- An inst object holds `argv` (a non-empty array), and optionally `envs` (object), `cwd` (string) and `timeout_ms` (a non-negative integer). Other fields are ignored by `aos-inst`.
- `envs` of the inst are laid over the environment the program was given; a `$env` in them reads that environment, and one in `argv` or `cwd` reads the result.
- A `$env` naming a variable that is not set is a bad inst. So is a directive that is not a string once resolved.
- A custom `use` receives the same JSON line and may read it as it likes; the time limit, and the result by exit code, are the same.

### aos-inst

- An `argv` entry that is not a string once resolved is a bad inst.
- `cwd` not a folder: 126.
- The command's exit code is passed on; a command that runs past `timeout_ms` receives SIGTERM, then, after 2 s, SIGKILL.

## Finding use

- Not found or not executable also covers a path that is a folder and a file without the execute bit.
- A name without `/` is looked up with the `PATH` the require would get, not the checker's own, so an `envs` `PATH` changes which program is found.
- A `use` made from an array is joined first.

## Environment

- A variable in `envs` is a string. The value is not expanded by the checker: `"$AOS_OBJ"` in a shell-way require is expanded by the shell, which has the variable already.
- `envs` of the file see no other variable of the file; the `$env` directive of an inst reads the environment of that layer.
- A set `AOS_DECL_CHECKER` or `AOS_DECL_BUSY` in the caller's environment or `envs` is replaced.
- `AOS_DECL_BUSY` of the caller is read at the start and extended with the pair of this check. A line that is not `X<TAB>Y` never matches.

## Time limit

- The limit counts from the start of the require.
- Children of the require are in its process group and get the same signals; a child that left the group is not stopped.
- The report prints `timeout <limit>ms` and the time spent.

## Result of a require

- The exit code is the code the shell or the program returns. A shell-way require ends with the exit code of its last command.
- A require whose use could not start at all is `no use`; a use that starts and returns 126 or 127 is an exit code like any other, with a hint where there is no reason line.
- A reason line has no TAB; a TAB in it is written as a blank. It is cut at 200 characters.

## Cycles

- The pair is compared as the two absolute paths, byte for byte. The same X written two ways is two pairs.
- A cycle is reported as passed and does not count as a require in the totals.

## When a check runs

- Two checks of one X at the same time are the writer's matter: nothing locks X.
