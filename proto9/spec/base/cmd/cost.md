This file covers "say what a call costs" split off from the branch "the aos command" of the base spec: `aos cost X [words…]` reads what X declares in its `.cost` and prints it, without calling X; details at the end of the file.

# base: the aos command saying what a call costs

← [cmd](readme.md)

`.cost`, "The cost table", "Which entry answers", "The cost lines", "A .cost program", "A declared cost is a claim": see [cost.md](../cost.md). "Its own output and exit code": see [main.md](main.md). Below, X is the object asked about.

## aos cost

`aos cost X [words…]` prints what X declares a call costs. To know what `aos exec X …` or `aos req X …` costs before making the call: type `cost` first, and move `exec` or `req` behind X.

```
$ aos cost X exec
exec	{"mem": 500000000, "sec": null}

$ aos cost X req a say hello
req a say	{"calls": [1, 50], "out": [1, 32000]}

$ aos cost X req a ls
req	{"sec": [0, 1]}
```

- It finds X's `.cost` per ".cost" and answers from it. The answer is what X says, not what `aos` knows.
- A table: `aos` picks the entry per "Which entry answers" and prints it per "The cost lines".
- A program: `aos` runs it with the words per "A .cost program". What the program prints goes to stdout and stderr unchanged.
- With no words, a table is printed whole, and a program prints what it likes.
- The words are not limited to `exec` and `req`: any words X has an entry for are answered.
- X must be given. Without it, the call is a usage error.

### aos cost calls nothing

- It sends no request and does not run X. The only program it may run is X's `.cost`.
- It starts nothing and wakes nothing. An X that is not running is asked the same way.
- It does not look at whether X accepts requests or can be run, and it does not judge the words.
- A `.cost` program gets an empty stdin. `aos` does not wait for it without end: it gives up and says so on stderr. How long it waits is up to the implementation.
- Asking again about a table that has not changed prints the same.

### Exit codes of aos cost

| Exit code | When |
|---|---|
| 0 | An answer was printed |
| 1 | X is there and declares nothing for these words. stdout is empty; stderr gets one sentence |
| 2 | The call is wrong: no X given, or X is not there |
| Anything else | The exit code of the `.cost` program |

X declares nothing when it has no `.cost`, when no entry answers, when the table is broken (see the details of "The cost table"), when X is a file, and when `aos` gave up waiting for the program.

## Details

### aos cost

- `aos cost .` asks about the current folder. `aos cost X .` asks for the `.` entry alone.
- X is written the way `aos exec` takes it: a path. The words after X are not joined into a path, and `X/<word>/.cost` is not looked at.

### Exit codes of aos cost

- The sentence is one `aos: ` line. It names X and the words, and says that no cost is declared for them.
- The sentence is printed the same for a table and for a program that ends with 1.
