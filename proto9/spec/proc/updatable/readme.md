This file is the aos updatable spec: what a proc must satisfy so it carries on after a new install, and so it can take its source's new defaults when asked, by a three-way compare.

# updatable: updatable spec

← [proc](../readme.md)

A proc is updatable when it passes the requires of this folder. There is no mark: passing is the whole meaning. An updatable proc carries on from its own instance after the install is replaced, or refuses to start and names the file it cannot read. When asked with `src merge`, it takes what its source changed and keeps what was changed on it, deciding each item from three copies: what it took from the source, what the source has now, and what it has now.

Read this if you write a proc or a source folder, or a tool that replaces an install or brings running procs up to their sources.

## Why

Debian keeps a hash of each config file it shipped. On an upgrade it compares three copies: the file it shipped, the file it ships now, and the file on disk. If only the package changed it, the new one goes in; if only the admin changed it, the admin's stays; if both changed it, dpkg keeps the admin's and says so. git does the same with a merge base. A proc that copied its defaults from a source folder is in the same place: the source gets new defaults, and someone may have changed the proc by hand. Keeping the copy it took is what lets it tell the two apart.

zlib checks, when it starts, that the caller and the library agree on the version, and stops with an error instead of guessing. A proc reads the files it kept with a new install the same way: it reads them, or it stops and says which one. Until aos is made official, no file carries a format number and no migration is written (ruling of 12-14).

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | What updatable promises, carrying on after a new install (read or refuse), items and the base, the three-way rule, `src diff`, `src merge`, what follows by itself, what is not checked here |
| Declaration | [decl.json](decl.json) | The decl file: 0 the proc probe; 1 `src` exits 0; 2 `src help` names `diff` and `merge`; 3 `src diff` exits 0 and each line is a decision and an item; 4 `src merge` with an unknown flag exits 2. Merging, and starting on a new install, change X: the harness updatable-follow of proto9/test runs them |

Runnable files: none.
