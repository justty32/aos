This file defines the aos install layout: what each folder in `$AOS_HOME` holds, what stays out, how to install and switch versions, and how to find node interface definitions by name.

# home: the install layout

← [base](../readme.md)

`$AOS_HOME` is the folder where aos is installed, with a layout like that installed by `sudo apt`: `bin/`, `lib/`, `src/`, `tool/`, `iface/`, `doc/`. Everything in it is installed content, and the whole tree can be replaced at once.

This spec covers only the layout, not base operations or requests. It is for installer authors and anyone who puts things into `$AOS_HOME` or looks them up there.

## Why

aos's commands, libraries, sources, toolkits, and interface definitions are installed in one place. Other programs and running trees must find them at fixed locations. This spec defines those locations so the whole tree can be replaced at once and paths pointing into it still work after switching versions.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | What each folder holds, what stays out of `$AOS_HOME`, installation, paths pointing in are an interface, finding node interface definitions by name |
| Details | [main-detail.md](main-detail.md) | Edge cases of several rules in main: `lib/<name>/`, where programs store things they must remember, switching versions, how `AOS_IFACE_DEFS` is written |
| Declaration | [decl.json](decl.json) | The decl file of the install layout: X is a home folder (a path); its six folders, commands in `bin/`, `bin/aos-kernel`, folders in `src/` and `tool/`, `iface/` a spec tree, no socket in it |

Branches: none. Runnable files: none; the installer is outside the folder, at `proto9/install`.
