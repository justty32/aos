This file is the entry of the branch "the aos command" of the base spec: what the shipped `aos` command is, and what this folder holds.

# cmd: the aos command

← [base](../readme.md)

`aos` is the shipped command that follows the model defined in main of base: it dispatches by the seven base operations, `aos which` explains without executing, `aos req` sends requests on behalf of the user, `aos call` looks at the files of X and then sends a request or runs it, `aos help` says what can be called on X, `aos decl --check` tells whether X fits a spec folder, and typing just `aos` enters special mode.

This folder is a branch of base, not a separate spec: to cite a rule here, write aos-spec/base and the rule's heading, as before.

Read this if you use the `aos` command or write one of your own.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | What to read first in this branch: subcommands and output, dispatch by the seven base operations |
| Details | [main-detail.md](main-detail.md) | Edge cases of several rules in main.md and help.md, mostly the English lines printed |
| Branch | [req.md](req.md) | Split off: `aos req`, sending requests on behalf of the user; `aos call`, which looks first and then sends a request or runs; details at the end of the file |
| Branch | [help.md](help.md) | Split off: `aos help`, which looks at X once, asks the side that accepts requests and the side that is run, and prints what can be called in groups |
| Branch | [decl.md](decl.md) | Split off: `aos decl --check X --spec Y`, which runs the requires of Y's decl files on X and reports each, and the exit codes; details at the end of the file |
| Branch | [which.md](which.md) | Split off: explain only, `aos which` says which metatable an operation would run or which side `aos call` would choose, and runs nothing; details at the end of the file |
| Branch | [shell.md](shell.md) | Split off: the special mode, the sub-zsh you enter by typing just `aos`; details at the end of the file |
| Declaration | `decl/` | Decl files, one per page (`main.json`, `main-detail.json`, `req.json`, `which.json`, `shell.json`): read-only checks that X, an `aos` executable, fits this branch: usage, exit codes, the lines it prints itself, read and cat, exec, `aos req` and `aos call` with no sock, `aos which`. Nothing here writes, needs a running proc or a terminal (those checks are in `test/`); the other rules, and help.md (a recommendation), are read from the pages |
| Test | [test/](test/) | Checks run with `--test`: `main.json` (defaults of write, create, remove, wstat, mv), `req.json` (six places, frames, 125 126 127, `aos call`) (shell.md on a pty is too slow for a cell: left for the slow run of wave 3) |

Runnable files: the scripts of `test/` (run only with `--test`); the implementation is outside the folder, in the aos command in `proto9/lib/base/cmd/`.
