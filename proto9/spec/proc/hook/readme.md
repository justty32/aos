This file is the aos hook interface: run a program when something happens; how to register, call, and block.

# hook: the hook interface

← [proc](../readme.md)

A hook is a program run when something happens; the event content is JSON, passed through stdin. It builds on "exec" in aos-spec/base, adding events, registration, and blocking. Registering, removing, and listing are all requests sent to the one that holds the hooks. There are two kinds of hooks: notify-only and blocking.

A domain that uses the hook interface defines its events in its own spec. This spec is for authors of those domain specs, implementers of these hook requests, and hook program authors.

## Why

When something happens, other programs often need to know or to block it. This spec defines one way to register, call, and block, which domains use instead of each defining their own.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | What a hook is and how it is called, which domain uses it and the word `hook`, events; register, remove, list; notify-only and blocking hooks; when a hook cannot be called |
| Details | [main-detail.md](main-detail.md) | Edge cases of several rules in main: `help` for a folder hook, a hook keeps no log, what `<target>` accepts, the order of notify-only hooks, what counts as cannot be called, the warning line |
| Implementation | [impl.md](impl.md) | Not required by the spec: the standard implementation's default timeout of a hook |
| Declaration | [decl.json](decl.json) | Read-only checks of the hook interface on X, the endpoint that holds the hooks of one domain (X/D, the other spelling of `R D hook`, so the requires write `hook ls` with no domain word): the lines of `hook ls`, `hook <event> ls` and `hook ls -a`, `hook help`, and refused calls that add nothing (a bad event id exit 2, `add` without an event, a name clash, a relative target, `-b` on an event not starting with `before_`). Adding, removing, notify and blocking calls are not asked |
| Declaration | [test/](test/hook.json) | The round trip on X, run only with `--test`: [hook.json](test/hook.json) runs `hook.sh EVENT [LEVEL WORD...] [-- FIRE WORD...]`, a generic script a level's own test can call: add, ls, rm, the hook ran (event, JSON, argv), notify order and timeout, blocking, cannot be called. Its header says how to call it |

Branches: none. Runnable files: none.
