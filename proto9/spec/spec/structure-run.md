This file explains runnable files in spec: `.exec` and `.aosm` in a spec folder, a program's other files, the two language trees, and checking a spec folder with the program of spec/.

# structure: runnable files

← [entry](readme.md)

For other files, see [structure.md](structure.md).

## Runnable files

| Place | What goes in it |
|---|---|
| `.exec` | The program of the folder's interface, when it is small. A large one stays outside the folder, and `impl.md` names it |
| `.aosm` | Write only when the program above is elsewhere; normally absent. No `meta.json` either |

- A program in more than one file keeps its other files beside `.exec`. Name them as code is named (see aos-spec/impl), and list each with `.exec` under the runnable files in readme.md.
- Programs, their other files, `decl.json` and `test/` are in the master tree only. A folder `test/` or `decl/` that holds no `.md` file is such a folder of files, not a spec: the checker does not enter it, and `test/` may hold `*.json` decl files and the scripts they run (any names). The other language's tree is a translation of the prose: it holds the same folders and `.md` files, each `.md` with the same order of heading levels. Its readme.md may name the master's program in backticks, without a link (see "Links" in [writing.md](writing.md)).
- Only the master tree is edited. The other language's pages are made from it by `wf/tools/spec-zh`, which also records in the file `.gen` at the top of that tree which master file and version each page was made from. The top readme.md of that tree is the one page kept by hand: it lists `.gen`.

## Checking a spec folder

The program of spec/ is its `.exec`. Run on a target, it tells whether the target is laid out the way these files say. `<target>` is a spec folder or a whole tree of them; `--same-as <other>` adds the same folder in the other language's tree.

- The answer is on stdout. Line 1 `ok`, exit code 0: the target passes; `note:` lines may follow. One reason a line, exit code 1: it does not. One line starting with `error:`, exit code 2: it cannot tell, for example a wrong argument or a folder that is not there.
- Given the single word `help` without `/`, it prints its usage and checks nothing. A target named help is written with `/`, for example `./help`.
- Its `ok` means only that what can be measured without changing anything conforms.
- When these files and the program disagree, the text wins. A disagreement is an error in the spec itself.
