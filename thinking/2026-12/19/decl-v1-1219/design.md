This is the builder's sheet for `.decl` v1 (line decl-v1-1219): the points fable-3 left open, each settled by a precedent, so that every worker builds the same thing; the user's rulings are in think-1219, not here.

# decl-v1-1219 / design

← [decl-v1-1219](README.md) | proposal: [fable-3](../think-1219/fable-3.md) | rulings: [think-1219](../think-1219/README.md)

Scope: steps 1 to 5 of fable-3 §6. Steps 6 to 8 are not approved. Versions (his ruling, 12-19 evening: 「版號要用的話，一律用aaa-x.y.z這種」): a new meaning goes to a new address. An address need not carry a version; when it does, the one spelling is `<name>-x.y.z` on the folder's name (`agent/timer-1.0.0`). No `@N`, no `timer2`, no `-1.0`. The declaration has no version field for this.

## Include

- `"include"` is a top-level array. An item is a string (an address) or `{"path": address, "at": "words"}`. Unknown keys of the object are ignored. An item written wrong, or `"include"` not an array: that part declares nothing, one line; the file's own `"calls"` still count.
- Address, in this order: starts with `/`: as it is. Starts with `$AOS_HOME/`: under the installed home. Starts with `aos-spec/`: the rest is a path looked up under each folder of `AOS_IFACE_DEFS`, then under `$AOS_HOME/iface/`; the first that has it wins. Anything else: from the folder of the file that writes the include (C `"…"`).
- What the address reaches: a folder means `decl.json` in it; a regular file is the declaration; when the path passes through a regular file, the words after it are keys inside that JSON, one object deeper each, and the object reached is the declaration. Not reached: unresolved. It is reported and nothing is run.
- Interface files in the spec tree include each other as `aos-spec/…`, never by a relative path: the name of an interface is its address.
- An included declaration is read as any declaration (`"decl": 1`, `"calls"` an object) and its own includes are expanded. Its `.` entry, `from`, `version`, `spec` do not come in.
- `at`: the words go after the first word of every `exec` and `req` key that comes in. Nested `at` join, outer first. Keys of the other six operations come in only through includes without `at`: mounted under words they would be about another place than X (plan9 mount: the server's root is not the mount's parent).
- A declaration that is already being expanded up the chain declares nothing there, one line (a loop). The same declaration reached on two branches is fine.
- Unresolved include: it declares nothing, one line; `--claims` still prints it, `--check` lists it.

## The same key twice

- Inside one declaration, the includes are merged first, in order: equal entries count once; unequal ones give nothing for that key (one line, unless the file's own `"calls"` has the key).
- Then the file's own entry is laid over the included one field by field at the entry's top level; own fields win and a field is replaced whole.
- Between the files of one `.decl` folder, after each is flattened: equal entries count once, unequal ones void the key with one line, as today.
- Equal means equal as JSON values.

## Operation keys

- A key's first word may be `stat read write create remove wstat` as well as `exec` and `req`. Their presence says X overrides that operation on itself.
- "Which entry answers" and `aos call` still look at `exec` and `req` only.
- `aos decl X` lists them with the rest. With words: a first word that is one of the six also shows that operation's keys, compared from their first word; the old rule (words compared after `exec` or `req`) still applies beside it.

## The command

- `aos decl --claims X`: every include X's files make and the includes of those, each (address, at) once, in the order met. One a line: the address, then a TAB and the `at` words when mounted. An address is printed as written when it starts with `/`, `$AOS_HOME/` or `aos-spec/`; a relative one as the absolute path it counts from. Exit 0 when a line was printed, 1 when X includes nothing, 2 wrong use (words after X, or with `--check`).
- X a regular file whose name ends in `.json` is read as one declaration (an interface file) by `aos decl`, `--claims` and `--check`. Any other file is as today.
- `aos decl --check` (step 4): today's comparison, on every entry, included ones too. New kinds: `unresolved` (an include), `clash` (a key that two declarations disagree on). An operation key must have its metatable file, executable. Given an interface file it asks nothing live: it lists `unresolved` and `clash` only. The summary's last column becomes `N mismatch, N not declared, N unresolved, N clash`; exit 1 when any of mismatch, unresolved, clash.

## Interfaces and the writer (step 3)

- `proto9/spec/base/req/decl.json`: `req help` only. `base/ext/decl.json`: written from its own root (`req`, `req ls`, `req add`, `req rm`), includes req; it is always mounted (`at` ending in `ext`). `proc/decl.json`: the words `proc/main.md` requires of a proc that takes requests, includes req. It does not include ext: webchat has no list, and optional words stay out of an interface.
- The texts in a `decl.json` are the ones the programs print today, so `aos decl X` keeps its sentences.
- `spec-zh` holds no `decl.json`. The checker's `--same-as` compares folders and `.md` files; programs and declarations are in the master tree only.
- The writer claims what its rows cover: for each interface it knows (proc; ext at `ext` and at `agent ext`; later timer at `agent timer`), when every key the interface gives, `help` keys aside, is among the file's entries, the file gets the include and drops each entry whose fields the included entry already has, equal. The rest are the extras. An interface that cannot be read at write time is not claimed and the rows are written in full, as today.
- Callers of the writer do not change. Source folders at install (`decl-src`) do not change.

## Timer (step 5)

- `proto9/spec/agent/timer/decl.json`, from its own root, includes req, mounted at `agent timer`. It carries the typed fields and, in `args`, the `usage` and `help` lines that help prints.
- The agent reads it at start through the same lookup and prints the timer level's help from it. `aos help X agent timer` and `aos help X agent timer add` stay byte for byte. No copy of those rows stays in the program; when the file cannot be read, the level says one line and logs one warning.
- Pages (his ruling, 12-19 evening: 「可以自行看看說哪些是實作面的選擇，哪些是真正必要的通用共識」): shape leaves for `decl.json` (usage lines, flag lists, defaults, enums, columns). Then every rule of the meaning pages is judged one by one: what a caller can rely on from any implementation stays in the spec; what our implementation merely happens to do moves to `impl.md` and is no longer required of others. The test is the POSIX / plan9 man page one: the promise to callers against the implementation's own choice. The table (rule, kept or moved, one-line reason) and the bytes before and after go into the README, the report and the commit.

## Code rules that bite here

`proto9/spec/impl/main.md` "Sizes" (12-19): every code file changed ends within 300 lines and 8 KB, lines within 200 characters; a file already over is split by job in the same change, callers updated, no copy left. Plan the cut so that the fewest callers change, since a caller edited falls under the same rule.
