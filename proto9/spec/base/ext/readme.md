This file is the aos extension spec: which sibling domains or extensions each level of a running thing actually carries; how to see them, add them now, and remove them, and what to write in the source folder.

# ext: the extension spec

← [base](../readme.md)

Each level can have an `ext` request covering what that level carries: `ls` lists, `add` adds now, and `rm` removes now. What is carried at the start is written in the meta at each level of the source folder; once running, it is recorded in `meta.json` at each level of the instance.

Not every level needs this request: a level that uses it says so in its spec. This spec is for those writing that level's spec and those implementing the `ext` request.

## Why

Which domains or extensions a running thing carries must be visible, must be possible to add and remove without a restart, and must stay the same after a stop and start. This spec defines the `ext` request shared by every level and where to record what is carried at the start and what changes while running.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | The `ext` request with `ls`, `add`, `rm`; carrying is not one more under it; what to write in the source folder; the list in the instance; the list is a record |
| Details | [main-detail.md](main-detail.md) | Edge cases of several rules in main: the order of `ls`, what `add` and `rm` print and their exit codes, when the meta is broken, when the `"meta"` key of `.aosm` is wrong, how the four keys are recorded |
| Branch | [as.md](as.md) | as: a domain that others can add says in its own spec what happens when it is added (a branch `as-<name>`, or in main for a domain that exists only as an extension), covering at least four things |
| Branch | [aspect.md](aspect.md) | aspect: a listed name's folder of the same name is an aspect folder of X; the agreement from registration to `rm`, what each side promises, two spellings of one call, the hints `aos` gives; details at the end |
| Declaration | [decl.json](decl.json) | The decl file of this interface, `aos-spec/base/ext`: X takes requests (the sub-check of `aos-spec/base/req`) and `ext ls` exits 0. The pages above say what the words mean |
| Declaration | [decl/](decl/) | More decl files of this interface, one per page checked (`main`, `aspect`): `ext help` and `ls` lines, the four keys of `X/meta.json` and the names `ls` gives, the hints and the two spellings of an aspect folder |
| Test | [test/](test/) | Checks run with `--test`: the generic `ext-main.sh` and `ext-record.sh` take `<ext-name> <level words…>` and check ls, add, rm, refusals and the four keys of `meta.json` |

Runnable files: the scripts of `test/` (run only with `--test`).
