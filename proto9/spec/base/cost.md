This file covers the branch "declared cost" of the base spec: `.cost` tables and programs, cost values, entry selection, answer lines, and why declarations are only claims; details are at the end.

# base: declared cost

← [base](readme.md)

Object, metatable, "File names and lookup", "Who runs the metatable program", executable file: see main ([main.md](main.md), [main-metatable.md](main-metatable.md)). "One way to call", "Common exit codes": see [call.md](call.md). `aos cost`: see the branch [cmd/](cmd/readme.md). Below, X is the object asked about.

An object may declare costs in `.cost`: running costs, request costs, or anything else it chooses. Before calling, a caller can query X and words without making the call. These rules define `.cost` and its answers. The shipped query command is "aos cost" in the branch cmd.

## .cost

`X/.cost` contains X's own cost declarations.

- Declarations are optional. An object without `.cost` declares nothing here; an entry of its declaration may carry a cost (see "The fields of one call" in [decl-fields.md](decl-fields.md)).
- `.cost` is either an executable program, run with the queried words (see "A .cost program"), or any other file, treated as a table (see "The cost table").
- Find it like a metatable per "File names and lookup", using the name `cost`. It therefore sits where X's `.exec` sits.
- Only folders have `.cost`. Lookup does not go upward, and declarations are not passed down.
- `.cost` is not reserved, and querying cost is not a base operation.

## The cost table

A table is a JSON object. Each key contains call words; its value is the cost of one call (see "One cost").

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
| `exec`, or `exec` followed by words | Running X with those words: `aos exec X <words>` |
| `req`, or `req` followed by words | Sending X those words as a request: `aos req X <words>` |
| Any other words | Whatever X defines them to mean |
| `.` | X as a whole, not one call; meaning chosen by X |

- Join key words with single spaces in call order.
- A key also covers longer calls beginning with its words (see "Which entry answers"), so arguments need not appear in the key.

## One cost

A cost is a JSON object. Each key names a kind of cost; its value gives the amount for one call.

| Value | Meaning |
|---|---|
| A number | Approximately this amount |
| `[low, high]` | Between these numbers |
| `null` | Some, without an amount declared |
| An object | Finer divisions of the same kind, each using one of these value forms |
| A string | Text for people, not computation |

- An omitted kind is undeclared, not zero. Declare a free kind as `0`.
- Each kind keeps its own unit; do not combine kinds into one number.
- X chooses names. To be understood by a cost-measuring program, use that program's names.
- The entire cost may instead be a number: a coarse cost whose meaning X defines.

Example: `{"token": 10, "sec": 1}`; finer, `{"token": {"in": 6, "out": 4}, "sec": 1}`; coarse, `7`.

## Which entry answers

Query with X and words: call words beginning with `exec` or `req`, or any other words.

- Use the entry matching all words. If absent, drop the last word and try again, down to the first word alone.
- The `.` entry does not answer other words.
- If no entry matches, X declares nothing for these words.
- Without words, a table returns all entries: `.` first, then the rest sorted by key.

Example: in the table above, `req a say hello` matches `req a say`, `req a ls` matches `req`, and `stat` matches nothing.

## The cost lines

Answer on stdout with one line per entry: matching key, TAB, cost as single-line JSON. Exit code 0.

```
req a say	{"calls": [1, 50], "out": [1, 32000]}
```

- The first field shows how specific the answer is. For `req a ls`, a line beginning with `req` declares a cost for every request.
- If X declares nothing for the words, leave stdout empty and return exit code 1.
- The same table and words give the same lines.

## A .cost program

Run an executable `.cost` with the queried words as argv. It answers on stdout.

- With words, print lines per "The cost lines" and return 0; the first field contains the words covered by the answer. If nothing is declared, print nothing and return 1.
- Without words, output is up to the program. It should print all declarations in the same line format.
- Only answer: change nothing, start nothing, spend nothing, do not wait for stdin, and finish quickly. Spending nothing means no managing party's reading goes up because of it: for example, it calls no llm and sends no paid request.
- Run as a metatable per "Who runs the metatable program": on the querying side, with its env, cwd, and permissions. `AOS_OBJ` is X; `AOS_OP` is `cost`.
- The querying side need not wait indefinitely. Giving up counts as X declaring nothing.

## A declared cost is a claim

A declared cost is X's statement about itself before a call. Nobody verifies it.

- Readers decide whether to rely on it, each at their own risk.
- It is not a measurement. Measure actual cost afterward; the two can be compared.
- It is not a promise. `.cost` may change at any time; an answer reflects only that moment.
- Queries do not check whether X currently supports the call. A stopped object can still declare request costs.
- Querying a table calls nothing; it only reads files.

## Details

### .cost

With `AOS_MTPP=.aos`, try these locations in order. A `".cost"` key in X's meta `"mapping"` adds a location tried first.

```
X/.aoscost  X/.aos/cost  X/.cost
```

- Use the first file found, following links to the end. Treat folders as absent.
- Determine executability per "What an executable file is" in the details of main.
- File objects have no `.cost`.

### The cost table

An unreadable table, non-JSON object, or table containing an invalid cost per "One cost" declares nothing. The querying side prints one English line on stderr naming the file and reason; do not use even its readable entries.

### One cost

- In `[low, high]`, both values are numbers and low does not exceed high.
- An empty cost object declares no costs known to X.

### A .cost program

- Pass argv unchanged in the same order, with empty stdin. Route stderr to the querying side's stderr.
- "Recursion guard" does not apply; add nothing to `AOS_MT_BUSY`.
- Pass exit codes other than 0 and 1 back unchanged.
