This file is the entry of the branch "the aos command" of the base spec: what the shipped `aos` command is, and what this folder holds.

# cmd: the aos command

← [base](../readme.md)

`aos` is the shipped command that follows the model defined in main of base: it dispatches by the seven base operations, `aos which` explains without executing, `aos req` sends requests on behalf of the user, `aos call` looks at X and then sends a request or runs it, `aos help` says what can be called on X, `aos cost` says what X declares a call costs, `aos decl` says how X declares it can be called, and typing just `aos` enters special mode.

This folder is a branch of base, not a separate spec: to cite a rule here, write aos-spec/base and the rule's heading, as before.

Read this if you use the `aos` command or write one of your own.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | What to read first in this branch: subcommands and output, dispatch by the seven base operations |
| Details | [main-detail.md](main-detail.md) | Edge cases of several rules in main.md and help.md, mostly the English lines printed |
| Branch | [req.md](req.md) | Split off: `aos req`, sending requests on behalf of the user; `aos call`, which looks first and then sends a request or runs; details at the end of the file |
| Branch | [help.md](help.md) | Split off: `aos help`, which looks at X once, asks the side that accepts requests and the side that is run, and prints what can be called in groups |
| Branch | [cost.md](cost.md) | Split off: `aos cost`, which reads what X declares in its `.cost` and prints it, without calling X; details at the end of the file |
| Branch | [decl.md](decl.md) | Split off: `aos decl`, which reads what X declares in its `.decl` and prints it one entry a line, without calling X; `aos decl --claims`, what X includes; details at the end of the file |
| Branch | [decl-check.md](decl-check.md) | Split off: `aos decl --check`, which checks each entry of X's declaration, own or included, against X's `help` or metatable files, and lists includes not resolved and keys that clash; details at the end of the file |
| Branch | [which.md](which.md) | Split off: explain only, `aos which` says which metatable an operation would run or which side `aos call` would choose, and runs nothing; details at the end of the file |
| Branch | [shell.md](shell.md) | Split off: the special mode, the sub-zsh you enter by typing just `aos`; details at the end of the file |

Runnable files: none; the implementation is outside the folder, in the aos command in `proto9/lib/base/cmd/`.
