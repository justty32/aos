This file covers "check an object against a spec folder", split from the branch "the aos command" of the base spec: `aos decl --check X --spec Y [--test] [-v]` runs the requires of Y's decl files on X and reports each; details are at the end.

# base: the aos command checking an object

← [cmd](readme.md)

Decl files, the four places, `test/`, "Result of a require", "Cycles", "When a check runs": see [decl.md](../decl.md). What happens when a file is written wrong: see [decl-detail.md](../decl-detail.md). "Its own output and exit code": see [main.md](main.md). Below, X is the object checked and Y the spec folder.

## aos decl

`aos decl --check X --spec Y [--test] [-v]` checks whether X fits Y. It is the one use of `aos decl`; any other word after `aos decl` is a usage error.

```
$ aos decl --check /r/agents/a --spec /r/spec/agent/timer
ok	decl.json#/requires/0	exit 0	52ms
ok	decl.json#/requires/1	exit 0	31ms
fail	decl.json#/requires/2	exit 1	29ms	(the last line of its stderr)
summary	does not fit	/r/agents/a	/r/spec/agent/timer	2 passed, 1 failed, 1 files, 0 bad	118ms
```

- It reads the decl files of Y per "Places of decl files" and runs every require of every file. X is not asked anything else: what X is asked is in the requires.
- `--test` reads `Y/test/*.json` instead of the four places.
- `-v` adds a line for each require before its result: the line it sends to `use`.
- Options may stand in any place; `--spec` takes the next word. X is the one word that is not an option.
- `bin/aos-decl-check` is the same program: `aos-decl-check X --spec Y [--test] [-v]` run directly gives the same lines and exit codes. Requires call it for sub-checks through `AOS_DECL_CHECKER`.

## The report

One line a require, fields separated by TAB, in the order the requires run.

| Line | Fields |
|---|---|
| A require that ran | `ok` or `fail`; `<file>#/requires/<i>`; `exit N`, `timeout Nms`, `not run` or `no use: <use>`; the time, `Nms`; the reason (only on `fail`, when there is one) |
| A pair already being checked | `pass`, `-`, `cycle: already being checked` |
| A bad file | `fail`, `<file>`, `bad file: <reason>` |
| Y with no decl file | `fail`, `-`, `bad file: no decl in <Y>` |
| `-v` before a require | `sent`, `<file>#/requires/<i>`, the line sent |
| The last line | `summary`, `fits` or `does not fit`, X, Y, `P passed, F failed, N files, B bad`, the total time |

- `<file>` is the path of the decl file from Y.
- The reason is for people: the last line of stderr of the require, else the last line of its stdout. It never decides.
- X and Y in the summary are absolute paths.

## Exit codes of aos decl

| Exit code | When |
|---|---|
| 0 | X fits Y: every require passed, no bad file, at least one file |
| 1 | X does not fit Y: a require failed, a file is bad, or Y has no decl file |
| 2 | Wrong use: no `--check`, no X or more than one, no `--spec`, an option not known. One line on stderr says so, then the usage |

## Details

### aos decl

- The usage line is `aos decl --check X --spec Y [--test] [-v]`. `--spec` without a value, an empty X or an empty Y is a usage error. A word starting with `-` that is not an option is a usage error too.
- Y is read at the time of the call; a require may change what X does but not Y.
- A summary line is always printed when the check ran (exit code 0 or 1); on a usage error nothing goes to stdout.

### Exit codes of aos decl

- The checker's own failure to start or a signal gives that code or 128+n, as for any program.
- `aos decl --check` run by a require is a sub-check: its exit code is that require's result like any other.
