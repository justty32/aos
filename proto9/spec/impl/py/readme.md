This file introduces the Python implementation spec: Python code layout and writing rules, in addition to shared language rules.

# py: Python

← [impl](../readme.md)

Python code first follows main of aos-spec/impl. This spec adds entry and module forms, module lookup and imports, failure propagation, running programs, writing files, style, and checks. os.md covers unix and Windows differences.

Examples come from `proto9/lib` and `proto9/spec/spec/.exec`.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Entries and modules, imports, errors, processes and files, style, checking |
| Branch | [os.md](os.md) | unix and Windows: one module for system differences, socks, files, programs |

Runnable files: none.
