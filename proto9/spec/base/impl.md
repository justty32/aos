This file is the implementation file of the base spec: what the shipped `aos` command and the shipped procs choose where the spec leaves it open.

# base: implementation

← [base](readme.md)

Nothing in this file is required by the spec: another implementation may choose differently.

## aos help starts nothing

`aos` waits 2 seconds for each side: for the reply to the request, and for the program it runs with `help`. After that it stops the program, and counts that side as failed.

## The repo's decl runner

Aos ships no decl runner. The internal harnesses `fit` and `fit-test` use `proto9/test/decl/checker/decl-check`. Its `aos-inst` sits beside it.

The report has one TAB-separated line per require (`ok`, `fail` or `optional`), then a `summary` line with `fits` or `does not fit` and `P passed, F failed, O optional failed, N files, B bad`. Exit 0 means fits, 1 does not fit, and 2 is a usage error.
