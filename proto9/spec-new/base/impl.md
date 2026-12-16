This file is the implementation file of the base spec: what the shipped `aos` command chooses where the spec leaves it open.

# base: implementation

← [base](readme.md)

Nothing in this file is required by the spec: another implementation may choose differently.

## aos help starts nothing

`aos` waits 2 seconds for each side: for the reply to the request, and for the program it runs with `help`. After that it stops the program, and counts that side as failed.
