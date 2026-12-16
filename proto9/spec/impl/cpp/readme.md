This file is the entry of the C++ part of the implementation spec: how C++ code for aos is laid out, built, and written, on top of the rules for every language.

# cpp: C++

← [impl](../readme.md)

C++ code follows main of aos-spec/impl first. This spec adds what is particular to C++: the layout of a project, what goes in a header and what in a source file, how it is built, how a failure travels, who owns what, the calls allowed between fork and exec, style, and the check to run.

The rules are general: they fit a small command as well as a daemon.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Project layout, headers and sources, build, errors, ownership, processes, style, checking |

Runnable files: none.
