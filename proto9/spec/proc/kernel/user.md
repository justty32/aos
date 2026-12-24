This file covers the "user" branch of the kernel spec: `K/kernel/user.json`, where whoever sets a tree up names the user node and who answers there, and the env a proc gets from it.

# kernel: user.json

← [kernel](readme.md)

K is the kernel's root. What the user node is, and doors: see aos-spec/agent/attention. `--env`: see [exec.md](exec.md).

## The file

`K/kernel/user.json`, written by hand. Every key is optional:

```
{"node": "kernel/procs/user", "answers": "user",
 "procs": {"helper": {"node": "/abs/user/attention/door/helper", "answers": "ops-bot"}}}
```

| Key | Value |
|---|---|
| `node` | The user node, or a door to it: an absolute path, or one relative to K. `~` is not expanded |
| `answers` | Who answers there: one line of 1 to 100 characters, no control characters. `user` means the user |
| `procs` | proc id → `{"node", "answers"}`, for that proc only |

The kernel guesses nothing: it does not look for a node or check that the path exists.

## What a proc gets

- `AOS_USER_KERNEL`: the first of the proc's `procs` entry's `node`, its `--env`, the file's `node`, and what the kernel itself inherited. The entry comes first because `--env` cannot be changed after `exec`: a proc is pointed elsewhere by editing the file, then `kill` and `start`.
- `AOS_USER_ANSWERS`: the entry's `answers`, else the file's, else not set. An inherited value is removed, and `--env` may not give it. It is what the node reads ("Who answers" in aos-spec/agent/attention/main-user-who).
- Both are given over a namespace list's `env` filter, as `AOS_KERNEL` is.
- Without the file, a proc's env is as if there were no such feature, except that `AOS_USER_ANSWERS` is never passed on.

The file is read at every start of a proc (`exec`, `start`, `wake`, the kernel starting again); a running proc is not changed.

## Written wrong

A file that is not this (bad JSON, an unknown key, a wrong type, not a regular file, unreadable, too large): the proc is not started, and one English line names the file and the key. Fix it and `start`.

## An agent that carries a kernel

It gives its own file's top `node` (not a `procs` entry) to its tools as `AOS_USER_KERNEL`, read each time. A file written wrong stops no tool: the node is left out and the log warns once.

## Details

- `rename` does not touch the file: a `procs` entry stays under the old id and no longer applies, until it is edited.
- Nor does a copy (`aos-fork`, `exec --like`): the copy has a new id, so it gets no `procs` entry. In the top tree a node with no `answers` counts as the user: when copies of a node that is not the user are made, write `answers` at the top of the file, and `user` in the entry of the user's own node.
- A copied asker has a new root, so its parent's door refuses it: make it a door of its own.
