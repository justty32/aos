This file explains how the specs in spec-new are split, laid out, and written: splitting is covered here (the four blocks and their order), layout in structure.md, and writing in writing.md.

# spec: how specs are split, laid out, and written

← [spec-new](../readme.md)

Read these three files before writing or changing a spec in spec-new. These three files are rules; they are not themselves split into the four blocks.

## How to split

- Splitting: which blocks a spec has and which comes first. This section.
- Layout: which files the blocks go in, file names, sizes, and when a file becomes a folder. See [structure.md](structure.md).
- Writing: wording, layout inside a file, links, and word choice. See [writing.md](writing.md).

### A spec has four blocks

Write them in this order and read them in this order:

| Block | What goes in it |
|---|---|
| Intro | A few sentences: what this is and who it is for. Why it exists goes in "Why" |
| Main | What the spec cannot stand without: the main idea and its few rules |
| Branches | What main still stands without, and what you need not read unless you get there, for example an agent's maps, hooks and events |
| Details | What does not change a rule's meaning and only fills it in so it can be followed, for example formats, flags, exit codes, limits, what happens on error, full sets of examples |

- Decide by what the text does in this spec, not by what kind of thing it is. For two texts about flags, the one main still stands without is a branch; the one that only fills in a rule so it can be followed is a detail.
- Branches are not divided into kinds.
- In every file, the main things come first and the details last.
- If a branch or detail has no content, do not write that section or create that file. No empty shells.
- "Main" means only this block. It does not mean a whole spec.

### Subdomains are not branches

A subdomain (for example timer or mail under agent) is another spec. It sits in the parent domain's folder and is itself split into the four blocks.

### Order

Specs have an order, as do the four blocks of a spec: later ones may mention earlier ones; earlier ones try not to mention later ones.

#### Between specs

- A later spec may mention and use an earlier one. Try not to let two specs use each other, and try not to create a loop (A uses B, B uses C, C uses A).
- When two specs need each other, first pull out the shared part and put it somewhere earlier than both. Both then mention only that shared part, as when extracting a shared interface in Java. They may mention each other only when the shared part cannot be pulled out.
- base comes first. It tries not to mention any other spec, not even its own subdomains.
- A subdomain comes after its parent: it may mention the parent, for example base/iface mentions base; the parent tries not to mention the subdomain.
- To find the order, read spec-new's `## Contents` (or index.md if it has moved there) from top to bottom. When you reach a folder, finish everything under it before continuing. Example: base → base/iface → the next spec. spec/ does not count: it contains the rules for writing specs and is not part of this order.

#### Inside one spec

Follow the order of the four blocks: intro and main try not to mention branches or details; branches try not to mention details. Details may mention main and branches; branches may mention main.

Define a term before using it: among the rules in main, a later rule may use an earlier rule's terms; an earlier rule tries not to use a later rule's terms.

#### What counts as a mention

- Writing its name (`aos-spec/<path>`) or linking to it counts.
- Using a later spec's concepts also counts: its nouns, formats, and rules. Examples, side notes, and comparisons count too. Example: base does not contain kernel, agent, or request.
- These do not count: a listing that only gives file names and one sentence on what each is, such as `## Contents` or index.md, and a usage.md that only lists and points.

### A domain's own split

If a domain's readme.md states its own way to split, follow it; otherwise, follow these three files.

## Contents

| File | What it is |
|---|---|
| [structure.md](structure.md) | How specs are laid out: where branches and details go, file names and sizes, when a file becomes a folder, the entry file, runnable files, headings and topics |
| [writing.md](writing.md) | How specs are written: wording, what to leave out, layout (with why and terms used), links, word choice |
