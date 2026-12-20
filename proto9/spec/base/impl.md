This file is the implementation file of the base spec: what the shipped `aos` command and the shipped procs choose where the spec leaves it open.

# base: implementation

← [base](readme.md)

Nothing in this file is required by the spec: another implementation may choose differently.

## aos help starts nothing

`aos` waits 2 seconds for each side: for the reply to the request, and for the program it runs with `help`. After that it stops the program, and counts that side as failed.

## The shipped checker

The shipped checker is the program `bin/aos-decl-check` (source `proto9/lib/base/decl-check`); `aos decl --check` runs it. The default `use` of the inst way is `aos-inst`, found beside the checker.

- It runs the requires of one decl file one after another, and reads and resolves `$ref` once per file.
- It is a Python program; each require starts one process (shell way) or two (inst way, `aos-inst` and its command).
