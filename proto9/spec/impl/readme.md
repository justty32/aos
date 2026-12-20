This file introduces the implementation spec: code layout, sizes, names, and checks; shared rules in main.md, language rules in py/ and cpp/, standard implementation choices in std/.

# impl: how implementation code is structured

← [spec](../readme.md)

Other specs define program behavior. This spec defines code structure: files, sizes, names, failure reporting, dependencies, and checks before handing in changes.

Read it before writing a new program or splitting an old one. Start with main.md, then the language folder, which adds rules without repeating main.md.

This spec has only intro and main blocks, no branches or details. py and cpp are subdomains with their own main; py also has a unix and Windows branch. std is a different kind of subdomain: it records standard implementation choices left open by specs, not code structure.

## Why

With many contributors, files grow beyond easy reading, duplicated logic diverges, and failure reports vary. Shared rules keep files small enough to read in one sitting and programs consistent at their boundaries.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Shared language rules: layout, sizes (code 900 lines and 24 KB, 200 characters; documents people read 4 KB and 8 KB, three times for agents), names, errors and output, written files, dependencies, checks, comments |
| Subdomain | [py/](py/readme.md) | Python: entries, modules, imports, errors, processes, files, style, checks; a unix and Windows branch |
| Subdomain | [cpp/](cpp/readme.md) | C++: projects, headers, sources, builds, errors, ownership, processes, style, checks |
| Subdomain | [std/](std/readme.md) | Choices shared by domains in our standard implementation (cost and limits); domain-specific choices belong in each domain's `impl.md` |

Runnable files: none.
