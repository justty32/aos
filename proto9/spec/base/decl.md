This file covers the branch "declarations" of the base spec: what an object writes in `.decl` about how it can be called, from the file or folder to who writes it; fields are in decl-fields.md, include in decl-include.md, details in decl-detail.md.

# base: declarations

← [base](readme.md)

Object, metatable, "File names and lookup": see main ([main.md](main.md), [main-metatable.md](main-metatable.md)). "One way to call", "Order of words": see [call.md](call.md). `.cost` and its "Which entry answers": see [cost.md](cost.md). Where requests are accepted: see aos-spec/base/req. Carrying, removing, and the record: see aos-spec/base/ext. `aos decl`, `aos call`: see the branch [cmd/](cmd/readme.md). Below, X is the declared object.

An object may write down in `.decl` how it can be called: which side (exec or req), which words, what arguments and stdin it takes, what it prints. A reader learns how to call X by reading files, without calling it; the shipped command that prints it is "aos decl" in the branch cmd.

## .decl

`X/.decl` holds what X declares.

- Declaring is optional. An object without `.decl` declares nothing, and can still be called and asked `help`.
- Find it like `.cost`, per "File names and lookup", using the name `decl`: by default `X/.decl` (all locations: see details).
- Unlike `.cost`, what is found counts whether it is a file or a folder (see "File or folder").
- Only folders have `.decl`. Lookup does not go upward, and declarations are not passed down: another object under X has its own `.decl`.
- `.decl` is not reserved, and reading declarations is not a base operation.
- `.cost` stays alongside. An entry may also carry a cost (see "The fields of one call" in [decl-fields.md](decl-fields.md)).

## File or folder

- `.decl` is a file: it holds one declaration.
- `.decl` is a folder: each file in it whose name ends in `.json` is one declaration; together they are X's. Other names, and names starting with `.`, are ignored.
- Registering means putting a file in the folder, withdrawing means removing it; no one edits another party's file.
- A file is named after the party that writes it, for example a domain it carries, `a.json`; X's own top-level words go in `x.json`, that very name.
- If two declarations declare the same key, equal entries count once; unequal ones leave that key undeclared (see details).

## One declaration

One declaration is a JSON object:

```
{
  "decl": 1,
  "from": "a",
  "calls": {"req a say": {"help": "give it a message"}}
}
```

| Key | Required | Meaning |
|---|---|---|
| `"decl"` | Yes | The version of this format, an integer; currently 1 |
| `"calls"` | Yes | A JSON object: each key is a call (see "Declaration keys"), its value that call's fields (see [decl-fields.md](decl-fields.md)) |
| `"include"` | No | An array: the declarations this one includes (see "Include") |
| `"from"` | No | The name of the party that writes it. For a file in the folder, it should match the file name |
| `"version"` | No | That party's own version |
| `"spec"` | No | Where that party's spec is |

Unknown keys are ignored and are not errors.

## Include

A declaration may include others in `"include"`, as a C header includes headers: their entries come in as if written here, its own laid over them. Including is claiming (see "A declaration is only a statement"). The rules: see [decl-include.md](decl-include.md).

## Declaration keys

Keys of `"calls"` follow the cost table's keys: the first word is `exec`, `req`, or one of the other six base operations, followed by words joined by single spaces in call order.

| Key | What it is about |
|---|---|
| `exec`, or `exec` followed by words | Running X with those words: `aos exec X <words>`; `exec` alone is running X without words |
| `req`, or `req` followed by words | Sending X those words as a request: `aos req X <words>` |
| `stat`, `read`, `write`, `create`, `remove`, `wstat`, alone or followed by words | X overrides that operation on itself: its presence says so |
| `.` | X as a whole, not one call |

- A key ends at the action word. Arguments and flags do not go in the key; they go in the fields.
- When a level is a name chosen by someone else (see "Order of words"), write that word in the key as `<`, a name, and `>`; it matches any word. Example: `req a <name> rm`.
- When both sides can make the same call but need different things (for example, running needs a terminal), write two keys: `exec a open`, `req a open`.
- A level that is not an action may be left out; to give it a sentence, write an entry holding only `"help"`.
- An operation key never answers an `exec` or `req` call (see "Which declaration entry answers").
- Keys with any other first word, other than `.`, are ignored.

## Which declaration entry answers

The question is X and a string of words beginning with `exec` or `req`. The rule is the cost table's "Which entry answers":

- Use the entry whose key matches all words. If absent, drop the last word and try again, down to the first word alone.
- A `<name>` position matches any word. When two entries of the same length both match, literal words win (see details).
- The `.` entry does not answer other words.
- If no entry matches, X declares nothing for this call. Not declared does not mean not accepted.

### Asking without a side

A caller that must choose a side for someone (for example `aos call`) looks the same words up on both sides, `exec` and `req`, as above.

- Only one side has an answering entry: that side.
- Both sides have one: do not compare lengths and do not choose. The caller must name the side. When X declares `exec` alone and also declares requests, those request words are answered on both sides.
- Neither side has one: X did not say; the chooser uses its own means.

## A declaration is only a statement

X writes its declarations itself. Nobody verifies them.

- What X actually accepts is what counts. A call made by the declaration that X does not accept just fails.
- No declaration, or a stale one, is X's risk. Readers and callers follow the declaration without guarding against it: they do not check it first, nor retry on the other side after a wrong choice.
- A declaration points to no program: the entries remain the exec metatable and where requests are accepted.
- An include points to an interface; including it is claiming it. Included but not provided is X's risk: nothing enforces it when X starts or is called.
- Files that others put in `.decl` do not make X accept anything more.
- Reading declarations only reads files, so they can be read while X is not running.

## Who writes declarations

Write after doing: a declaration says what X really accepts now, and is written by X itself or by its author.

- An object that runs and accepts requests writes its own; its `.decl` is a folder (see "How a running object writes").
- An object without a process (a definition, a toolbox, a program run once to the end): the author writes one file and keeps it with the program, or it is put there at install. A definition's `.decl` says what can be done to the definition; it does not write ahead for the one started from it.
- A tool folder (see the branch tooldef in aos-spec/llm) with `tooldef.json` and no `.decl` is read as a declaration with a single `exec` entry (see details).

### How a running object writes

- One file per domain, and one file for X's own top-level words (see "File or folder").
- On start, rewrite the whole folder: first clear the old files, then write one for each part carried now. Write only after the place where requests are accepted is open.
- After carrying a domain and recording it, write its file; after removing it and dropping the record, delete its file. When the words a domain accepts change, rewrite that one file. Other files are not touched.
- When stopped, keep them: they can still be read, though its `req` entries cannot be called.
- Write a file beside, then rename it into place; readers never see half a file.
- Failing to write does not stop X from starting: say one line; what readers then read: see details.
- Rewriting touches only X's own `.decl`, not those of objects under X.
