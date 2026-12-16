This file contains main of the implementation spec, for every language: layout, sizes, names, errors and output, files a program writes, dependencies, checking, and comments.

# impl: main

← [impl](readme.md)

Exit code and request: see aos-spec/base/req. proc: see aos-spec/proc. `$AOS_HOME`: see aos-spec/base/home. Below, an entry is a file that is run, and a module is a file that other code imports or includes.

## Layout

### One folder per program

A program lives in one folder, together with the programs that ship with it. The folder holds the entries, the modules they share, and a `README.md` that says what the folder is and how to run it. Example: `proto9/aos` holds the entry `aos` and the modules `aos*.py`.

### Entries stay thin

An entry reads argv, stdin, and the environment, calls modules, prints the result, and returns the exit code. The work is in modules, so another entry can use it. Example: the entry `kernel` takes the calls; starting and stopping procs is in the module `kernlib`.

### One module, one job

A module does one job, and the first line of the file says which. When that sentence has to join unrelated things with "and", the module is two modules.

### Dependencies point one way

Modules form layers: entries on top, the modules of one domain below them, shared modules at the bottom. A module uses only modules below it. Nothing imports an entry, and no two modules import each other.

### Shared logic lives in one place

The same logic in two places goes into a shared module; do not write a second copy. Before writing a helper, search the folder for one that already does it. A review of a change asks whether it added a duplicate.

### Plan the files before writing

Before writing a new program or splitting an old one, write the list of files: each name, one sentence on its job, and which files it uses. A file whose sentence cannot be written is not a file yet. Each sentence then becomes the first line of its file.

## Sizes

### Code files stay within 300 lines

A code file over 300 lines should be split. A file you change must end within 300 lines; if it was already over, split it in the same change. Every line counts, including comments and blank lines.

### Lines stay within 200 characters

No line is over 200 characters. Do not get under the line limit with long lines: no statements joined on one line, no table packed into one line.

### Split code by job

Split a file by job, not in half by length. Move one group of functions that change together into a new module named after its job; the old file keeps what must be read first. Callers use the new module, and no copy stays behind.

Example: `aosargs.py` holds the words of a call, `aoslog.py` a proc's log, `aosserve.py` the serving side of a sock. None is named "part 2" of another.

### Documents stay within 4 KB and 8 KB

For the documents that sit with code (`README.md`, files under `docs/`): `README.md` within 4 KB, every other file within 8 KB. A file over the limit becomes a `README.md` plus a folder: the `README.md` keeps the intro and a table of the parts. Specs follow "Sizes" in aos-spec/spec.

## Names

### Names say the job

- Files and folders: lowercase English, with the family first so that related files sort together (`kernlib`, `kernreg`, `kernenv`).
- Commands that people type: words joined with `-` (`aos-boot`, `eca-usage`).
- Environment variables: uppercase with `_`; aos's own start with `AOS_`.
- Names inside code follow the language's own habit; see the language folder.

### Use the spec's words

A thing that a spec names keeps that name in code, in messages, and in file names. If the spec says proc id, the variable is `proc_id`, not `pid` or `handle`. One thing has one name everywhere.

## Errors and output

### Exit code 0 means success

Exit code 0 means everything is fine; anything else is a failure (see "Exit codes and frames" in aos-spec/base/req). A code that a spec gives a fixed meaning keeps only that meaning, for example 125 (see "Incomplete reply" in aos-spec/base/req). Each code a program uses is a named constant, defined once.

### Failure is explained in English

A failing program says why, in English. The spec it implements states where: a call to a proc explains on stdout (see "Unknown calls" in aos-spec/proc); the `aos` command prints one line on stderr (see "Its own output and exit code" in aos-spec/base).

The explanation names what failed, the value that caused it, and what to do instead. Example:

```
kernel exec --env: the value of X starts with "~", which the kernel does not expand; give the absolute path, e.g. $HOME/...; nothing was started
```

### All output is in English

Everything a program puts out is in English: messages, usage, logs, and text it writes into files.

### Check input where it comes in

Check argv, stdin, and files from outside once, at the place they come in, before anything is changed. A refused call changes nothing and says so. Code further in trusts what it is given.

### Expected failures are not crashes

A bad argument, a missing file, or a refused path gives an explanation and an exit code. A stack trace or an abort is only for a bug in the program itself.

### No silent fallback

When a program cannot do what was asked, it fails and says so. It does not quietly do something else, drop part of the input, or treat one special value as a different behavior.

### Values that may be secrets are not printed

A message names the variable or key and leaves out its value when the value may be a secret (an `--env` value, a token, a key).

## Files a program writes

### Replace, do not overwrite in place

To change a file that others read, write the new content to a temporary file in the same folder and rename it over the old one. A reader then sees the old file or the new one, never half of one.

### Write where the spec says

A program does not write into its own installed folder (see "Programs do not write into it" in aos-spec/base/home). A file that is only appended to has a limit (see "Write little, and nothing that grows forever" in aos-spec/proc).

## Dependencies

### Standard library first

Use the language's standard library where it does the job. Before writing a large piece yourself, look for an existing open-source one. A third-party library must have a license that fits this repo's MIT license (MIT, BSD, Apache), and the folder's `README.md` lists it with the reason.

## Checking

### Run it before handing it in

Run what you changed: at least one call that should succeed and one that should fail, and look at the exit code and the output of both. When the spec the program implements has a checker, run the checker too. The language folder adds the check for that language.

## Comments

### The first line says what the file is

The first line of every file is one sentence on what the file is (in a script, the line after `#!`). This line also keeps to "Lines stay within 200 characters": move what does not fit into the comments below. Change it when the file's job changes.

### Comments say why

A comment says why the code is written this way: a constraint, a trap, the rule it follows. It does not say who asked, when, or in which round of work; that is in git. Name a rule by its heading, for example `"Unknown calls" in aos-spec/proc`.
