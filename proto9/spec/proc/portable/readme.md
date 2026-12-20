This file is the aos portable spec: what a proc must satisfy so the install, the tree, or the proc itself can be moved or renamed on one machine and the proc runs again.

# portable: portable spec

← [proc](../readme.md)

A proc is portable when it passes the requires of this folder. There is no mark and no mask: passing is the whole meaning. A portable proc keeps no absolute path to the install in its own part, links to the install only through `$AOS_HOME/`, and is found again from its own instance after it stops.

Read this if you write a proc, a source folder a proc starts from, or a tool that moves an install or a tree.

## Why

A program in an ELF file finds its libraries through an rpath, written relative to `$ORIGIN`, and through the loader `ld.so`, which reads the environment when the program runs. Nothing in the file says where the system is installed. A proc follows the same plan: things inside the install refer to each other by relative links, a path outside the install that points into it is written `$AOS_HOME/<rest>`, and a link that cannot carry a variable is replaced by a small program that reads `AOS_HOME` when it runs. Then the install and the tree can be moved without editing the files in them.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | What portable promises, X's own part, kept paths, links into the install, the source folder, found again, what does not move, what is not checked here |
| Declaration | [decl.json](decl.json) | The decl file: 0 the proc probe; 1 no link in X's own part by an absolute path to $AOS_HOME; 2 no relative link in it that leaves it; 3 no kept path (registry, save.json, timer list, proc hook files) written as an absolute path under $AOS_HOME. Reading `$AOS_HOME/` back and the move itself are read in the pages and run by the harness portable-move |

Runnable files: `kept-paths`, the checker the decl runs (require 3); it reads the kept files that exist, as the decl's `PORTABLE_KEPT` lists them, and exits 1 naming the first value that is an absolute path under `$AOS_HOME`.
