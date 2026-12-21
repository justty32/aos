This file explains how the specs in spec are laid out: where branches and details go, file names and sizes, when to split a file and when it becomes a folder, and the rules for the entry file, headings and topics. Runnable files are in structure-run.md; implementation files are in structure-impl.md.

# structure: how specs are laid out

← [entry](readme.md)

## Where branches and details go

While small, branches go in `## Branches`, with one heading per branch. When moved out, each branch gets its own file (see "File names and sizes"). In details, each key matches the heading of one branch.

- Details stay with their file: the details of `<name>.md` go in `## Details` at its end; when moved out, in `<name>-detail.md`.
- Details of main and edge cases that span several rules (e.g. the full list of exit codes) go in `main-detail.md` when moved out.
- For a split-off `<name>-<word>.md`, the details also go in `<name>-detail.md`.
- While the whole spec is one file, all details go in the last section, `## Details`.

## File names and sizes

### File names

| File | What goes in it |
|---|---|
| `readme.md` | Entry: intro, `## Contents` |
| `index.md` | `## Contents` moves here when it is too long |
| `usage.md` | Usage summary, optional: only lists usages and points to the rules that define them; no rules of its own |
| `main.md` | Main |
| `<word>.md` | One branch, e.g. `hook.md`; hyphens are allowed, e.g. `as-kernel.md` |
| `<name>-<word>.md` | Split off from `<name>.md` by concept, e.g. `main-metatable.md` |
| `<name>-detail.md` | Details of `<name>.md`, e.g. `main-detail.md`, `hook-detail.md` |
| `impl.md` | Implementation file: what another implementation may do differently; outside the four blocks (see [structure-impl.md](structure-impl.md)) |
| `decl.json` | A decl file of the folder's interface: the requires that tell whether an object fits it; by hand; master tree only |
| `decl/` | One `<page>.json` per page when `decl.json` would pass 8 KB; read first (see aos-spec/base decl); master tree only; an executable in it, at any depth, is a check of its own |
| `test/` | Decl files that change things or wait (`test/*.json`), with their scripts; run only when a reader asks for them; master tree only |

- File names are lowercase English words, as short as possible. No Chinese, no numbering (no `NN-`).
- `readme`, `index`, `usage`, `main` are not used as names of branches or subdomains; `detail` is only for details; `impl` is only for the implementation file.

### Sizes

Firm limits: `readme.md` 4 KB, every other file 8 KB.

- If the whole spec is still small (all four blocks fit in readme.md within 4 KB), keep all four blocks in readme.md.
- If readme.md is over 4 KB, main moves to `main.md`, its details to `main-detail.md`, and each branch to its own file. readme.md keeps only the intro ("Why" counts as part of the intro block) and `## Contents`.
- If `<name>.md` is over 8 KB, details move to `<name>-detail.md`; split the rest by concept into `<name>-<word>.md`, keeping what must be read first in `<name>.md`. Do not cut it in half by length.
- If `<name>-detail.md` is over 8 KB, split it the same way into `<name>-detail-<word>.md`. If it matches a `<name>-<word>.md`, use the same word.
- If `## Contents` has more than ten rows or would push readme.md over 4 KB, move it to `index.md` and leave one line in readme.md pointing there.
- You can merge back: when things get small, merge them back; when `index.md` has fewer than ten rows, merge it back into readme.md.

### When it becomes a folder

Split-off `<name>-*` files can stay next to `<name>.md`. When there are many, move them into the folder `<name>/`: more than five is the suggested point. Example: six `hook-*.md` files make `hook/`.

Names inside the folder:

| Before | Branch in `<name>/` | Main in `main/` |
|---|---|---|
| `<name>.md` | `<name>/main.md` | `main/main.md` |
| `<name>-detail.md` | `<name>/main-detail.md` | `main/detail.md` |
| `<name>-<word>.md` | `<name>/<word>.md` | `main/<word>.md` |
| Details of one `<word>` | `<name>/<word>-detail.md` | `main/<word>-detail.md` |

- A folder made from a branch has the same layout inside. It stays a branch of that spec: cite its rules by that spec and the heading.
- `main/` has no readme.md: the entry stays the readme.md one level up, whose `## Contents` lists each file in `main/`.

When details need their own details (a name like `<name>-detail-<word>-detail` would appear), `<name>` must become a folder.

- A spec that gains runnable files or has subdomains is a folder even with few files.
- A folder has no `.md` of the same name next to it: once `hook.md` becomes a folder, its entry is `hook/readme.md`.
- The smallest spec can be one small program (three-in-one): the four blocks go in the comment at its top.

The largest form:

```
<name>/
├── readme.md            always
├── index.md             when contents is too long
├── usage.md             usage summary, optional
├── main.md, main-<word>.md, main-detail.md
├── main/                main with many splits; no readme.md
├── <word>.md, <word>-<word>.md, <word>-detail.md   one branch
├── <word>/              a branch with many splits
├── impl.md              implementation file; impl/ when large
├── decl.json            the decl file, master tree only
├── decl/                decl files, one per page, when decl.json is big
├── test/                decl files that change things or wait, and their scripts, master tree only
├── .exec .aosm          runnable files and pointers
└── <subdomain>/         another spec, not a branch
```

## readme.md and index.md

readme.md is the entry read first: one sentence, the intro, `## Why` (optional), and finally `## Contents`. While the whole spec is small, the four blocks are here too.

`## Contents` has one row for each item at the top of the folder except readme.md, saying what it is. List in groups: main, branches, subdomains; details follow their item. List runnable files, `decl.json`, `decl/` and `test/` separately. `.exec` does not show in `ls`, so it must be listed.

After it moves to index.md, readme.md ends with one line, "For contents see index.md", with a link.

The readme.md at the top of the whole tree may also have `## How to read`, right before `## Contents`: where to start and which files to read.

## Headings

Rules are not numbered "1. 2. 3."; each rule has one heading.

- Every rule in main and in branches has a heading; it can have subheadings under it.
- Details do not get their own names: under `## Details`, use the same heading text as the key for the matching rule. The key matches only the heading text, not the heading level.
- Within one spec (all its files together), rule headings are unique, so each detail key matches exactly one rule. When two rules would have the same name, make the headings more specific to tell them apart; do not add numbers or section names.
- A new rule goes near rules with similar content; headings that carry `(1)`, `(2)` are renumbered to match.
- A dependent rule comes right after the rule it belongs to. A new heading should start with that rule's name where possible; existing headings are not renamed. A rule that belongs to two rules follows the first; the later one mentions it by heading text. Example: a rule that belongs to exec and add follows exec.
- To remove a rule, remove the whole heading and the detail section with the same name. No empty shells.
- To rename a rule's heading, change the same-named heading in details and every place that mentions it.
- When rewriting, do not merge or remove rules: each current rule becomes one heading, split only into its main sentences and its details.

### Topics

A topic is the name of a set of features; it holds only rules.

- Count rules per file: a main or branch file with more than eight rules is split into topics by feature; with eight or fewer, it has no topics. Detail files and readme.md are not split.
- In a file with topics, topics are `##` and rules are `###`; without topics, rules start at `##` as before.
- A topic is not a rule and is not a detail key.
