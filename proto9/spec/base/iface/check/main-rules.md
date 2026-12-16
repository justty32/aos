This file contains main of the interface checker spec on rules: their shared form, `rules`, and `readonly` entries, actions, and meaning.

# check: main (rules)

← [check](readme.md)

C, `check`, `timeout`: see [main.md](main.md). `kind`: see [main-kind.md](main-kind.md). Endpoint, argv: see aos-spec/base/req.

## The shape of a rule

C uses rules when judging. Each kind of rule has a name and the same inspection and editing form:

```
C iface <rule name> ls
C iface <rule name> add <…>
C iface <rule name> rm <…>
```

- `ls` lists current entries, one per line with TAB-separated columns defined by that kind. If empty, print nothing and return exit code 0.
- `add` adds one entry; `rm` removes one. Each kind defines `<…>`. On success, return 0 with empty stdout.
- `ls` is required. Unsupported `add` or `rm` returns a non-zero exit code and an English explanation on stdout.
- Successful changes apply to the next `check` and `ls` and persist across restarts or subsequent runs. Storage is up to the implementation.
- Internal storage, including whether a table exists at all, is unspecified. The promise is only that `ls` shows the rules C currently uses.
- Anyone who can call C can `add` and `rm`. The exit code indicates success; failures are explained in English on stdout.

## rules

`rules`: list rule kinds, one per line: name TAB supported actions (`ls` or `ls,add,rm`, comma-separated) TAB one English sentence.

- Names use only lowercase English letters, digits, and `-`, excluding `check`, `rules`, and `timeout`.
- `timeout` is a setting, not a rule, so omit it.
- A new rule kind adds a name in the shared form, defining its columns and `add` and `rm` syntax. Readers may ignore unknown names.

## readonly

`readonly`: calls C considers read-only.

Each entry is an entire argv following the endpoint (domain, then subcommand), with at least one word. Examples: `state`, `kernel ls -l`, `agent history ls`.

- Words cannot contain spaces, TABs, or newlines: `readonly ls` separates words with single spaces and could not represent such a word.
- Compare entries word by word; `agent goal` does not include `agent goal set`.
- Calls with variable arguments (for example `agent tools get <name>`) cannot be represented.
- Calls without argv cannot be represented.

## readonly ls, add, rm

- `readonly ls`: one argv per line, words separated by single spaces.
- `readonly add <argv...>`, `readonly rm <argv...>`: everything after the action is the call; no quotes needed.
- Adding an existing entry or removing an absent one returns a non-zero exit code and an English explanation on stdout.

## What read-only means

A read-only call:

- Makes no externally visible changes: it starts or stops nothing, accepts no message, calls no llm, changes no setting, and writes none of the other side's data.
- Returns immediately without waiting for anyone else to act.
- Gives the same result when called again, if nothing else changed in between.

The other side running a program or touching its own scratch files to answer does not count as a change.

## C does not verify readonly

C cannot verify that added calls are read-only. The spec does not forbid adding a modifying call; whoever adds it is responsible.

This guards only against mistakes. Enforce restrictions through the runtime environment.

## readonly is not what C calls

A `readonly` entry only states that C considers the call read-only. "kind" defines which targets C calls and with what words.

Another checker or interface-side program may query `readonly ls` to use the same list. Not doing so is not an error.
