This file holds the details of the branch "declarations" of the base spec: edge cases of rules in decl.md and decl-fields.md, mostly what happens when something is written wrong or does not match reality; each heading is the heading of that rule.

# base: declaration details

← [base](readme.md)

## .decl

With `AOS_MTPP=.aos`, try these locations in order. A `".decl"` key in X's meta `"mapping"` adds a location tried first.

```
X/.aosdecl  X/.aos/decl  X/.decl
```

- The first location that is a file or a folder is X's `.decl`, following links to the end. A link to nothing counts as absent; go on to the next.
- An empty `.decl` folder counts as found: X declares, with no entry. Every call is undeclared; the next location is not tried.
- File objects have no `.decl`.

## File or folder

- Links in the folder are followed to the end too. Links to nothing, and links to a folder, are ignored.
- If two declarations declare the same key with entries that are not equal, that entry counts in neither and the key is undeclared. The reader prints one English line on stderr naming the key and the two files. Other entries of both files are used.
- Equal entries count once; the one kept is from the first file by name.
- If `.decl` is a folder that cannot be listed, none of it is declared. The reader prints one English line on stderr naming the folder and the reason.

## One declaration

In these cases the whole declaration counts as undeclared. The reader prints one English line on stderr naming the file and the reason; other files in the folder are used.

- It cannot be read, or cannot be read as a JSON object.
- `"decl"` is missing, or is not a version the reader knows. A version newer than the reader knows is treated the same; the reader does not guess.
- `"calls"` is missing, or is not a JSON object.

Versions:

- Adding fields or keys does not change the version: readers ignore what they do not know.
- Only changing the meaning of an existing field, key, or value changes the version.

## Declaration keys

A key whose first word (cut at the first blank, TAB, or newline) is `exec`, `req`, or one of the other six base operations, or that is `.` once blanks at its ends are dropped, must be written exactly: one blank between words, no blank at either end, no TAB, newline, or other control character in a word. Otherwise that entry counts as undeclared, and the reader prints one English line on stderr naming the file and the key.

Some calls cannot be written as one key:

- A flag decides the side (for example, only with `-a` must it be done on the caller's side): flags do not go in keys, so write one entry per side, `exec a open` and `req a open`. Asked without a side, both answer, and the caller must name the side.
- A program attached one level deeper (the exec metatable of `X/a/b`): running X with words routes only to `X/<first word>` (see "Words that need the caller's side" in [call.md](call.md)), so X's `exec` keys cannot reach it. It may be declared in the `.decl` of `X/a/b` itself; to mention it on X, say in that entry's `"help"` to run that path directly.
- A word that is a level and can also be called alone (for example printing a value, and `set` replacing it): write two entries, `req v` and `req v set`.

## Which declaration entry answers

Example: with entries `exec`, `req a say`, and `req a <name> rm`, `req a say hi` matches `req a say`, `req a b rm x` matches `req a <name> rm`, `exec a open` matches `exec`, and `req a ls` matches nothing.

- One `<name>` matches exactly one word, never none.
- When two entries of the same length both match, compare word by word from the left: at the first position where they differ, the entry with the literal word answers. Example: `req a <name> rm` and `req a b <name>` both match `req a b rm`; the third word `b` is literal, so `req a b <name>` answers.

## A declaration is only a statement

- Declared but not accepted in fact: the call made by the declaration gets the exit code X returns, usually 2.
- Accepted but not declared: it can still be called. A caller choosing a side uses its own means.
- Declarations left by an object that was forcibly stopped are from the last time. On restart the whole folder is rewritten, so, if the writing succeeds, they are at most one round old.
- X is stopped: its declarations stay, and its `req` entries cannot be called. A reader who needs to know whether it runs checks for itself.
- Who can write in `.decl` follows the system's permissions. Files others put there do not make X accept more, but can mislead readers, only about which side to choose and how to compose the words. A declaration does not point to anything: what runs is still X's exec metatable, and requests still go to where X accepts them. When X restarts and rewrites the folder, declaration files others put there are cleared too; for files that cannot be cleared, and a `.decl` that is not X's own folder, see "How a running object writes".

## Who writes declarations

When a tool folder is read as a declaration with a single `exec` entry, `tooldef.json` is carried over by this table:

| tooldef | That `exec` entry |
|---|---|
| `name` | `"name"` |
| `description` | `"help"` |
| `inputSchema` | `"stdin": {"type": "json", "schema": <inputSchema>}` |

- When the tool folder has a `.decl`, only `.decl` is read.
- A tool that is a file (run with `tooldef` to print its description) is outside this rule.

## How a running object writes

- The file written beside has a name starting with `.`, so readers ignore it (see "File or folder").
- While the whole folder is rewritten, between clearing the old files and finishing the new ones, readers see the missing ones as absent: those domains are undeclared at that moment.
- Rewriting the whole folder clears only the declaration files (names ending in `.json`, not starting with `.`) and files left beside by a write cut short; a file that cannot be cleared does not stop the others. Files starting with `.`, subfolders, and other files stay; readers do not look at them anyway.
- A `.decl` that is a file or a link is not X's own. X leaves it alone, writes nothing, and says one line; readers still read what is there as X's declaration.
- A `.decl` folder X cannot write to or clear: a domain whose file cannot be written gets no new file, old files that cannot be cleared stay, and readers still read the old ones. A stale declaration is X's own risk (see "A declaration is only a statement").

## The fields of one call

- An entry whose value is not a JSON object, or with a field whose value does not fit decl-fields.md (for example `"args"` not an array, `"changes"` neither `true` nor `false`, `"type"` not one of the listed ones): that entry counts as undeclared. The reader prints one English line on stderr naming the file and the key; other entries of the same declaration are used.
- The same holds when a value in an argument item, `"stdin"`, or `"stdout"` does not fit.
- Unknown fields are ignored.
- A `"cost"` that does not fit "One cost" in cost.md: that entry counts as undeclared.
