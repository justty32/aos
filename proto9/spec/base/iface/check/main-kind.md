This file contains main of the interface checker spec on kind and the promise: recognizing kinds, using kind names as interfaces, and calls C makes on targets.

# check: main (kind and the promise)

← [check](readme.md)

C, `check`, `<interface>`, "The answer", "Waiting too long is cannot tell", "env when running the interface side": see [main.md](main.md). "The shape of a rule", `readonly`: see [main-rules.md](main-rules.md). A, the five rules, `"callable"`: see aos-spec/base/iface. Request, "Incomplete reply": see aos-spec/base/req. exec: see aos-spec/base. The list in the instance: see aos-spec/base/ext.

## kind

`kind`: object kinds C knows, how it recognizes them, and the calls it makes for each.

`kind ls`: one kind per line:

```
name TAB how it is recognized TAB call TAB call…
```

- Name: the kind's name, for example `proc` or `agent`, using the same characters as rule names.
- How it is recognized: one English sentence without TABs or newlines, for people and AI. State what C inspects before calling (required files, other kinds target must match) and when it makes no call. Each implementation chooses its own form.
- Call: from the third column onward, one call per column, formatted as a `readonly` entry. These are the most C may call on target when asked about this kind, including calls to recognize prerequisite kinds. A kind making no calls has only two columns.

C knows some kinds initially, so `kind ls` is nonempty. It lists C's own kinds; C knows no others.

## How C recognizes a kind

Check registration first. Inspect actual behavior only if target is not registered as that kind.

- Registration is the list in target's instance (see "The list in the instance" in aos-spec/base/ext). Reading it is file access, not a call (see "The promise").
- Each implementation chooses how to recognize actual behavior: calls and matching criteria. State these in the recognition column so they are visible externally.

## kind has no add or rm

`kind` has no defined `add` or `rm` syntax; both answer "not supported" per "The shape of a rule". Use `readonly rm` to prevent a call.

## A kind name as the interface

`check` accepts a kind name as `<interface>`: absolute paths identify object A per "check"; anything else identifies a name on `kind ls`.

- For a kind name, use C's own recognition method. There is no object A, and the five rules of aos-spec/base/iface do not apply. Answer per "The answer".
- For an unknown kind, answer `error: …` and list known kinds.
- Include C's target calls within T (see "Waiting too long is cannot tell").
- An unreachable target is "cannot tell", not a mismatch: connection failure or an incomplete reply (125 in "Incomplete reply" in aos-spec/base/req).

## The promise

During `check`, C itself calls target only with calls listed both for the requested kind in `kind ls` and in `readonly`.

- Do not make a kind-listed call absent from `readonly`. If judgment requires it, answer "cannot tell" (`error: …`) and name the missing entry.
- File inspection is not a call and needs no entry: existence and type checks, folder listings, file reads. Describe inspected files in the recognition column.
- Each kind also states in that column whether calls are requests to target (see "What a request is" in aos-spec/base/req) or runs of target (see "exec" in aos-spec/base). C supports only these two and follows the stated form without choosing for itself.
- When running target, follow "env when running the interface side": omit those two variables.

## The promise covers only C's own kinds

For object A as `<interface>`, follow aos-spec/base/iface: read the interface-side `.aosm` and referenced iface meta, run its executables, write to its writable files, and compare layouts (`"callable"` only inspects, never calls). C itself only inspects target's files; it makes no call on target.

- Interface-side programs' actions on target are invisible to C and outside the promise. Do not `check` with an untrusted interface.
- The promise therefore depends on `<interface>`: a `kind ls` name is covered; for a path, only C's own lack of target calls is promised.
