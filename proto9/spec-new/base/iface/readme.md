This file is the aos interface spec: use one object A to describe what another object target should look like, and judge whether target matches.

# iface: the interface spec

← [base](../readme.md)

A can be an executable file, a readable file, a writable file, or a folder. Apply the five rules in main in order; a folder can also be compared directly by its layout. This spec is for interface authors and checker authors.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Five ways to judge: executable file, readable file, writable file, folder with an entry, comparing layouts |
| Details | [main-detail.md](main-detail.md) | Edge cases of "Comparing layouts": how to point to the meta, the keys of layout, order of checks, mismatches and interface errors |
| Subdomain | [check/](check/readme.md) | Interface checker (iface-check): the thing that judges by these five rules, how it is called and answers, and which calls it makes on a target; a separate spec |

Runnable files: none.
