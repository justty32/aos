This file contains main of the interface checker spec, the part on kind and the promise: `kind`, how C recognizes a kind, a kind name as the interface, and which calls C itself makes on a target.

# check: main (kind and the promise)

← [check](readme.md)

C, `check`, `<interface>`, "The answer", "Waiting too long is cannot tell", "env when running the interface side": see [main.md](main.md). "The shape of a rule", `readonly`: see [main-rules.md](main-rules.md). A, the five rules, `"callable"`: see aos-spec/base/iface. Request, "Incomplete reply": see aos-spec/base/req. exec: see aos-spec/base. The list in the instance: see aos-spec/base/ext.

## kind

`kind`: the kinds of object C itself knows, how it recognizes each, and what it calls once it has recognized one.

`kind ls`: one kind per line:

```
name TAB how it is recognized TAB call TAB call…
```

- Name: what this kind is called, for example `proc` or `agent`. It uses the same characters as a rule name.
- How it is recognized: one sentence in English (no TAB, no newline), written for people and AI. It must say what C looks at before calling (which files are there, whether target must first be another kind) and when C does not call. The form is free; each implementation writes its own.
- Call: from the third column on, one call per column, written like an entry of `readonly`. When asked about this kind, these are the most C does on target, including the calls it makes when it first recognizes another kind. A kind that calls nothing has only the first two columns.

C knows some kinds from the start: `kind ls` is not empty. What `kind ls` lists are C's own kinds; what is not there, C does not know.

## How C recognizes a kind

To tell whether target is of a kind, C looks at the registration first, and at the actual thing only when it is not registered.

- Registration is the list in target's instance (see "The list in the instance" in aos-spec/base/ext). Looking at it only reads files; it is not a call (see "The promise").
- When looking at the actual thing, how to recognize it (which calls, what counts as being one) is up to each implementation. It must be written in the "how it is recognized" column, so it can be seen from outside.

## kind has no add or rm

How `add` and `rm` of `kind` are written is not defined: they answer "not supported" per "The shape of a rule". To make C call one thing less, use `readonly rm`.

## A kind name as the interface

The `<interface>` of `check` can be a kind name: an absolute path is an object A, per "check"; anything else is a name on `kind ls`.

- Given a kind name, C judges with its own way of recognizing whether target is of this kind. There is no object A, and the five rules of aos-spec/base/iface are not used. The answer follows "The answer".
- A name that is not on `kind ls`: `error: …`, listing the kinds there are.
- C's calls on target count within T (see "Waiting too long is cannot tell").
- Not reaching target also counts as "cannot tell", not as a mismatch: it cannot connect, or the reply is incomplete (the 125 of "Incomplete reply" in aos-spec/base/req).

## The promise

During `check`, C itself makes only one sort of call on target: a call that `kind ls` lists for the kind asked about this time, and that is also on `readonly`. It makes no other call.

- A call listed for the kind but not on `readonly` is not made. When C cannot judge without it, C answers "cannot tell" (`error: …`), saying which entry is missing.
- Only looking at files is not a call and need not be listed: whether something is there, what sort of file it is, listing a folder, reading a file. What C looks at is written in the "how it is recognized" column.
- Each kind states whether its calls are requests sent to target (see "What a request is" in aos-spec/base/req) or runs of target (see "exec" in aos-spec/base), also in the "how it is recognized" column. C knows only these two, does as written, and does not choose by itself.
- When C runs target, the env follows "env when running the interface side": it does not carry those two variables.

## The promise covers only C's own kinds

When `<interface>` is an object A, C does what aos-spec/base/iface says: it reads the `.aosm` on the interface side and the iface domain's meta it points to, runs the executable files on the interface side, writes to the writable files on the interface side, and compares layouts (`"callable"` only looks; it never calls). C itself only looks at target's files and makes no call on target.

- What a program on the interface side does to target, C cannot see; it is outside the promise. Do not `check` with an interface you do not trust.
- So whether a `check` is within the promise depends on `<interface>`: with a name on `kind ls`, it is; with a path, the only promise is that C itself does not call.
