This file explains the runnable files of a spec in spec-new: what goes in `.exec`, `.iface`, and `.aosm`; concept, spec, implementation; what a checker's `ok` means; and what a spec folder is not for.

# structure: runnable files

← [entry](readme.md)

Where the other files go: see [structure.md](structure.md).

## Runnable files

| Place | What goes in it |
|---|---|
| `.exec` | Runs it. When there is only a spec, the checker goes here (`<folder> <target>`); when one program is both the spec and the base implementation, it also goes here |
| `.iface` | When `.exec` holds the implementation, the checker goes here |
| `.aosm` | Written only when the things above are not in these places; normally absent. No `meta.json` either |

- Concept → spec → implementation: if there is text, it is a concept; if running it with a target gives the agreed answers, it is a spec; if the spec in the folder checks the implementation in the folder and answers `ok`, it is an implementation. What counts is whether there is something that runs, not how deep the four blocks go.
- A checker answers the way "Executable file" in aos-spec/base/iface says. The target of the checker in spec/ is a spec folder. Given the single word `help` in place of a target, a checker prints how it is called and checks nothing (see "What is not called with words" in aos-spec/base).
- When both text and checker exist, the text wins. When the two disagree, that is the spec's own error.
- A checker's `ok` only means: the part that can be measured without changing anything conforms (see "Checking and testing" in aos-spec/base/iface/check). The implementation step asks only for things that stand still (a tool, a source folder). What can be measured only after one is started (a kernel, an agent) is a test; there is no agreement for tests yet.
- A small implementation lives in the folder; a large one stays outside, and `.exec` points to it with a symlink.
- A folder with an implementation but no checker does not hold only `.exec`: "Folder with an entry" in aos-spec/base/iface finds no `.iface` there and takes `.exec` as the checker.
- A spec folder is a place to keep things, not a folder for "Comparing layouts" in aos-spec/base/iface. Do not judge a target with a spec folder that has no `.exec` and no `.iface`: it would be read as "target must have a readme.md too". When a spec is written as an example folder, the example tree goes in a subfolder of the spec folder.
