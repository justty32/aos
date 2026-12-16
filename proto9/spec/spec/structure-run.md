This file explains runnable files in spec: `.exec`, `.iface`, `.aosm`; concept, spec, implementation; a checker's `ok`; and what spec folders are not for.

# structure: runnable files

← [entry](readme.md)

For other files, see [structure.md](structure.md).

## Runnable files

| Place | What goes in it |
|---|---|
| `.exec` | Runs it. For a spec alone, put the checker here (`<folder> <target>`); also use this location when one program is both spec and base implementation |
| `.iface` | The checker when `.exec` holds the implementation |
| `.aosm` | Write only when the items above are elsewhere; normally absent. No `meta.json` either |

- Concept → spec → implementation: text makes a concept; running it with a target and getting the agreed answers makes a spec; a spec in the folder checking the implementation in the folder and answering `ok` makes an implementation. What counts is whether something runs, not the depth of the four blocks.
- A checker answers per "Executable file" in aos-spec/base/iface. The checker in spec/ takes a spec folder as its target. Given only `help` instead of a target, a checker prints its usage and checks nothing (see "What is not called with words" in aos-spec/base).
- When both text and checker exist, the text wins. A disagreement is an error in the spec itself.
- A checker's `ok` means only that the parts measurable without changes conform (see "Checking and testing" in aos-spec/base/iface/check). The implementation step requires only static targets (a tool, a source folder). Measuring something that must first be started (a kernel, an agent) is testing; there is no agreement for tests yet.
- A small implementation lives in the folder; a large one stays outside, with `.exec` symlinked to it.
- Do not put only `.exec` in a folder with an implementation but no checker: "Folder with an entry" in aos-spec/base/iface uses `.exec` as the checker when it finds no `.iface`.
- A spec folder stores things; it is not a folder to use for "Comparing layouts" in aos-spec/base/iface. Do not use a spec folder without `.exec` or `.iface` to judge a target: it would require the target to have readme.md too. When writing a spec as an example folder, put the example tree in a subfolder of the spec folder.
