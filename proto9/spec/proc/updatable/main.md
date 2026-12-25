This file contains main of the updatable spec: what updatable promises, carrying on after a new install, items and the base, the three-way rule, `src diff`, `src merge`, what follows by itself, what a merge leaves, and what is not checked here.

# updatable: main

← [updatable](readme.md)

`src`, "Unknown calls", help: see aos-spec/proc and aos-spec/base. Kept paths and `$AOS_HOME/`: see aos-spec/proc/portable. The list in the instance (`ext`, `ext-original`): see aos-spec/base/ext. An agent's items: see "Following the source" in aos-spec/agent (main, starting again). Below, X is a proc and S the source `X src` names.

## What updatable promises

An updatable X keeps two promises:

- After the install is replaced (stop the tree, remove `$AOS_HOME`, install again at the same path, start the tree), X carries on from its own instance, or it refuses to start and says which file it cannot read.
- When asked with `src merge`, X takes the defaults S changed since X took them, and keeps what was changed on X.

A merge is never done by itself: starting again carries on from the instance, as before. Moving an install or a tree is portable's matter, not this one's.

## Carrying on after a new install

What X kept in its own instance is read by the new install's programs.

- When a kept file is there but X cannot read it (not the shape it expects, or not readable at all), X does not start. It writes one English line to its log or stderr, naming the file and why, and exits non-zero. It leaves the file as it was.
- X never treats such a file as "nothing kept" and never writes over it. A file that is not there is "nothing kept".
- One exception: a list in the instance that cannot be read (aos-spec/base/ext) is replaced for this run by S's list, with a warning, and is not written over; X starts.
- No kept file carries a format number, and nothing converts an old file. A file the new install cannot read is a fact to report, not to guess around.

## Items and the base

An item is one default X copied from S when it first started and keeps in its own instance from then on, so a later change to S does not reach X by itself. Each kind lists its items and names each one by the words that read it (for an agent: `agent system`, `agent tools <name>`, `agent ext <name>`).

For each item X keeps its base: the value it took from S, at its first start or at its last `src merge`. "Absent" is a value: an item S did not have has the base "absent".

- The base is kept in X's own instance, in the same kept file as the item or beside it, as `ext-original` sits beside `ext`.
- A path in the base under `$AOS_HOME` is written `$AOS_HOME/<rest>`, as any kept path is (aos-spec/proc/portable). So a moved install does not look like a change.
- An X started before it kept a base has no base: see the rule below.

## The three-way rule

For each item, with b the base, s what S has now and x what X has now (each a value or absent), compared after `$AOS_HOME/` is folded in:

| Case | Decision | What `src merge` does |
|---|---|---|
| s = b, x = b | none | Nothing |
| s = b, x ≠ b | `keep` | Nothing: only X changed it |
| s ≠ b, x = b | `take` | X takes s (absent s: X drops the item) |
| s ≠ b, x = s | none | Nothing: both made the same change |
| s ≠ b, x ≠ b, x ≠ s | `conflict` | X keeps x |

With no base, an item with x = s has no decision and every other item is a `conflict`.

An item X dropped stays dropped while S does not change it. There is no mask: a default the admin deleted is not put back.

## src diff

`X src diff`: print what `src merge` would do now, one line per item with a decision, and change nothing. Exit code 0.

- A line is the decision (`take`, `keep` or `conflict`), one space, and the item's words: `take agent system`.
- Items with no decision are not printed. An X that copied nothing from S prints nothing.

## src merge

`X src merge`: do what `src diff` prints, then make the base of each item what S has now.

`X src merge <item>...`: the same for the named items only. An item is named by its words as `src diff` prints them, one argument per item: `src merge "agent tools x" "agent system"`. An item not named keeps its value and its base, so `src diff` still shows it. Naming a `conflict` means "take S's": X takes s, and what was changed on X is lost, with no copy kept; to have both, set the item on X by its own word (`agent system set`) instead. Naming a `keep` changes nothing. A name `src diff` does not print is exit 2, nothing done. An X with no base writes none while an unnamed item is left.

- Each `take` is done the way the item's own word does it (`ext add`, a tool added or set, the system text set). It takes effect from the next call; a call in progress finishes as usual.
- After the merge, X prints the lines `src diff` would have printed before it (with items, those of the named ones). A `conflict` not named keeps X's value; S's value is read on S itself (`S agent system`). With no items named its base is now what S has, so the next `src diff` says `keep`.
- A `take` that fails prints `failed`, one space, the item's words, then why, in English, on the same line. The item keeps its old value and its old base, so the next merge tries again. The exit code is then 1.
- With no decision to make, only the bases are written (an X with no base gets one). Exit code 0.
- `X src merge` takes no flags: a flag, like any name that is no item, is exit 2, nothing done. A proc with no items takes no names.

## What follows by itself

These are read where they are each time, so they follow S or the install without a merge:

- Programs in the install, and the small programs in S that run them (aos-spec/proc/portable).
- Files X reaches by path in S, such as a tool's program: a change to the file is seen at the next call; a new or removed file is an item.
- What a kind reads from S on each start, such as an agent's timers from the source, or what it reads from S while running, such as an llm kernel's model list.

## What a merge leaves

- History and letters: the talk so far was held under the old defaults and stays.
- A coding CLI's screen behind an eca keeps the system text it opened with until it is opened again.
- Env values, cwd, the kernel's registry.

## Not checked here

The decl of this folder only reads. It cannot change S, merge, or replace an install. The harness `updatable-follow` of proto9/test changes a copy of a source and items on a running agent, merges, and checks each case of the three-way rule; it also gives an agent a kept file it cannot read and checks the agent refuses to start and the file is unchanged, and replaces the install and checks every proc carries on.
