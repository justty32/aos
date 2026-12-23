This file explains implementation files in spec: what stays in the spec, what goes in `impl.md`, its layout, what remains when a heading moves, and `impl/std/`.

# structure: implementation files

← [entry](readme.md)

For other files, see [structure.md](structure.md).

## Spec and implementation

A spec's four blocks contain only what every implementation must do the same way: available calls, their results, and layout. Anything another implementation may do differently belongs in that domain's implementation file, not the spec.

The test: could another implementation do this differently and still answer every call the same way? If so, put it in the implementation file.

- Internal decisions: what a kernel allows, delays, or blocks, in what order, and based on which numbers.
- Implementation tools: for example bwrap, systemd, tmux, or one CLI's flags and settings.
- Defaults used only for tuning: a time limit when the caller gives none.
- Other choices our implementation makes where the spec leaves a choice.

Moving a choice there frees whoever writes another implementation. It does not by itself free the kernel, caller, or user of ours. For them, the file says who may change each choice (see "Implementation files").

These stay in the spec:

- Defaults that change what a call does or returns: which entries a listing shows, whether something is on or off.
- Limits governing file layout: when to truncate or rename files, how many to keep.
- Sentences that only leave something open ("how it is stored is up to the implementation").
- Differences callers see between systems (see "Operating systems" in [writing.md](writing.md)).
- The program a domain is about, by name: an extension for one CLI names that CLI. Its flags and settings go in the implementation file.

## Implementation files

| Place | What goes in it |
|---|---|
| `impl.md` | The implementation file for its spec |
| `impl/` | The same content when it exceeds 8 KB: a folder with readme.md, laid out like a branch that became a folder |

- From top to bottom: one sentence, the `#` ("<name>: implementation"), the ← line, then a paragraph saying the spec requires nothing in this file and other implementations may choose differently.
- Sections use keys like details: a section filling in a rule uses that rule's heading. A choice belonging to no rule gets its own heading, unique within the spec.
- `## Contents` lists it last, in its own group, "Implementation".
- It comes after everything else: it may mention any block of its own spec and any other spec, including aos-spec/impl/std. The four blocks do not depend on it.
- Use `impl` only for this, not as a branch or subdomain name. The sole exception is aos-spec/impl at the tree's top, the spec for writing code.
- A spec with nothing to put there has no implementation file. No empty shells.
- The file states our implementation's current choices. Follow spec writing rules (see [writing.md](writing.md)); nothing uses this file to judge an implementation.
- For each choice left to us, the file names who may change it without editing code, the default, and where the value in force is seen, or it says "not settable yet". Write this when you add or change a choice; existing choices get it when their section is next changed.
- When the program of the folder's interface is too large to live in the folder as `.exec`, this file names where it is (see [structure-run.md](structure-run.md)).

## When a heading moves

Headings are citation keys, so they remain when their content moves to the implementation file.

- If a whole rule moves, keep its heading in place with one sentence saying it is the implementation's choice and pointing to the implementation file. Use the same heading there.
- If part of a rule moves, keep the rule and use its heading in the implementation file. Leave nothing else behind.
- Remove a details section emptied by the move; the rule's heading remains in main or its branch.

## impl/std

aos-spec/impl/std holds standard implementation choices shared by several domains, grouped by topic, for example cost and limits.

- A kernel's internal logic is free. The standard implementation is the one we provide; anyone can build another, make different decisions, and still follow the specs.
- A domain's own choices go in its implementation file, which mentions aos-spec/impl/std for shared choices.
- Folders under aos-spec/impl/std follow the same layout as any spec folder.
