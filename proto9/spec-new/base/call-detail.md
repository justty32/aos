This file contains the details of the branch "calling" of the base spec: edge cases of some of its rules; each section's heading is that rule's heading.

# base: details of calling

← [base](readme.md)

## One way to call

Whether an object accepts requests is told by what is there (a sock, or `.in` and `.out`; see "Two ways to send a request" in aos-spec/base/req), not by trying it. A sock left behind by a process that was killed still counts: a request to it cannot connect, and fails.

## Words that need the caller's side

- Only the first word after X is looked at. `aos exec X a b …` can reach `X/a/.exec`, never `X/a/b/.exec`.
- A subdomain further in that has such words is reached through the program attached by the domain above it.
- A program a spec fixes at a place further in is not reached by this routing: it is run by its own path. Example: the delivery program of aos-spec/agent/mail, `R/agent/mail/.exec`.
- When X has an exec metatable of its own, X is run with all the words, and its own program sees to them.
- The attached program is run as the exec metatable of `X/<domain>`: its `AOS_OBJ` is `X/<domain>`, the folder whose metatable was found (see "Who runs the metatable program" in main), not X.
- A domain's spec says which of its words need the caller's side and what its attached program does for them.

## help

Example: a level with the action words `ls` and `add` and one domain `a` under it prints three lines.

```
ls	list what is here
add	take one in
a	the domain a
```

- The sentence is one line with no TAB in it.
- The order of the lines is up to the level. A word with words of its own under it is listed once; its own `help` lists those.
- `help` takes no arguments.
- Levels answer `help`: the object, its domains and subdomains, and the names a domain's spec declares as levels. An action word is not a level, even when words follow it (`ctl`, `status`): it need not answer `help`, unless its own spec says it does, as `ext` does in aos-spec/base/ext.

## What is not called with words

A checker's `help`:

- It is `help` only when it is the single argument and has no `/` in it. To check a target named help, write the target with a `/`, for example `./help`.
- The lines say what the checker takes: its `<target>`, and each flag it has.
