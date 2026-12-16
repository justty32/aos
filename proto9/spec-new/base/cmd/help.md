This file covers "say what can be called" split off from the branch "the aos command" of the base spec: `aos help X [words…]` looks at X once, asks the side that accepts requests and the side that is run, and prints the answers in groups.

# base: the aos command saying what can be called

← [cmd](readme.md)

`help`, "help followed by words", "A folder run with help only prints", "help of an attached program": see [call-help.md](../call-help.md). "Words that need the caller's side": see [call.md](../call.md). "Find where requests are accepted", "aos call": see [req.md](req.md). "aos exec", "Its own output and exit code": see [main.md](main.md). Tool, `tooldef.json`: see the branch tooldef in aos-spec/llm. Below, X is the object asked about.

## aos help

`aos help X [words…]` prints what can be called on X. Not sure what can be done with X: type `help` where `req` or `exec` would go. To look deeper, put the words after X.

This file says what the shipped `aos help` does. It is the recommended way, not a requirement: another `aos` command should do the same, and may ask or print differently.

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

- It looks at X once, the way `aos call` does, and tries nothing. Then it asks each side that is there and prints the answers together.
- `help` is still answered by what is asked. `aos help` only picks the sides, puts the answers together, and says one sentence for what cannot answer.
- `aos help` with no X prints the usage of `aos` itself (see "Its own output and exit code").
- `aos help <word>`, where the word has no `/` in it and is a subcommand of `aos`, explains that subcommand. An object with such a name is written with a `/`, for example `./ls`.

### What aos help asks

Each row that holds is asked, in this order; the others are skipped.

| X | What `aos help` does | Header line |
|---|---|---|
| Accepts requests (per "Find where requests are accepted") | Sends X the request `help [words…]` | `# aos req X [words…]` |
| A folder with an exec metatable and no `tooldef.json` | Runs it with the argv `help [words…]` | `# aos exec X [words…]` |
| A folder with an exec metatable and a `tooldef.json`: a tool | Runs nothing. Reads `tooldef.json` and prints one line | `# aos exec X` |
| A folder with no exec metatable; no words given | Runs nothing. Prints one line for each folder `X/<word>` that has an exec metatable | `# aos exec X` |
| A folder with no exec metatable; the first word names a folder `X/<word>` that has one | Does to `X/<word>` what the two rows above for a folder with an exec metatable say, with the words after `<word>` | `# aos exec X <word> […]` |
| A file that accepts no requests | Runs nothing; see "aos help of what cannot be called" | none |

- The first row and one of the others can both hold, for example a running thing with an attached program. Both groups are printed, the request first.
- The rows for `X/<word>` follow the routing of "aos exec": only the first word is looked at.
- A tool takes no words. Its line says so, says that its arguments are JSON on stdin, and gives the first sentence of its description.
- In the list of `X/<word>`, the usage is `<word>`. For a tool the sentence is the first sentence of its description; for any other it says that a program is attached there. The lines are in the order of the names.
- Running things under X are not listed: each is another object. The metatables of the other base operations are not listed either: `aos which` explains them.

### What aos help prints

- Each group starts with one header line, `# aos req …` or `# aos exec …`. It is the line the caller typed, with `help` replaced. X is written as it was typed.
- Under it come the lines the asked side printed, unchanged: "usage TAB sentence" per "help".
- To make a call, take the header line without `# ` and put a line's usage after it. When the words end at an action, the header line is that call.
- All of this is on stdout. What `aos` says itself is on stderr, per "Its own output and exit code".
- Asking again about an X that has not changed prints the same.

### aos help starts nothing

- It sends at most one request and runs at most one program. For the list of `X/<word>` it only looks at what is there and reads `tooldef.json`.
- It starts nothing and wakes nothing: X is asked only as it is now.
- The program it runs gets an empty stdin. `aos` waits for neither side without end: it gives up and says so on stderr. How long it waits is up to the implementation.
- A file is never run, executable or not.

### aos help of what cannot be called

X is there, but X itself can be called neither way: it accepts no requests and has no exec metatable of its own. This rule holds unless the first word names a folder `X/<word>` that has one; that program is then asked, per "What aos help asks".

- stderr gets one sentence that says what X is and what to type next. Example: a thing that is not running; a plain folder, with `aos ls X` to look inside.
- When X is a folder and no words were given, the list of `X/<word>` is still printed on stdout under its header line: a toolbox lists each of its tools. With nothing attached, stdout is empty.
- For a file, the sentence says to run it with `aos exec X` when it is an executable file, taking what its own contract says, and to read it with `aos read X` otherwise.
- Exit code 1.

### Exit codes of aos help

| Exit code | When |
|---|---|
| 0 | A group was printed, and "aos help of what cannot be called" does not hold |
| 1 | X itself cannot be called; see "aos help of what cannot be called" |
| 2 | The call is wrong: X is not there, or no side that was asked knows the words |

- One side answers and another does not know the words: only the group that answered is printed, and the exit code is 0.
- One side answers and another fails in some other way: the group that answered is printed, stderr gets one sentence for the other, and the exit code is 0.
- No side knows the words: what the asked level printed on stdout is passed on unchanged, with no header line.
