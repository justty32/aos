This file is the aos interface checker spec: the thing that judges whether a target matches an interface, how it is called, how it answers, and what it keeps to while judging.

# check: interface checker

← [iface](../readme.md)

The interface checker is the thing that judges: someone asks whether target matches an interface; it judges, and it answers. `check` asks it; the answer is `ok`, the reasons for a mismatch, or `error:`, and waiting too long counts as "cannot tell". The checker shows what it goes by: `rules` lists its kinds of rules, `readonly` the calls it takes as read-only, and `kind` the kinds of object it knows and what it calls on each. On a target it makes only calls that are on both lists.

Read this if you build an interface checker or ask one.

## Why

The interface spec says how an object A judges a target, not what the thing that runs those rules looks like from outside, nor what it may do to a target that is running. This spec fixes how the checker is called and how it answers, so another implementation can take its place with the calls unchanged. It also makes the checker show what it will call on a target, so that asking changes nothing.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Role (what the interface checker is, a program or a proc, how it is called) and check and answers (`check`, the answer, waiting too long, `timeout`, checking and testing, env, the interface side) |
| Main | [main-rules.md](main-rules.md) | Rules: the shape every kind of rule has, `rules`, `readonly` and what read-only means |
| Main | [main-kind.md](main-kind.md) | `kind`, a kind name as the interface, and the promise: which calls the checker itself makes on a target |
| Implementation | [impl.md](impl.md) | Not required by the spec: the standard implementation's default for T, how long one `check` waits |

Runnable files: none.
