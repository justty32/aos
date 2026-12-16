This file is the entry of the implementation spec: how the code that implements aos is laid out, sized, named, and checked; the rules for every language are in main.md, those for one language in py/ and cpp/.

# impl: how implementation code is structured

← [spec-new](../readme.md)

The other specs say what a program must do. This one says how its code is arranged: which files there are, how big they may get, how they are named, how failures are reported, what a program may depend on, and what is checked before a change is handed in.

Read it before you write a new program or split an old one. Read main.md first, then the folder of the language you write in. A language folder adds to main.md and does not repeat it.

This spec has an intro and a main block only: no branches, no details. py and cpp are subdomains, each with its own main; py also has a branch on unix and Windows.

## Why

Code written by many hands drifts: one file grows until nobody reads it whole, the same logic is copied to a second place and the copies part ways, and each program reports failure in its own form. A few shared rules keep every file small enough to read in one sitting and keep programs alike where they meet.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | For every language: layout, sizes (300 lines, 200 characters; documents 4 KB and 8 KB), names, errors and output, files a program writes, dependencies, checking, comments |
| Subdomain | [py/](py/readme.md) | Python: entries and modules, imports, errors, processes and files, style, checking; a branch on unix and Windows |
| Subdomain | [cpp/](cpp/readme.md) | C++: project layout, headers and sources, build, errors, ownership, processes, style, checking |

Runnable files: none.
