This file is the stand-in folder spec: a folder that stands for a real object folder somewhere else, and how a path through it becomes the real path.

# base: stand-in folders

← [base](readme.md)

## What a stand-in folder is

A stand-in folder M is a folder that stands for a real folder T, usually a running object. M holds a symbolic link named `@real` whose target is the absolute path of T. Any folder with such a link counts; this spec does not ask what file system it is on.

- What else M holds is up to whatever made it: copies, links into T, other stand-in folders. A mount made by p9ft is one maker: each node folder of the mount is a stand-in folder, and so is `@srv` in its top node folder, which holds links to the root's fixed links in `kernel/srv` (see `proto9/tool/p9ft/README.md`).
- M may be read-only. Writing goes to T: through `M/@real`, or through a link M carries (`.sock`, `.exec`), which reaches T the same as calling T itself.
- An `@real` whose target does not start with `/` is broken: M then stands for nothing.

## The real path of a path

The real path of a path P, which may lead through stand-in folders:

- Normalize P first (as normpath: no `.`, `..`, or repeated `/`).
- From the top down, look at each prefix Q of P, the path's own `@real` parts excepted: is `Q/@real` a symbolic link? Look only at the link (lstat); open nothing. Take the deepest Q for which it is.
- No such Q: P is already real; it is its own real path.
- Otherwise read `Q/@real`, giving T. The real path is T followed by what comes after Q in P; if that rest starts with `@real`, that part is dropped. So `M`, `M/@real`, `M/eca`, and `M/@real/eca` give `T`, `T`, `T/eca`, and `T/eca`.
- While the result still leads through a stand-in folder, do the same on it, at most 8 times; more than that is a failure.

The deepest Q is taken because every level of a mount has its own `@real` (the top one points at the root); the deepest one is the object itself.

When the real path cannot be found (a broken `@real`, more than 8 rounds), or T is not there (the object stopped and was cleaned up), the side that asked fails as its own spec says for a path that is not there, and says in English which stand-in folder it came through.

## Store real paths only

A side that keeps a path it was given, to use later, converts it to the real path first and keeps that, never the path through the stand-in folder: a stand-in folder can go away (a mount is unmounted) while the real folder stays. For example, the recipient of a letter (`--to` in "send" in aos-spec/agent/mail) and the target of `add` ("add and rm" in aos-spec/proc/kernel).

- An ordinary symbolic link (no `@real` in it), such as `K/kernel/srv/<name>`, is not a stand-in folder: a path through it is kept as given.
- A side that only looks (ls, read, stat) does not convert: listing a stand-in folder shows the stand-in folder.
- Converting a path does not move a caller out of where it may look: reading `@real` gives what following the link gives.
- An `@real` lying in an instance shut in (aos-spec/proc/ns) can be written by the agent in it. A side outside that instance does not take its folder for a stand-in folder, so that agent cannot send a letter meant for it, or an `add`, elsewhere.
