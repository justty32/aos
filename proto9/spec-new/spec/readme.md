This file explains how the specs in spec-new are split, laid out, and written: splitting in main.md (the four blocks and their order), layout in structure.md, and writing in writing.md.

# spec: how specs are split, laid out, and written

← [spec-new](../readme.md)

Read these files before writing or changing a spec in spec-new. These files are rules; they are not themselves split into the four blocks.

## Contents

| File | What it is |
|---|---|
| [main.md](main.md) | How specs are split: the four blocks, subdomains are not branches, order, a domain's own split |
| [structure.md](structure.md) | How specs are laid out: where branches and details go, file names and sizes, when a file becomes a folder, the entry file, headings and topics |
| [structure-run.md](structure-run.md) | Split off from structure.md, runnable files: what goes in `.exec`, `.iface`, `.aosm`; concept, spec, implementation; what a checker's `ok` means; what a spec folder is not for |
| [structure-impl.md](structure-impl.md) | Split off from structure.md, implementation files: what stays in the spec and what goes to `impl.md`, how `impl.md` is laid out, what is left behind when a heading moves, what `impl/std/` is |
| [writing.md](writing.md) | How specs are written: wording, operating systems, what to leave out, layout (with why and terms used), links, word choice |

Runnable files: `.exec`, the checker. `.exec <target> [--same-as <other>]` tells whether the folder `<target>` is laid out the way these files say; `<other>` is the same folder in the other language's tree. Usage, answers, and what it checks are in the comment at its top.
