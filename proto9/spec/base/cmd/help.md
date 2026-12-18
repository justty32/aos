This file covers "say what can be called", split from the branch "the aos command" of the base spec: `aos help X [words…]` inspects X, queries its request and run sides, and groups their answers.

# base: the aos command saying what can be called

← [cmd](readme.md)

`help`, "help followed by words", "A folder run with help only prints", "help of an attached program": see [call-help.md](../call-help.md). "Words that need the caller's side": see [call.md](../call.md). "Find where requests are accepted", "aos call": see [req.md](req.md). "aos exec", "Its own output and exit code": see [main.md](main.md). Tool, `tooldef.json`: see the branch tooldef in aos-spec/llm. Below, X is the object asked about.

## aos help

`aos help X [words…]` prints available calls on X. To discover them, type `help` instead of `req` or `exec`. Add words after X to look deeper.

This file recommends behavior for the shipped `aos help`; it is not required. Other `aos` implementations should do the same, but may query or print differently.

```
$ aos help X
# aos req X
ls	list what is here
a	the domain a
# aos exec X
a	a program attached here

$ aos help X a
# aos req X a
open [--wait [S]]	open it
close	close it
# aos exec X a
open -a	open it and put this terminal on it
```

- Inspect X once, as `aos call` does, without trying a call. Then query each available side and combine the answers.
- Each queried side still answers `help` itself. `aos help` only selects sides, combines answers, and explains unavailable answers in one sentence.
- Without X, print `aos` usage (see "Its own output and exit code").
- `aos help <word>` explains an `aos` subcommand when the word has no `/`. To query an object with that name, include `/`, for example `./ls`.

### What aos help asks

Apply every matching row in order; skip the others.

| X | What `aos help` does | Header line |
|---|---|---|
| Accepts requests (per "Find where requests are accepted") | Send X `help [words…]` | `# aos req X [words…]` |
| Folder with an exec metatable, without `tooldef.json` | Run with argv `help [words…]` | `# aos exec X [words…]` |
| Folder with an exec metatable and `tooldef.json`: a tool | Run nothing; read `tooldef.json` and print one line | `# aos exec X` |
| Folder without an exec metatable; no words given | Run nothing; list folders `X/<word>` with exec metatables | `# aos exec X` |
| Folder without an exec metatable; first word names `X/<word>` with one | Apply the two executable-folder rows above to `X/<word>` with words after `<word>` | `# aos exec X <word> […]` |
| File accepting no requests | Run nothing; see "aos help of what cannot be called" | none |

- Both the first row and another row may match, for example a running thing with an attached program. Print both groups, request first.
- `X/<word>` rows follow "aos exec" routing: inspect only the first word.
- A tool takes no words. Its line states this, says arguments are JSON on stdin, and gives its description's first sentence.
- In `X/<word>` listings, usage is `<word>`. For tools, use the description's first sentence; otherwise, say a program is attached there. Sort lines by name.
- The `X/<word>` listing looks at the names X's folder lists and also at the names in X's aspect list, read as in "What an aspect folder is" in aos-spec/base/ext: a mount may not list an aspect folder but still finds it by name. A name still needs a folder with an exec metatable to be listed.
- Do not list running things under X: each is another object. Do not list other base-operation metatables; `aos which` explains them.

### What aos help prints

- Begin each group with `# aos req …` or `# aos exec …`: the typed command with `help` replaced. Preserve X as typed.
- Follow with the queried side's unchanged "usage TAB sentence" lines per "help".
- To call, remove `# ` from the header and append a line's usage. If words already end at an action, the header itself is the call.
- Print this on stdout. `aos`'s own messages go to stderr per "Its own output and exit code".
- Repeated queries to unchanged X print the same answer.

### When X takes no requests, the declaration

When X takes no requests now (no place accepting them, or it cannot be reached) and has a `.decl`, the request group is printed from the declaration instead. When X takes requests it is asked as before and the declaration is not read; without a declaration nothing changes either. `.decl` and "Which declaration entry answers": see [decl.md](../decl.md).

- The header is `# aos req X [words…] (from the declaration <path of .decl>, not from X: it takes no requests now)`. To call, drop the part in parentheses as well.
- Words reaching a level: one line for each word right after `req` and these words, by key. A word with its own entry prints that entry's `"usage"` (the word when there is none) and `"help"`; a word only deeper entries pass through gets the sentence `(a level; what is under it is declared)`.
- Words reaching an action (an entry with exactly these words and none deeper): print as in "help followed by words": that entry's line, then one line for each `"args"` item with a `"usage"`; one more line `stdin` when `"stdin"` is an object, and `example` when there is an `"example"`.
- An entry without `"help"` gets the sentence `(declared without a sentence)`.
- No `req` entry for these words: no request group; the rest as before.
- When X cannot be reached, stderr says so as before. What the declaration has written wrong: one warning line each on stderr, as for `aos decl`.
- A tool folder with only `tooldef.json` does not count as having a declaration.
- A group printed from the declaration means this is not "aos help of what cannot be called": exit code 0.

### aos help starts nothing

- Send at most one request and run at most one program. For `X/<word>` listings, only inspect entries and read `tooldef.json`.
- Start and wake nothing; query X only in its current state.
- Give programs empty stdin. Do not wait indefinitely for either side; give up and explain on stderr. The timeout is up to the implementation.
- Never run a file, even if executable.

### aos help of what cannot be called

X exists but neither accepts requests nor has its own exec metatable. This rule applies unless the first word names `X/<word>` with an exec metatable, queried per "What aos help asks".

- Print one stderr sentence stating what X is and what to type next. Example: a stopped thing; a plain folder, with `aos ls X` to inspect it.
- For folders with no words given, still print the `X/<word>` list under its stdout header: a toolbox lists its tools. If nothing is attached, stdout is empty.
- For executable files, suggest `aos exec X` according to the file's own contract; otherwise, suggest `aos read X`.
- Exit code 1.

### Exit codes of aos help

| Exit code | When |
|---|---|
| 0 | A group was printed and "aos help of what cannot be called" does not apply |
| 1 | X itself cannot be called; see "aos help of what cannot be called" |
| 2 | The call is wrong: X does not exist or no queried side knows the words |

- If one side answers and another does not know the words, print only the answer group and return 0.
- If one side answers and another fails otherwise, print the answer group, explain the other failure in one stderr sentence, and return 0.
- If no side knows the words, pass queried levels' stdout through unchanged without headers.
