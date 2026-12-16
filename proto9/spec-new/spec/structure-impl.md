This file explains the implementation files of a spec in spec-new: what stays in the spec and what goes to `impl.md`, how `impl.md` is laid out, what is left behind when a heading moves, and what `impl/std/` is.

# structure: implementation files

← [entry](readme.md)

Where the other files go: see [structure.md](structure.md).

## Spec and implementation

The four blocks of a spec hold only what every implementation must do the same: what can be called, what comes back, and how things are laid out. What another implementation may do differently is not part of the spec. It goes in the implementation file of that domain.

The test: could another implementation do this differently and still answer every call the same way? Then it goes in the implementation file.

- How something decides inside: what a kernel lets through, makes wait, or blocks, in which order, and by which numbers.
- Which tools an implementation uses: for example bwrap, systemd, tmux, or the flags and settings of one CLI.
- A default that is only a tuning: how long a time limit is when the caller gives none.
- Any other choice our own implementation makes where the spec leaves one.

These stay in the spec:

- A default that changes what a call does or gives back: which entries a listing shows, whether something is on or off.
- A limit that is part of how a file is laid out: when it is cut or renamed, how many are kept.
- A sentence that only says something is left open ("how it is stored is up to the implementation").
- What a caller sees differ from system to system (see "Operating systems" in [writing.md](writing.md)).
- The program a domain is about, by name: an extension for one CLI names that CLI. That CLI's flags and settings go in the implementation file.

## Implementation files

| Place | What goes in it |
|---|---|
| `impl.md` | The implementation file of the spec it sits in |
| `impl/` | The same when it is over 8 KB: a folder with a readme.md, laid out like a branch that became a folder |

- From top to bottom: one sentence, the `#` ("<name>: implementation"), the ← line, then one paragraph saying that nothing in the file is required by the spec and that another implementation may choose differently.
- Sections are keyed like details: a section that fills in a rule uses that rule's heading. A choice that belongs to no rule gets a heading of its own, unique within the spec.
- `## Contents` lists it last, in a group of its own, "Implementation".
- It comes after everything else: it may mention any block of its own spec and any other spec, aos-spec/impl/std included. The four blocks do not rely on it.
- `impl` is used only for this, not as the name of a branch or a subdomain. The one exception is aos-spec/impl at the top of the tree, the spec for how code is written.
- A spec with nothing to put there has no implementation file. No empty shells.
- What the file says is what our implementation chooses now. It is written like a spec (see [writing.md](writing.md)), and a checker does not judge an implementation by it.

## When a heading moves

Headings are citation keys, so a heading does not disappear when its content moves to the implementation file.

- A whole rule moves: its heading stays where it was, with one sentence saying the rule is the implementation's choice and pointing to the implementation file. The section there has the same heading.
- Part of a rule moves: the rule stays, and the section in the implementation file has the rule's heading. Nothing more is left behind.
- A details section left empty by the move is removed; the rule's heading is still in main or in its branch.

## impl/std

aos-spec/impl/std holds the choices of the standard implementation that several domains share, by topic, for example cost and limits.

- A kernel's internal logic is free. The standard implementation is one implementation, the one we provide; anyone can build another, decide differently, and still follow the specs.
- One domain's own choices are in that domain's implementation file. It mentions aos-spec/impl/std for what it shares with the others.
- The folders under aos-spec/impl/std are laid out like any spec folder.
