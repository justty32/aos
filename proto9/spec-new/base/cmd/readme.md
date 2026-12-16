This file is the entry of the branch "the aos command" of the base spec: what the shipped `aos` command is, and what this folder holds.

# cmd: the aos command

← [base](../readme.md)

`aos` is the shipped command that follows the model defined in main of base: it dispatches by the seven base operations, `aos which` explains without executing, `aos req` sends requests on behalf of the user, `aos call` looks at X and then sends a request or runs it, `aos help` says what can be called on X, and typing just `aos` enters special mode.

This folder is a branch of base, not a separate spec: to cite a rule here, write aos-spec/base and the rule's heading, as before.

Read this if you use the `aos` command or write one of your own.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | What to read first in this branch: subcommands and output, dispatch by the seven base operations, explain only (`aos which`) |
| Details | [main-detail.md](main-detail.md) | Edge cases of several rules in main.md, req.md, help.md, and shell.md, mostly the English lines printed |
| Branch | [req.md](req.md) | Split off: `aos req`, sending requests on behalf of the user; `aos call`, which looks first and then sends a request or runs |
| Branch | [help.md](help.md) | Split off: `aos help`, which looks at X once, asks the side that accepts requests and the side that is run, and prints what can be called in groups |
| Branch | [shell.md](shell.md) | Split off: the special mode, the sub-zsh you enter by typing just `aos` |

Runnable files: none; the implementation is outside the folder, in the aos command in `proto9/aos/`.
