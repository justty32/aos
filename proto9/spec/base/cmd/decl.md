This file covers "say what is declared", split from the branch "the aos command" of the base spec: `aos decl X [words…]` reads what X declares in its `.decl` and prints it one entry a line, without calling X. Details are at the end of the file.

# base: the aos command saying what is declared

← [cmd](readme.md)

`.decl`, "One declaration", "Declaration keys", "Which declaration entry answers", "Asking without a side", "A declaration is only a statement", "Who writes declarations": see [decl.md](../decl.md). What happens when it is written wrong: see [decl-detail.md](../decl-detail.md). "Its own output and exit code": see [main.md](main.md). How `aos call` uses a declaration: see "aos call looks at the declaration first" in [req.md](req.md). Below, X is the object asked about.

## aos decl

`aos decl X [words…]` prints how X declares it can be called.

```
$ aos decl X
.	{"help": "a mail box"}
req a ls	{"help": "list the letters", "changes": false}
req a send	{"help": "send a letter, the text on stdin"}

$ aos decl X a
req a ls	{"help": "list the letters", "changes": false}
req a send	{"help": "send a letter, the text on stdin"}

$ aos decl X req a send --to /abs/root hello
req a send	{"help": "send a letter, the text on stdin"}
```

- It finds X's declaration per ".decl" and answers from it. A tool folder counts as one `exec` entry per "Who writes declarations". The answer is what X says, not what `aos` knows.
- One entry a line: the key, a TAB, the entry's value as one line of JSON.
- No words: print all of them, `.` first, the rest sorted by key.
- Words: print every entry whose key starts with these words. If the first word is `exec` or `req`, only that side is looked at; otherwise both sides are, comparing the words after `exec` or `req` in the key. A `<name>` in a key fits any one word. Only `.`: print the `.` entry alone.
- No key starts with these words: print the entry found per "Which declaration entry answers". When the first word is not `exec` or `req`, look on each side per "Asking without a side" and print what is found.
- What is written wrong (a file that cannot be read, a key two files clash on, an entry that does not fit): one warning line each, on stderr. The exit code does not change because of them.
- X is required. Omission is a usage error.

### aos decl calls nothing

- It sends no request, does not run X, and runs no other program. It only reads files.
- An X that is not running is asked the same way.
- It does not check whether X accepts requests or can run, and does not judge whether the words are right.
- While the declaration does not change, asking again prints the same.

### Exit codes of aos decl

| Exit code | When |
|---|---|
| 0 | At least one entry was printed |
| 1 | X exists and declares nothing for these words. Stdout is empty; stderr says one sentence |
| 2 | Wrong use: no X, X does not exist, or a flag before X |

X declares nothing when: there is no `.decl` and it is not a tool folder, X is a file, or no entry answers (an empty `.decl` folder too).

## Details

### aos decl

- `aos decl .` asks about the current folder. `aos decl X .` asks only for the `.` entry.
- X is written as `aos exec` takes it, a path. Words after X are not joined into a path, and `X/<word>/.decl` is not looked at.
- Words starting with `-` before X are flags, and none is taken now: exit code 2. An X that starts with `-` is written after `--`.
- Keys are sorted by character order.
- A warning line is `aos: warning: ` and one sentence saying which file, which key, and why it does not count.

### Exit codes of aos decl

- The sentence is one `aos: ` line naming X and the words and saying that nothing is declared and why, for example `aos: X a ls: nothing declared (X has no .decl)`.
- X is an aspect folder with no `.decl`: one more line; see "Hints about aspect folders" in aos-spec/base/ext.
