This file covers "say what a call costs", split from the branch "the aos command" of the base spec: querying X's `.cost` (without one, the `"cost"` of its declaration) with `aos cost X [words…]` without calling X; details are at the end.

# base: the aos command saying what a call costs

← [cmd](readme.md)

`.cost`, "The cost table", "Which entry answers", "The cost lines", "A .cost program", "A declared cost is a claim": see [cost.md](../cost.md). `.decl`, "Which declaration entry answers": see [decl.md](../decl.md). "Its own output and exit code": see [main.md](main.md). Below, X is the object asked about.

## aos cost

`aos cost X [words…]` prints X's declared cost for a call. To query `aos exec X …` or `aos req X …` before calling, put `cost` first and move `exec` or `req` after X.

```
$ aos cost X exec
exec	{"mem": 500000000, "sec": null}

$ aos cost X req a say hello
req a say	{"calls": [1, 50], "out": [1, 32000]}

$ aos cost X req a ls
req	{"sec": [0, 1]}
```

- Find X's `.cost` per ".cost" and answer from it. This is X's claim, not knowledge supplied by `aos`.
- For a table, select an entry per "Which entry answers" and print it per "The cost lines".
- For a program, run it with the words per "A .cost program". Pass its stdout and stderr through unchanged.
- Without words, print the whole table or let the program choose its output.
- The declaration: see "Without a .cost, the declaration".
- Words are not limited to `exec` and `req`; query any words X covers.
- X is required; omitting it is a usage error.

### Without a .cost, the declaration

When X has no `.cost` at all but has a `.decl`, `aos cost` answers from the declaration. With a `.cost`, the declaration is not read, even when the `.cost` is broken.

- Pick an entry per "Which declaration entry answers" and print its `"cost"` per "The cost lines": the entry's key, a TAB, the cost as one line of JSON.
- The entry that answers has no `"cost"`: X declares nothing for these words; shorter keys are not tried.
- Only `.`: the `.` entry. No words: every entry that has a `"cost"`, `.` first, the others by key.
- A first word that is not `exec`, `req`, or `.`: no entry answers.
- A tool folder with only `tooldef.json` does not count as having a declaration.

### aos cost calls nothing

- Send no request and do not run X. Only X's `.cost` program may run.
- Start and wake nothing. Query stopped objects the same way.
- Do not check whether X accepts requests, is runnable, or accepts the words.
- Give a `.cost` program empty stdin. Do not wait indefinitely: give up and explain on stderr. The timeout is up to the implementation.
- Repeated queries to an unchanged table print the same answer.

### Exit codes of aos cost

| Exit code | When |
|---|---|
| 0 | An answer was printed |
| 1 | X exists but declares nothing for these words. stdout is empty; stderr gets one sentence |
| 2 | The call is wrong: X is missing from the call or does not exist |
| Anything else | The `.cost` program's exit code |

X declares nothing if both `.cost` and `.decl` are absent, no entry matches, the table is broken (see details of "The cost table"), X is a file, `aos` gives up waiting, or, answering from the declaration, the entry that answers has no `"cost"`.

## Details

### aos cost

- `aos cost .` queries the current folder. `aos cost X .` queries only the `.` entry.
- X is a path, as for `aos exec`. Do not join following words into a path or look for `X/<word>/.cost`.

### Exit codes of aos cost

- Print one `aos: ` line naming X and the words and stating that no cost is declared for them.
- Use the same sentence for a table and a program returning 1.
- Answering from the declaration, the sentence also says where the declaration is and why nothing is there. What the declaration has written wrong: one warning line each on stderr, as for `aos decl`; the exit code does not change.
