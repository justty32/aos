This file is the aos folder spec: a plain folder among the procs of a kernel, with no program, only for keeping things together.

# folder: a plain folder for tidying

← [other](../readme.md)

A folder F is an ordinary folder at `X/kernel/procs/<name>` of a kernel X, or right in another folder. It is not a proc, not a kernel and not an agent: nothing runs in it. Its `meta.json` says what it is; what it keeps is right in it, as `F/<name>/`.

Read this if you want to group things in a tree, or if you write a program that shows a tree.

meta, the `"ext"` list: see aos-spec/base/ext. Kernel, proc id, `exec --name`: see aos-spec/proc/kernel.

## How to make one

Make the folder, then write its `meta.json`. No call is needed.

```
mkdir X/kernel/procs/mailboxes
echo '{"ext": ["folder"]}' > X/kernel/procs/mailboxes/meta.json
```

To remove it, take out what it keeps, then delete it like any folder.

## It takes no requests

F has no `.sock`, no `state` and no `.exec`. It does not answer `help`, `state` or `ctl stop`. Send requests to what is in it, by path: `X/kernel/procs/mailboxes/<name>`.

Do not put `folder` in the list of a running thing.

## What is in it

- Each folder right in F is one thing it keeps; a link to a folder counts too. Names starting with `.` or `@`, and plain files, do not.
- There is no `kernel/procs` in between.
- It may keep other folders, links to instances elsewhere, and folders where nothing runs, such as a mailbox (`agent/mail/`) that only takes letters in.
- What F, or a thing right in F, is follows its own `meta.json` alone, not the names of the folders in it: a mailbox without one is not an agent.

## The kernel does not manage it

- X does not start, stop, list or delete F: F is not in `kernel ls`, and `X kernel procs <name>` does not reach it.
- Its name is taken: `kernel exec --name <name>` with the same name is refused, and proc ids the kernel picks avoid it.
- What is in F is not under X either. A proc that X should manage is started or added by X, not moved into F; F may hold a link to it.

## Contents

| File | What it is |
|---|---|
| readme.md | The whole spec |

Runnable files: none. No `decl.json`: decl files are checked by calling the object, and F answers no calls.
