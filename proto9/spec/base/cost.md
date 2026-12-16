This file is the branch "declared cost" of the base spec: an object may say in `.cost` what calling it costs; `.cost` is a table or a program; how one cost is written, which entry answers, the lines an answer has, and why a declared cost is only a claim; details at the end of the file.

# base: declared cost

← [base](readme.md)

Object, metatable, "File names and lookup", "Who runs the metatable program", executable file: see main ([main.md](main.md), [main-metatable.md](main-metatable.md)). "One way to call", "Common exit codes": see [call.md](call.md). `aos cost`: see the branch [cmd/](cmd/readme.md). Below, X is the object asked about.

An object may say what calling it costs: what running it costs, what a request to it costs, or anything else it wants to say. It says so itself, in `.cost`. Whoever wants to know before calling asks with X and words, and nothing is called. The rules here say what `.cost` holds and what an answer looks like. The shipped command that asks is "aos cost" in the branch cmd.

## .cost

`X/.cost` holds what X declares about its own costs. It is X's own statement.

- Declaring is optional. An object with no `.cost` declares nothing.
- `.cost` is one of two things. An executable file is a program: it is run with the words asked about (see "A .cost program"). Any other file is a table (see "The cost table").
- It is found the way a metatable is found, per "File names and lookup", with the name `cost`. So it sits where X's `.exec` sits.
- Only a folder has one. Lookup does not go upward, and `.cost` is not passed down.
- `.cost` is not a reserved name, and asking about a cost is not a base operation.

## The cost table

A table is a JSON object. Each key is the words of a call; its value is the cost of making that call once (see "One cost").

```
{
  ".": {"disk": 120000000},
  "exec": {"mem": 500000000, "sec": null},
  "req": {"sec": [0, 1]},
  "req a say": {"calls": [1, 50], "out": [1, 32000]}
}
```

| Key | What it is about |
|---|---|
| `exec`, or `exec` and more words | Running X with those words: `aos exec X <words>` |
| `req`, or `req` and more words | Sending X those words as a request: `aos req X <words>` |
| Any other words | What X says they mean |
| `.` | X as a whole, not one call. What it means is up to X |

- The words in a key are joined by one space, in the order they have in the call.
- A key also answers for longer calls that start with its words (see "Which entry answers"). So arguments need not be in a key.

## One cost

A cost is a JSON object. Each key names one kind of cost; its value says how much of it one call takes.

| Value | Meaning |
|---|---|
| A number | About this much |
| `[low, high]` | Between these two numbers |
| `null` | Some, and X does not say how much |
| An object | The same kind split finer; each of its values is again one of these |
| A string | Words for people. A program does not compute with it |

- A kind that is not written is not declared. It is not zero: a kind that costs nothing is written `0`.
- Each kind keeps its own unit. Kinds are not converted into one number.
- X picks the names. To be understood by something that measures a cost, X uses the name that one uses.
- A whole cost may be one number in place of the object: a coarse cost, whose meaning is up to X.

Example: `{"token": 10, "sec": 1}`; finer, `{"token": {"in": 6, "out": 4}, "sec": 1}`; coarse, `7`.

## Which entry answers

A cost is asked about with X and words: the words of a call, starting with `exec` or `req`, or any other words.

- The entry whose key is all the words answers. When there is none, the last word is dropped and the rest is tried, down to the first word alone.
- The `.` entry does not answer for other words.
- No entry found: X declares nothing for these words.
- Asked with no words, a table answers with all its entries: `.` first, then the others sorted by key.

Example: with the table above, `req a say hello` is answered by `req a say`, `req a ls` by `req`, and `stat` by nothing.

## The cost lines

An answer is on stdout, one line per entry: the key that answered, a TAB, and the cost as one line of JSON. The exit code is 0.

```
req a say	{"calls": [1, 50], "out": [1, 32000]}
```

- The first field shows how close the answer is. Asked `req a ls`, a line that starts with `req` is what X says of every request.
- When X declares nothing for the words, stdout is empty and the exit code is 1.
- The same table and the same words give the same lines.

## A .cost program

A `.cost` that is an executable file is run with the words asked about as its argv. It answers on stdout.

- With words, it prints lines per "The cost lines" and ends with 0; the first field is the words it answers for. When it declares nothing for them, it prints nothing on stdout and ends with 1.
- With no words, what it prints is up to it. It should print all it declares, in the same lines.
- It only answers: it changes nothing, starts nothing, spends nothing, does not wait for stdin, and ends quickly.
- It is run like a metatable program, per "Who runs the metatable program": by whoever asks, with that one's env, cwd, and permissions. `AOS_OBJ` is X, and `AOS_OP` is `cost`.
- Whoever asks need not wait for it without end. Giving up counts as X declaring nothing.

## A declared cost is a claim

A declared cost is what X says about itself before the call. Nobody verifies it.

- Whether to rely on it is up to whoever reads it, and each side bears its own risk.
- It is not a measurement. What a call took is what is measured afterwards; the two can be compared.
- It is not a promise. `.cost` can change at any time, and an answer is what it says at that moment.
- Asking does not look at whether X can be called that way now. A thing that is not running can still say what a request to it costs.
- Asking a table calls nothing: only files are read.

## Details

### .cost

With `AOS_MTPP=.aos`, the places are tried in this order. A `".cost"` key in the `"mapping"` of X's meta points to one more place, tried first.

```
X/.aoscost  X/.aos/cost  X/.cost
```

- The first place that holds a file is X's `.cost`, with links followed to the end. A folder there is treated as absent.
- Whether it is a program is decided per "What an executable file is" in the details of main.
- An object that is a file has no `.cost`.

### The cost table

A table that cannot be read, is not a JSON object, or holds a value that is not a cost per "One cost" declares nothing at all. Whoever asks says in one English line on stderr which file and why, and does not answer from the entries that could still be read.

### One cost

- In `[low, high]`, both are numbers and low is not above high.
- A cost that is an empty object says the call costs nothing X knows of.

### A .cost program

- Its argv is the words, unchanged and in the same order. Its stdin is empty. Its stderr goes where the asker's goes.
- "Recursion guard" does not apply, and no entry is added to `AOS_MT_BUSY`.
- An exit code other than 0 and 1 is passed back as it is.
