This file explains how the specs in spec-new are written: wording, operating systems, what to leave out, layout (with why and terms used), links, and word choice.

# writing: how specs are written

← [entry](readme.md)

## Wording

- Plain English, short sentences, one thing per sentence.
- Write only about the present: what the rule is now. Why this spec exists goes only in "Why" in readme.md. Do not write why something changed, how it was decided, or what it used to look like.
- Where an example works, give one example instead of adjectives. Short examples stay in the rule; full sets go in details.

Avoid these:

| Avoid | Do instead |
|---|---|
| Openers ("This section describes…", "Below we introduce…") | Start with the content |
| Closing summaries, a wrap-up line per paragraph ("In short…", "Overall…") | Delete |
| "It is worth noting that", "It should be emphasized that", "Note that" | Delete; state the thing |
| "Not only… but also…" | Split into two sentences, or keep one half |
| Lists padded to three items | Write as many items as there are |
| Vague adjectives (powerful, flexible, robust, clear, seamless) | Delete, or replace with a concrete behavior or number |
| Several bold phrases in one paragraph | At most one per paragraph, only for words a reader would miss |
| Sentences chained with dashes | Split, or use a colon or parentheses |

## Operating systems

Specs do not bind to one operating system: an implementation on unix and one on Windows both follow them.

- Main says what must hold, not which system call or command gets it there. Example: "kill it by force", not "send SIGKILL".
- What differs by system goes in details (`<name>-detail.md`), one line per system ("On unix: …", "On Windows: …"). Which tool an implementation uses on a system goes in the domain's implementation file (see [structure-impl.md](structure-impl.md)). How code is written goes in aos-spec/impl.
- A spec that cannot work without one system's facility (FUSE, namespaces) says plainly what it needs and where it runs.
- A system's own name used as an example ("for example SIGTERM") is fine.

## What to leave out

- Sources: the user's words, who decided what on which day, dates and paragraph numbers, links to the basis. A spec states only the current rules; it does not trace where each rule came from.
- Source tables (`map.md`, `map/`).
- Status labels such as "draft" or "pending review".

## Layout

A spec file, from top to bottom:

```
<one sentence: what this file is>

# <name>: <short title>

← [one level up](../readme.md)

<a few sentences of intro, naming the topics of main>

## Why
## Main
<terms used>
### <a rule's heading>
## Branches
## Details
### <the same rule's heading>
```

The four blocks follow "How to split" in [readme.md](readme.md); omit blocks with no content. The last section of a folder's readme.md is `## Contents` (in index.md when too long).

- Why: only in readme.md, optional. Why the spec exists and what it solves, in two or three sentences. Present tense; no "originally", "later", "changed to", "used to", "previously", no dates, names of people, or paragraph numbers. Follow the order: try not to mention specs that come later.
- Terms used: which terms are defined in which spec, and what X stands for; optional. One paragraph before the first rule of the file, not its own section or part of the intro. While the whole spec is in readme.md, it goes under `## Main`.
- One `#` per file, right below the first-line sentence. `##` is for why, the four blocks, and topics; rules and subtopics under them use `###` and `####`; never `#####`. When a block moves to its own file (main.md, main-detail.md, a branch file), that file's `#` reads "<name>: <block or that branch>" and rules start at `##`; in a file with topics, topics are `##` and rules `###` (see "Topics" in [structure.md](structure.md)). To split a rule further, use the next subheading level.
- Rules are not numbered "1. 2. 3.": one heading per rule. A heading may start with `(1)`, `(2)`, …, but no other numbering; it can have subheadings under it. Inside a section, write plain paragraphs or `-` lists; lists do not use `1.` either.
- To mention a rule elsewhere, write its heading text. Do not write "rule N", and do not include the `(1)`, `(2)` prefix.
- Use markdown's own formatting: headings, lists, tables, code blocks, block quotes. Do not invent numbering or indentation formats, such as plain-text rule blocks indented four spaces.
- Use tables only for comparison: every row has the same columns and is read across. When only one column has something to say, write a list.
- Examples of commands, path trees, and file contents go in code blocks; file names, commands, and key names inside a sentence go in `` ` ``.
- One thing per paragraph, within three or four sentences.

## Links

- Link only to three kinds of files: files in the same folder (`structure.md`), one level up (`../readme.md`), or one level down (`<subfolder>/readme.md`).
- Never jump two levels or more: no `../../…`, `../<other folder>/…`, or `<subfolder>/<grandchild folder>/…`.
- To mention another spec, write its name without a link, in the form `aos-spec/<path>`; where possible, mention only specs that come before yours (see "Order" in [readme.md](readme.md)). Example: agent/goal mentioning kernel writes `aos-spec/proc/kernel`.
- To mention something outside the specs, write its path in the repo without a link, e.g. `proto9/install`.
- No "previous" or "next" navigation. The ← line under the heading only points one level up: a file in a folder points to that folder's readme.md; a readme.md points to the entry one level up. The readme.md at the top of the whole tree has no ← line and no link out of the tree: the tree is also installed elsewhere, where nothing is above it.

## Word choice

- Call kernel and daemon by their real names; do not use metaphors as names.
- Write handle as "handle"; do not swap in another name for it.
- Write "compile" and "recompile", not "generate" or "regenerate"; write "static linking" and "dynamic linking", not "copy" or "borrow".
- Identifiers in programs (variable names, file names, key names) are written as they are.
