This file is the entry of the Python part of the implementation spec: how Python code for aos is laid out and written, on top of the rules for every language.

# py: Python

← [impl](../readme.md)

Python code follows main of aos-spec/impl first. This spec adds what is particular to Python: what an entry and a module look like, how modules are found and imported, how a failure travels inside a program, how other programs are run and files written, style, and the check to run. The branch os.md covers what differs between unix and Windows.

The examples come from `proto9/aos`, `proto9/tool/speccheck`, and `proto9/experiments/agent-1207`.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Entries and modules, imports, errors, processes and files, style, checking |
| Branch | [os.md](os.md) | On unix and on Windows: one module holds what differs, socks, files, running programs |

Runnable files: none.
