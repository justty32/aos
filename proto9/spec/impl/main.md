This file contains main of the implementation spec for every language: layout, sizes, names, errors and output, written files, dependencies, checks, and comments.

# impl: main

← [impl](readme.md)

Exit code and request: see aos-spec/base/req. proc: see aos-spec/proc. `$AOS_HOME`: see aos-spec/base/home. Below, an entry is a runnable file; a module is a file other code imports or includes.

## Layout

### One folder per program

Keep a program and its bundled programs in one folder, with entries, shared modules, and a `README.md` explaining the folder and how to run it. Example: `proto9/lib/base/cmd` holds the entry `aos` and modules `aos*.py`. With many programs, lay out their folders as the spec's folders are laid out: the code for the spec `spec/<path>` lives in `lib/<the same path>` (`spec/agent/eca/` → `lib/agent/eca/`), so a spec's code is found without a table.

### Entries stay thin

An entry reads argv, stdin, and env, calls modules, prints results, and returns an exit code. Put the work in modules so other entries can reuse it. Example: the entry `kernel` accepts calls; the module `kernlib` starts and stops procs.

### One module, one job

A module does one job, stated in its first line. If that sentence needs "and" to join unrelated jobs, split the module.

### Dependencies point one way

Layer modules: entries on top, domain modules below, shared modules at the bottom. A module uses only lower layers. Nothing imports an entry; no two modules import each other. A plug is above its host: the host names no plug, each plug declares itself in a constant, and the module on top puts the host and its plugs together.

### Shared logic lives in one place

Move duplicated logic into a shared module; do not copy it. Before writing a helper, search the folder for an existing one. Reviews check for new duplicates.

### Plan the files before writing

Before writing a program or splitting one, list each file, its job in one sentence, and its dependencies. A file without such a sentence is not ready to exist. Use each sentence as its file's first line.

## Sizes

### Code files stay within 900 lines and 24 KB

Agents, not people, read code, so a code file may be three times the size of a document people read. Code files over 900 lines or 24 KB should be split. Every file changed must end within 900 lines and 24 KB; split an already oversized file in the same change. Count all lines and bytes, including comments and blanks.

### Lines stay within 200 characters

Keep every line within 200 characters. Do not evade the line limit by joining statements or packing tables onto one line.

### Split code by job

Split by job, not length. Move functions that change together into a module named for their job, leaving what must be read first in the old file. Update callers and leave no copy behind.

Example: `aos_args.py` holds call words, `aos_log.py` a proc's log, `aos_serve.py` the sock's serving side. None is another file's "part 2".

### Documents people read stay within 4 KB and 8 KB

For documents beside code (`README.md`, files under `docs/`): a document people read (Chinese) keeps `README.md` within 4 KB and other files within 8 KB, with no exceptions. A document only agents read (English) may be three times that: `README.md` 12 KB, other files 24 KB. An oversized file becomes a `README.md` plus a folder; keep the intro and a table of parts in `README.md`. Specs follow "Sizes" in aos-spec/spec.

## Names

### Names say the job

- Files and folders: lowercase English, family prefix first so related files sort together (`kernlib`, `kernreg`, `kernenv`).
- Commands people type: hyphenated words starting with `aos-` (`aos-boot`, `aos-eca-usage`).
- Environment variables: uppercase with `_`; aos variables start with `AOS_`.
- Code names follow language conventions; see the language folder.

### Use the spec's words

Keep spec names in code, messages, and file names. If the spec says proc id, use `proc_id`, not `pid` or `handle`. Use one name for one thing everywhere.

## Errors and output

### Exit code 0 means success

Exit code 0 means success; anything else means failure (see "Exit codes and frames" in aos-spec/base/req). A code a spec gives a fixed meaning keeps only that meaning, for example 125 (see "Incomplete reply" in aos-spec/base/req). Define every exit code used as a named constant, once.

### Failure is explained in English

Explain failures in English, in the place the implemented spec states: proc calls use stdout (see "Unknown calls" in aos-spec/proc); `aos` prints one line on stderr (see "Its own output and exit code" in aos-spec/base).

Name what failed, the value causing it, and what to do instead. Example:

```
kernel set: w is running: stop it first ("kernel kill w" or "kernel sleep w"); nothing was changed
```

### All output is in English

Use English for all output: messages, usage, logs, and text written to files.

### Check input where it comes in

Validate external argv, stdin, and files once at entry, before changing anything. Refused calls change nothing and say so. Internal code trusts validated input.

### JSON from outside is at most 100 deep

Refuse JSON that comes from outside aos when it is nested more than 100 levels (each object and array is one), at the entry, in the place's own way for JSON it cannot read, with the words `nested more than 100 deep`. Outside means: stdin of a call, a letter, an llm's reply, a tool's description, what a hook prints, files of the source and settings, a web request. Python: `aos_json.loads` in `lib/base`.

- Why: a parser may read 100000 levels, but written back with an indent such a value grows with the square of its depth (40 KB becomes 400 MB), and code that walks it by recursion fails.
- What aos wraps around an accepted value does not count: arguments 100 deep are taken from a reply, where they are 3 levels down.
- Do not check again what aos itself wrote: the event a hook gets, the request an llm gets, what an instance keeps. A kept file that is deeper, from before this rule, is read as it is; one that cannot be read at all follows "Carrying on after a new install" in aos-spec/proc/updatable.

### Expected failures are not crashes

Bad arguments, missing files, and refused paths produce explanations and exit codes. Reserve stack traces and aborts for program bugs.

### No silent fallback

If a program cannot do what was asked, fail and explain. Do not silently substitute another action, drop input, or give a special value a different behavior.

### Values that may be secrets are not printed

Name variables or keys without printing potentially secret values (`--env` values, tokens, keys).

## Files a program writes

### Replace, do not overwrite in place

To update a file others read, write a temporary file in the same folder, then rename it over the old file. Readers see either complete version, never a partial one.

### Write where the spec says

Programs do not write into their installed folder (see "Programs do not write into it" in aos-spec/base/home). Append-only files have limits (see "Write little, and nothing that grows forever" in aos-spec/proc).

## Dependencies

### Standard library first

Use the language's standard library when suitable. Before writing substantial code, look for an existing open-source library. Third-party licenses must fit this repo's MIT license (MIT, BSD, Apache); list dependencies and reasons in the folder's `README.md`.

## Checking

### Run it before handing it in

Run changed code with at least one successful and one failing call. Inspect both exit codes and outputs. Run the implemented spec's checker if one exists. The language folder adds language-specific checks.

## Comments

### The first line says what the file is

Start every file with one sentence describing it (after `#!` in scripts). Keep it within "Lines stay within 200 characters"; move excess detail to later comments. Update it when the file's job changes.

### Comments say why

Explain constraints, traps, or rules behind the code, not who requested it, when, or in which work round; git records that. Cite rules by heading, for example `"Unknown calls" in aos-spec/proc`.
