This file explains how the specs in spec are split, laid out, and written: splitting in main.md (the four blocks and their order), layout in structure.md, writing in writing.md, and decl files in writing-decl.md.

# spec: how specs are split, laid out, and written

← [spec](../readme.md)

Read these files before writing or changing a spec in spec. These files are rules; they are not themselves split into the four blocks.

## Contents

| File | What it is |
|---|---|
| [main.md](main.md) | How specs are split: the four blocks, subdomains are not branches, order, a domain's own split |
| [structure.md](structure.md) | How specs are laid out: where branches and details go, file names and sizes, when a file becomes a folder, the entry file, headings and topics |
| [structure-run.md](structure-run.md) | Split off from structure.md, runnable files: what goes in `.exec` and `.aosm`, a program's other files, what the two language trees share; checking a spec folder: the answers of the checker and what its `ok` means |
| [structure-impl.md](structure-impl.md) | Split off from structure.md, implementation files: what stays in the spec and what goes to `impl.md`, how `impl.md` is laid out, what is left behind when a heading moves, what `impl/std/` is |
| [writing.md](writing.md) | How specs are written: wording, operating systems, what to leave out, layout (with why and terms used), links, word choice |
| [writing-decl.md](writing-decl.md) | Split off from writing.md, decl files: beside the prose, where they go, required and optional, probe first, guarded negatives, optional items, exact text, level words, tests, proof |
| [decl.json](decl.json) | Declaration: one require, this folder's checker `.exec` run on X exits 0; X is a spec folder or a whole tree, given as a path. What the checker cannot measure is read from the pages above |

Runnable files: `.exec`, the checker, with its other files `speccheck.py`, `specsame.py` and `specread.py`. `.exec <target> [--same-as <other>]` tells whether the folder `<target>` is laid out the way these files say; `<other>` is the same folder in the other language's tree. Its answers are in structure-run.md; usage and what it checks are in the comment at its top.
