This file contains main of the portable spec: what portable promises, X's own part, kept paths, links into the install, the source folder, found again, what does not move, and what is not checked here.

# portable: main

← [portable](readme.md)

`$AOS_HOME` and "mapping": see "File names and lookup" and "AOS_HOME" in aos-spec/base. Proc, kernel, registry: see aos-spec/proc. The mail delivery program and the eca program: see aos-spec/agent. Below, X is a proc.

## What portable promises

On one machine, a portable X keeps working after one of these:

- the install is moved or renamed;
- the tree (a root and everything under it) is moved or renamed;
- X is renamed in its kernel.

To move, do these in order: stop the tree (`aos-shutdown`), move it with `mv`, set `AOS_HOME` to the new install if the install moved, start it again (`aos-boot`). Moving while the tree runs is not promised. Moving to another machine is not promised; "What does not move" lists what stays behind.

## X's own part

X's own part is its instance folder without the instances of procs under it. For a kernel, that is its folder without `X/kernel/procs/`. Each child proc is portable or not on its own. A kernel that is portable says nothing about the procs it starts.

## Kept paths

A kept path is a path X writes into a file so it can read it back when it starts again. Examples: the `target` and `cwd` of an entry in a kernel's registry; the program of an agent's llm command, its tools, its hook targets and its cwd; the targets of its timers; the target of a proc hook.

- When a kept path is literally under `$AOS_HOME`, X writes it as `$AOS_HOME/<rest>`. "Literally": the text is compared once it is normal (no `.` or `..` part, no doubled `/`); links are not resolved.
- Any other path is written as it is.
- When X reads a kept path, a leading `$AOS_HOME/` is replaced by the `AOS_HOME` of its env. This is the same rule as "mapping" in aos-spec/base.
- Content is never rewritten: history, letters, logs and env values stay as they were written.

If `AOS_HOME` is not set, or is not absolute, when X reads a value that starts with `$AOS_HOME/`, X does not start. It says so in one English line and leaves the file as it was. It never treats the file as "no saved state".

## Links into the install

No link in X's own part points into `$AOS_HOME` by an absolute path. No relative link in it leaves X's own part, except a kernel's link into its own `X/kernel/procs/`.

Where a folder must run a program of the install, its meta names the program in `mapping` as `$AOS_HOME/<rest>`. A folder that reaches the install this way needs no link.

Some files are fixed by path in a spec: the mail delivery program `X/agent/mail/.exec` (aos-spec/agent/mail) and `X/eca/.exec` (aos-spec/agent/eca). For such a file, X holds a small program with that name. When run, it must:

- read `AOS_HOME` at that moment, and stop with an English error line and a non-zero exit code if it is not set;
- find its own folder;
- run the install's program for that folder, passing on the arguments, with the folder as the object it works on.

The small program is the loader of the plan: it reads `AOS_HOME` when it runs, so the install can be anywhere. The folder's meta maps the same name to the same install program, so a lookup finds the program and the program finds the folder.

## The source folder

The source folder X starts from follows the same rules. It reaches the install only through `$AOS_HOME/`: a `mapping` for its `.exec`, and small programs for tools and hooks. It holds no link out of itself. A copy of it, made with `cp -r`, runs from any place on the machine and still works after the install moves.

## Found again

After X stops, it comes back from its own instance and from the entry in its kernel's registry. Both move with the tree. Moving X alone to another kernel is not promised: no call claims a stopped instance yet.

## What does not move

| Thing | Why | What to do after a move |
|---|---|---|
| Env values given at start | They are kept as given; one naming the old place still names it | No call changes them: start a new proc with the new value |
| A cwd outside the tree | The tree does not hold it | Move that folder too, or set the cwd again |
| The conversation store of a coding CLI behind an eca | It lies outside the tree, keyed by the CLI's cwd | Start a new conversation, or copy the store |
| A webchat page open in a browser | It holds the old address | Open the page again |
| Addresses in letters and history | Content is never rewritten | Tell the agent the new address |
| Another machine | Not promised | Install there and copy what you need |

## Not checked here

The decl of this folder reads files and links. It cannot tell that moving works: that every proc wakes, that tools, hooks and timers still run, that a letter to a stopped agent is delivered, or that a copy of a source folder starts. The harness `portable-move` of proto9/test moves a tree for real and checks these.
