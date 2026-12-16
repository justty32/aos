This file contains main of the interface checker spec, the part on rules: the shape every kind of rule has, `rules`, and `readonly` (its entries, `ls`, `add`, `rm`, what read-only means).

# check: main (rules)

← [check](readme.md)

C, `check`, `timeout`: see [main.md](main.md). `kind`: see [main-kind.md](main-kind.md). Endpoint, argv: see aos-spec/base/req.

## The shape of a rule

Rules are what C goes by while judging. There are several kinds, each with a name. Every kind is seen and changed in the same shape:

```
C iface <rule name> ls
C iface <rule name> add <…>
C iface <rule name> rm <…>
```

- `ls` lists what this kind holds now, one per line, columns separated by TAB; which columns is up to that kind. With none, it prints nothing and returns exit code 0.
- `add` adds one and `rm` removes one; how `<…>` is written is up to that kind. On success, exit code 0 and nothing on stdout.
- `ls` is required. `add` and `rm` may be unsupported: then the exit code is non-zero and stdout says in English that this checker does not support it.
- After `add` or `rm` succeeds, the next `check` and `ls` go by the new state. After C stops and starts again, or the next time it is run, it still holds. How it is stored is implementation.
- How it is stored inside, and whether it is a table at all, is not covered. Only this is promised: what `ls` prints is what C goes by now.
- Anyone who can call C can `add` and `rm`. Success or failure is told by the exit code; on failure, stdout explains in English.

## rules

`rules`: lists the kinds of rules this checker has, one per line: rule name TAB supported actions (`ls`, or `ls,add,rm`, separated by commas) TAB one sentence in English.

- A rule name uses only lowercase English letters, digits, and `-`. It cannot be `check`, `rules`, or `timeout`.
- `timeout` is a setting, not a rule; it is not listed by `rules`.
- A new kind of rule is one more name in the shape above, with its columns and how its `add` and `rm` are written. A reader may ignore a rule name it does not know.

## readonly

`readonly`: the calls C takes as read-only.

One entry is one call, written as the whole argv that follows the endpoint (the domain first, then the subcommand), at least one word. Examples: `state`, `kernel ls -l`, `agent history ls`.

- A word contains no space, TAB, or newline: `readonly ls` prints one entry per line with one space between words, and could not write such a word.
- Entries are compared word by word: having `agent goal` does not mean `agent goal set` is there too.
- A call with an argument that varies (for example `agent tools get <name>`) cannot be written.
- A call with no argv cannot be written.

## readonly ls, add, rm

- `readonly ls`: one entry per line, that argv, one space between words.
- `readonly add <argv...>`, `readonly rm <argv...>`: everything after `add` or `rm` is the call; no quotes are needed.
- Adding an entry that is already there, or removing one that is not: non-zero exit code, and stdout explains in English.

## What read-only means

A read-only call:

- Does not change anything of the other side that people can see: it does not start or stop anything, takes in no message, calls no llm, changes no setting, and writes none of the other side's data.
- Returns right away, without waiting for anyone else to do something.
- Gives the same result when called again.

The other side running a program or touching its own scratch files in order to answer does not count as a change.

## C does not verify readonly

C does not verify that an added call really is read-only; it cannot. The spec does not stop anyone from adding a call that does change things; whoever adds it is responsible.

This only guards against mistakes. To really stop such calls, use the runtime environment.

## readonly is not what C calls

An entry on `readonly` only says "C takes calling this as read-only". Whom C actually calls, and with which calls, is in "kind".

Another checker, or a program on the interface side, that wants to go by the same list can ask `readonly ls` itself. Not asking is not an error.
