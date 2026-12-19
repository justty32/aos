This file covers "check what is declared", split from the branch "the aos command" of the base spec: `aos decl --check X [words…]` asks X's `help` entry by entry of its declaration and lists what does not match. Details are at the end of the file.

# base: the aos command checking a declaration

← [cmd](readme.md)

"aos decl", "aos decl calls nothing", "Exit codes of aos decl": see [decl.md](decl.md). `.decl` and its keys: see [decl.md](../decl.md) of base. "help", "help followed by words": see [call-help.md](../call-help.md). "What aos help asks": see [help.md](help.md). "aos exec": see [main.md](main.md). Below, X is the object asked about.

## aos decl --check

`aos decl --check X [words…]` asks X's `help` entry by entry of its declaration and lists what does not match. It is for the side that writes the declaration to check itself; callers need not run it first.

```
$ aos decl --check X
mismatch	req a ls	help: declared "list all letters", aos req X help a has "list the letters"
not declared	req a stats	aos req X help a lists "stats [-j]"
summary	8 entries, 8 checked, 0 skipped	1 mismatch, 1 not declared
```

- Which entries: the `exec`, `req` and `.` ones printed without `--check`. Operation keys are not asked.
- A `req` entry: ask the `help` of the level above it (`aos req X help <the words before>`), find the line whose first column starts with the key's last word, and compare `"usage"` and `"help"`, each only when written.
- An action with details (`"args"` items with a `"usage"`, `"stdin"` an object, `"example"`): also ask about the action per "help followed by words"; each must have a following line whose first column is its `"usage"` (`stdin`, `example`) and whose sentence is its `"help"` (the `"help"` of `"stdin"`, the `"example"` itself).
- An `exec` entry: ask the side that would be run per "What aos help asks" (X's own exec metatable, or the attached program), compared the same way. When nothing would run for it per "aos exec" (no exec metatable, no attached program), it is a mismatch.
- Not compared, listed as skipped: `.`; a key that is only `exec` or `req`; a key with a `<name>`; an entry with neither `"usage"` nor `"help"`; a level to ask that is a tool, or attached programs that `aos help` lists itself.
- The other direction: on each entry's level and the levels above it (with words, up to the level of those words; a level with a `<name>` in it, and those under it, is not asked), a word its `help` lists that no entry covers (an entry of that word, or one under it) is listed as not declared. This is information: not declaring is allowed. The word `help` does not count.
- One finding a line: the kind (`mismatch`, `not declared`, `skipped`), a TAB, the key, a TAB, one English sentence. The last line is `summary`.
- It calls only `help`. `req` entries need X running; checking only the `exec` side (for example `aos decl --check X exec`) does not.

### Exit codes of aos decl --check

| Exit code | When |
|---|---|
| 0 | Nothing mismatches |
| 1 | Something mismatches; or, as without `--check`, X declares nothing |
| 2 | Wrong use, as without `--check`; or X an interface file |
| 126, 127 | X cannot be reached or takes no requests when a `req` entry is to be asked, as for `aos req`; stdout is empty |

## Details

### aos decl --check

- Each level's `help` is asked once.
- A level that gives no answer in time, or answers with a code other than 0: every entry to be asked there is a mismatch, its sentence saying what was asked and the code. How long to wait is up to the implementation.
- The first line of an action's answer is the action's own line and is not compared with the details.
