This file covers the branch "Programs to run later" of the request spec: a program registered with some side first and run by that side once each time it is needed, written as `<target> [argv...]`; how words with `$` are replaced, how to write it when registered by a request and when written in a file, a registered program is always run, and how failures are told apart. Details are in later-detail.md.

# req: programs to run later

← [req](readme.md)

exec, executable file, and "File names and lookup": see aos-spec/base. `aos req` and the exit codes it gives itself: see "aos req" and "When aos req fails" in aos-spec/base. Requests and "No falling back between run and request": see [main.md](main.md). "The first line": see [main-detail.md](main-detail.md). Below, R is the side that takes such a program and runs it later.

## Programs to run later

Some programs are not run when they are registered: they are registered with R first, and R runs them once each time it needs them. Examples: a program to run each time something happens, or each time a moment comes. Such a program is written as a string of words; the first is target and the rest are argv:

```
<target> [argv...]
```

- Each time R needs it, R runs it once itself (see "exec" in aos-spec/base): env, cwd, and permissions are R's, and the process started counts as part of R.
- target is the program to run: an executable file, or a folder with an exec metatable found per "File names and lookup" in aos-spec/base.
- argv is passed unchanged on every run. Words R adds itself go after the registered argv.
- Each spec says which of its places follow these rules. What goes on stdin, how stdout is read, which env variables are added, and how long to wait are also set by the spec of that place.

## Words with $

A name uses only English letters, digits, and `_`, and does not start with a digit. Words with `$` in target and argv are of four kinds:

| Shape | What happens | Example |
|---|---|---|
| The whole word is `$name`, or it starts with `$name/`, and the name starts with `AOS_` | Replaced: that part becomes the value of this name in R's env | `$AOS_HOME/bin/aos` |
| The same shape, but the name does not start with `AOS_` | Not replaced; the line cannot be called (see "Cannot be called, and ran and failed") | `$HOME/x`, `$USER` |
| The whole word is `$$name`, or it starts with `$$name/` | The escape: it stands for the same text with one `$` less, not replaced further | `$$ARGS` gives `$ARGS`, `$$HOME/x` gives `$HOME/x` |
| Anything else | An ordinary word, taken literally, every `$` kept | `$1`, `a$B`, `a$$B`, `$$`, `$$1`, `${B}`, `$B.txt` |

- The replacement happens at the moment of each run. What is stored is the unreplaced form (`$$ARGS` is stored and listed as `$$ARGS`).
- A replaced word is taken as written: the path is not tidied first, for example `..` is not collapsed.
- Only the one name at the start is replaced, and only once. This does not mimic the shell.
- The escape is for argv. A target of that shape stands for text starting with `$`, which is not an absolute path.
- If target is still not an absolute path after replacement, the line cannot be called.

## Registered by a request

When registering is a request (for example `set` or `add` at some level), target and argv are the words in that request's argv, one argument per word.

- When the action has flags of its own: to pass argv, write `--` before target. The first word after `--` is target and all the rest are argv; R does not parse them.
- When the action has no flags of its own: everything after target is argv, and no `--` is needed.
- target accepts only an absolute path, or a replaced word.
- A word of the not-replaced kind (for example `$HOME/x`) in target or argv is rejected at once: exit code 2, an English explanation on stdout, and nothing is registered.
- Whether registering checks that target exists and can run is set by the spec of that place.

## Written in a file

Such a program may also be written in a file R reads.

- As one line of text: split it into words the way the accepting side reads in "The first line". Only after splitting are words replaced per "Words with $".
- As JSON: an array of strings, one word per item.
- A target written in a file may be a relative path, counted from the folder holding that file. argv is not treated as paths and is left alone.
- A replaced word is not a relative path and is not joined to the folder holding the file.

## A registered program is always run

R does one thing with a registered program: it runs it. R does not send a request in its place. To use a request, register a program that sends requests.

- A run: `/home/u/tools/disk-check --warn 90`.
- A request: `$AOS_HOME/bin/aos req /abs/N a b`. This is still a run: what runs is `aos`, which sends the request to the endpoint `/abs/N`, strips the frames, and uses the end frame's exit code as its own (see "aos req" in aos-spec/base).
- No falling back (see "No falling back between run and request" in main.md): if the line cannot be run, R does not send a request to target instead; if `aos req` cannot connect, nothing is run instead.

## Cannot be called, and ran and failed

Failures come in three layers:

| Layer | What it is | How it counts |
|---|---|---|
| Cannot be called | The line never started at all, for example target is absent, cannot run, or a name to replace is not in env | R explains in English which word and why. What happens next is set by the spec of that place |
| Ran, but the request did not get through | What ran is a program that sends requests, and the other side does not accept requests, cannot be connected to, or did not finish its reply: `aos req` returns 127, 126, or 125, with the explanation on its stderr | It ran and failed; this is not "cannot be called" |
| Ran to the end | The program ran until it ended | The exit code is read per the interface of that place |

- The last two layers cannot be told apart by exit code alone: the program run may itself return 126. R does not guess.
- Who gets stderr is set by the spec of that place.

What counts as "cannot be called" is listed in the details.

## Timeout and cancel

On a timeout or a cancel, R kills the whole group of processes it started. This counts as ran and failed, not as "cannot be called".
