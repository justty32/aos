Variables live at paths, and references store paths for later use.

# base: variables and references

← [base](readme.md)

## Variables

A variable is an object at a path. Where C adds offsets to an address (`base + N + M`), aos walks a path (`pos/N/M`). A local variable of a run belongs to that run and lives under it, for example `kernel/procs/<id>/var1`.

## Definitions

A definition is something placed on the tree, and its name is its path. A definition written in a text file becomes a thing on the tree once converted.

A definition stays in the definer's own folder for the definer alone, like `static` in C. When a second user needs it, move it to the shared spec tree at `aos-spec/<path>`, like a C header (see "Interface" in [main.md](main.md)). Moving it breaks references to its old path, so move it before others refer to it if possible.

## Paths into files

In a path with `#`, the part to its left names a file in the file system. The part to its right addresses a value inside that JSON document. With no file name before `#`, use the current document. The `$ref` rule in [decl.md](decl.md) also writes `<file>#<place>`, but its place is a JSON Pointer (see [decl-detail.md](decl-detail.md)): `file#/a/b` means the same in both, while `#/`, `#./b`, and `#../c` below are not for `$ref`.

| Path | What it names |
|---|---|
| `f.json#/a` | Key `a` of the root object in `f.json`. |
| `#/` | The whole current document. |
| `#./b` | Key `b` in the current object. |
| `#../c` | Key `c` in the object one level up inside the document. |
| `./z.json` | File `z.json` in the current folder. |
| `../x.json` | File `x.json` in the folder one level up. |

`#a`, `f.json#a`, `f.json#./`, and `f.json#../` are invalid. Objects inside JSON are not file-system folders. Moving a value from `f.json#/v` to `f/v` changes its path and breaks references to the old path, just as moving a file does.

## References

A reference is a stored path. A relative reference is read from the file that holds it, as with `$ref` in a decl file or `#include "x"` in C. A side that stores a path stores the real path, not a path through a stand-in folder (see "Store real paths only" in [real.md](real.md)).

The writer says what the reference points to. If the writer does not say, it points to a place.

- A place: whatever is at the path when the reader follows it.
- A copy: contents that were kept or are known not to change.
- A name: an entry in a map the caller supplies. There is no global registry of names.

A reference may dangle: there may be nothing at its target now. A program that follows references remembers the locations it has visited on the current chain and stops following that chain if it returns to one.
