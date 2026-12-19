This file covers "check what is declared", split from the branch "the aos command" of the base spec: `aos decl --check X [words…]` links X's declaration: it checks each entry, its own or included, against X's `help` or metatable files, and lists the includes not resolved and the keys that clash. Details are at the end of the file.

# base: the aos command checking a declaration

← [cmd](readme.md)

"aos decl", "aos decl calls nothing", "Exit codes of aos decl", "aos decl --claims": see [decl.md](decl.md). `.decl`, its keys, "A declaration is only a statement": see [decl.md](../decl.md) of base. "Address", "The same key twice", "Not found", "A loop": see [decl-include.md](../decl-include.md). "File names and lookup": see [main-metatable.md](../main-metatable.md). "help", "help followed by words": see [call-help.md](../call-help.md). "What aos help asks": see [help.md](help.md). "aos exec": see [main.md](main.md). Below, X is the object asked about.

## aos decl --check

`aos decl --check X [words…]` checks X's declaration against X and lists what does not match, what is not resolved, and what clashes. It is the writer's own tool. Nothing runs it for you: no check is made when X starts or is called, and callers need not run it first.

```
$ aos decl --check X
mismatch	req a ls	help: declared "list all letters", aos req X help a has "list the letters"
mismatch	read	declared, but X has no read metatable (looked for X/.ls, X/.read)
not declared	req a stats	aos req X help a lists "stats [-j]"
unresolved	aos-spec/agent/mail (at a)	included by X/.decl: no aos-spec/agent/mail in /opt/aos/iface
clash	req a rm	A.json and B.json disagree on it (met in X/.decl); it is not declared
summary	9 entries, 9 checked, 0 skipped	2 mismatch, 1 not declared, 1 unresolved, 1 clash
```

- Which entries: those printed without `--check`. An included entry is checked like X's own, under its key as X has it (with the `at` words); a mismatch of one also names the declaration it came from.
- A `req` entry: ask the `help` of the level above it (`aos req X help <the words before>`), find the line whose first column starts with the key's last word, and compare `"usage"` and `"help"`, each only when written.
- An action with details (`"args"` items with a `"usage"`, `"stdin"` an object, `"example"`): also ask about the action per "help followed by words"; each must have a following line whose first column is its `"usage"` (`stdin`, `example`) and whose sentence is its `"help"` (the `"help"` of `"stdin"`, the `"example"` itself).
- An `exec` entry: ask the side that would be run per "What aos help asks" (X's own exec metatable, or the attached program), compared the same way. When nothing would run for it per "aos exec" (no exec metatable, no attached program), it is a mismatch; this holds for the key `exec` alone too.
- An operation key (first word `stat`, `read`, `write`, `create`, `remove` or `wstat`): X must have that operation's metatable, found per "File names and lookup", executable. Otherwise it is a mismatch naming the files looked for. No `help` is asked for it.
- Not compared, listed as skipped: `.`; a key that is only `exec` or `req`; a key with a `<name>`; an entry with neither `"usage"` nor `"help"`; a level to ask that is a tool, or attached programs that `aos help` lists itself.
- The other direction: on each entry's level and the levels above it (with words, up to the level of those words; a level with a `<name>` in it, and those under it, is not asked), a word its `help` lists that no entry covers (an entry of that word, or one under it) is listed as not declared. This is information: not declaring is allowed. The word `help` does not count.
- `unresolved`: each include not resolved per "Not found", and each declaration met again per "A loop". The key column is the address as `aos decl --claims` prints it, then ` (at <words>)` when mounted.
- `clash`: each key left undeclared because two declarations give it unequal (two includes, or two files of a `.decl` folder) per "The same key twice". The key column is the key as X would have it; the sentence names the declarations.
- X an interface file (a regular file whose name ends in `.json`): nothing live is asked and no metatable is looked for. Each entry counts as skipped, without a line of its own; `unresolved` and `clash` are listed.
- One finding a line: the kind (`mismatch`, `not declared`, `skipped`, `unresolved`, `clash`), a TAB, the key, a TAB, one English sentence. The last line is `summary`.
- It calls only `help`. `req` entries need X running; checking only the `exec` side (for example `aos decl --check X exec`) does not.

### Exit codes of aos decl --check

| Exit code | When |
|---|---|
| 0 | No mismatch, unresolved or clash (`not declared` and `skipped` do not count) |
| 1 | A mismatch, an unresolved include or a clash; or, as without `--check`, X declares nothing for these words and nothing is unresolved or clashes |
| 2 | Wrong use, as without `--check` |
| 126, 127 | X cannot be reached or takes no requests when a `req` entry is to be asked, as for `aos req`; stdout is empty |

## Details

### aos decl --check

- Each level's `help` is asked once.
- A level that gives no answer in time, or answers with a code other than 0: every entry to be asked there is a mismatch, its sentence saying what was asked and the code. How long to wait is up to the implementation.
- The first line of an action's answer is the action's own line and is not compared with the details.
- An operation key with words after the operation (`stat x`) is checked as the operation alone: the metatable is the operation's on X. When no place looked at holds an executable file, the first that holds a file is named as not executable.
- `unresolved` and `clash` are listed whatever the words: they are about the declaration, not one entry. With words no entry answers, they are still listed, with the summary.
- The summary of an interface file reads `N entries, 0 checked, N skipped`.
