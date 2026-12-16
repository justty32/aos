This file is the aos interface checker spec: judging whether a target matches an interface, calls, answers, and constraints while judging.

# check: interface checker

← [iface](../readme.md)

An interface checker answers whether target matches an interface. Call `check` to get `ok`, mismatch reasons, or `error:`; a timeout means "cannot tell". The checker exposes its decision rules: `rules` lists rule kinds, `readonly` lists calls considered read-only, and `kind` lists known object kinds and their calls. It calls target only with calls on both lists.

Read this if you build or call an interface checker.

## Why

The interface spec defines how A judges target, not the external behavior of a program applying those rules or its actions on running targets. Shared calls and answers allow checker implementations to be replaced. Exposing target calls lets callers check without changing the target.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Role, program or proc, calls, `check`, answers, timeouts, checking versus testing, env, interface side |
| Main | [main-rules.md](main-rules.md) | Rule forms, `rules`, `readonly`, and read-only meaning |
| Main | [main-kind.md](main-kind.md) | `kind`, kind names as interfaces, and the promise about C's target calls |
| Implementation | [impl.md](impl.md) | Not required by the spec: standard default T, the timeout for one `check` |

Runnable files: none.
