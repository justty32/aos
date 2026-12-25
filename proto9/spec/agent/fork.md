This file specifies how `aos-fork` makes a new agent from another agent's saved state.

# agent: fork

← [agent](readme.md)

`exec --stopped`, `--like`, `--staging`, `rename`, and `start`: see aos-spec/proc/kernel. K is the kernel that will hold the child, ID is the parent proc id, and NEW is the child proc id.

## `aos-fork`

```
aos-fork K ID NEW [--finished] [--cwd DIR] [--recap FILE] [--apply] [--start]
```

K is a kernel endpoint as accepted by `aos req`. ID must name an FSM or eca agent that K started with `exec`, or be `.` (see "Into the agent's own kernel"). NEW follows the kernel's proc id rules and is at most 56 characters. `--start` requires `--apply`.

Find ID's instance in K's proc listing and copy from one read of its `agent/save.json`. Never write to or pause the parent.

## Refusals

Without `--finished`, both `groups` and `inbox` must be empty or absent. Otherwise return exit code 1 and print `<ID> has open rounds or queued messages: wait, or give --finished to leave them out`, with the parent's id in place of `<ID>`.

Treat the parent as eca if its source declares `eca` or its instance's `meta.json` lists `eca` in `ext`. Without `--recap FILE`, refuse an eca parent with exit code 1 and print `eca agents need --recap FILE: a CLI conversation cannot be copied`.

If K lies in a shut-in instance as seen by the caller, refuse with exit code 1 before asking K anything: the agent inside controls the folder where the child's files would be written. A caller inside that box is not refused.

If ID is shut in as seen by the caller, refuse with exit code 1 when a file to read there leads out of ID's instance.

## Finished rounds only

With `--finished`, leave out of the copied history each entry that a saved group lists in `added` (the round running, and stopped, parked, or yielded ones), as `agent ctl cancel` would. Do not copy the messages in `inbox`. Do this before `--recap` and before copying media.

If `groups` does not say which entries are open (it is not an array of objects, or an `added` is not an array of places in the history), return exit code 1 and write nothing.

- An agent forking itself needs this: its tool call is in an open round.
- A setting changed during the open round (tools, hooks, llm, system) is copied as it is in the save.
- A summary that compact wrote during an open round is copied whole, even if it tells of that round.

## Into the agent's own kernel

If ID is `.`, the parent is the agent at K itself, and K must also carry the kernel domain (see as-kernel in aos-spec/proc/kernel). The child is then a proc under the parent, not next to it. Only K is asked, so this also works for a shut-in agent that cannot reach the kernel that started it, if the tool can send requests: an eca's CLI can, a shut-in agent's `shell` tool cannot (see aos-spec/proc/ns).

The parent's id is the last component of K's path, its source `K src`, its cwd `K cwd`. A cwd that is K's own instance counts as not given. If it is a folder below, refuse with exit code 1 unless `--cwd DIR` is given.

On apply, ask for `kernel exec --stopped --staging --name NEW.forking [--cwd <cwd>] <source>` instead of `--like`. The parent's `--env` and `--ns` are not given again: the child inherits the env of the parent's process and, if shut in, runs in the same box. If the parent has a log (see "Finding the file" in aos-spec/proc/log), add `--log` with its name; if not, the child has none.

## Preview

Without `--apply`, write nothing, return exit code 0, and print one line per fact: what would be copied and reset, the history entry and media file counts, the timers kept, the tools, hooks, and ext names that differ from the originals, and paths into the parent's instance. A hook's omitted default time limit is no difference. With `--finished`, also print how many history entries and queued messages are left out.

For an eca parent, also print:

```
history: replaced by the recap for a fresh CLI conversation
eca: claude memory and guard settings copied, session not copied
```

## Apply and start

With `--apply`, unless ID is `.`, ask K for `kernel exec --stopped --like ID --staging --name NEW.forking`, adding `--cwd DIR` if given, and `--boot-behavior wake` if the parent has `always`, without `--start`. Write the child's files in that instance. Then ask K for `kernel rename NEW.forking NEW`, which clears staging. Print NEW on success.

If NEW is taken or staging is refused, report the error and return exit code 1. If a later step up to the rename fails, do the same and leave `NEW.forking` unstartable.

With `--start`, ask K for `kernel start NEW` after the rename. If that fails, report it with exit code 1; NEW stays.

## What the child keeps

| Part | Child state |
|---|---|
| System and history | Copy `system` and `history`, including summaries, unless `--recap` replaces the history. With `--finished`, leave out the entries of open rounds. |
| Model and settings | Copy `llm`, `llm_timeout`, `tools`, `descs`, `hooks`, `original`, and saved extension keys except those reset below. |
| Ext lists | If exts were added or removed since the parent's first start, copy the parent's list in the instance (see "The list in the instance" in aos-spec/base/ext) at the endpoint, `agent`, and `eca` levels. |
| Cwd | Copy `cwd_set` unless `--cwd DIR` is given. With that flag, drop `cwd_set` so the kernel's cwd takes effect. |
| Message numbering | Copy `n` so new message ids continue from the saved counter. |
| Usage and messages | Reset `usage` as for a fresh agent. Set `groups`, `inbox`, `known`, `answers`, and `heard` to empty. |
| Goal, mail, and log | Do not copy the goal, mailbox, or log; the description of `goal_done` holds no goal in the child. |
| Other files | Under `agent/`, write only `save.json`, the ext list, and the media and timer files described here. |

Reset `usage` to `{"last": null, "calls": 0, "known": 0, "in": 0, "out": 0}`. In `agent/save.json`, record `"forked": {"from": "<ID>", "at": "<fork time, ISO UTC>"}`. Keep this record across saves and restarts.

## Media

For each `media` path in copied history that points inside the parent's `agent/media/`, copy the file under the child's `agent/media/` at the same relative path. Write the path at the child's final endpoint, not its staging endpoint, in the copied history. Do not copy unreferenced media.

## Timers

Keep only periodic timers in the child's `agent/timer/list.json`, with the same `n`. For each, set `last` to `null`, `cannot_call` to `false`, and `next` to the first time on its schedule grid strictly after the fork time. Do not copy one-shot timers. Keep `removed`: source timers taken out with `timer rm` stay out (see aos-spec/agent/timer).

## `--recap`

For an FSM child, `--recap FILE` replaces the history with one summary entry whose summary text is the file's text. Use the `user` entry form in "Replacing with the summary" in aos-spec/agent/compact. Copy no media.

For an eca child, use the same copy and reset rules for `agent/save.json`, but set `history` to `[]` and copy no media. Write the recap's UTF-8 text unchanged to `eca/fork-recap.txt`. See "A fork's recap" in aos-spec/agent/eca.

`--finished` does not replace `--recap` for an eca parent: its CLI keeps the conversation, and the open round is part of it. An eca that forks itself writes the recap in its own round, before it calls `aos-fork`.

If the parent's `eca/claude/memory/` exists, copy its tree to the child, excluding any `settings*.json` files. Copy `eca/guard/mode` and `eca/guard/conf.json` if they exist, so the child keeps the guard. Copy nothing else under `eca/`, including `eca/session.json`.

## Fork notice

For an agent with `forked`, add this line after the stored system text when calling the model for a round or for compact, and when opening an eca screen:

```
You are <NEW>, forked from <ID> at <t>; its mail and open messages are not yours.
```

`<NEW>` is the agent's current proc id (the last component of `AOS_PROC_SELF`); `<ID>` and `<t>` are `forked.from` and `forked.at`. Do not store the notice in system text or history. `agent system` and `agent system set` still read and write only the plain system text.
