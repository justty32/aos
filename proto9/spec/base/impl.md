This file is the implementation file of the base spec: what the shipped `aos` command and the shipped procs choose where the spec leaves it open.

# base: implementation

← [base](readme.md)

Nothing in this file is required by the spec: another implementation may choose differently.

## aos help starts nothing

`aos` waits 2 seconds for each side: for the reply to the request, and for the program it runs with `help`. After that it stops the program, and counts that side as failed.

## aos cost in the standard implementation

For "A .cost program" in [cost.md](cost.md):

- `AOS_OBJ` is the absolute path of X.
- `aos` waits at most 2 seconds for the program. After that it kills the program with its children and returns 1.
- When the program returns 1, its stdout is dropped.
- A program that cannot be started gives exit code 126.
- A table's numbers are not checked for NaN or infinity: they are not rejected.

## How a running object writes

The shipped procs write each file of `X/.decl` as includes plus extras (see [decl-include.md](decl-include.md)):

- The writer knows a few interfaces of aos-spec (proc, ext, timer) and where each is mounted. It includes one when the file's entries cover every key that interface gives, `help` keys aside.
- An entry whose fields the included entry already has, equal, is left out. The rest are written as the file's own entries.
- An interface that cannot be read when writing is not included: the entries are written in full.
