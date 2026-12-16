This file covers the "as" branch of the extension spec: a domain that others can add says in its own spec what happens when it is added, covering at least four things.

# ext: as

← [ext](readme.md)

Domain and domain name: see aos-spec/base; carry, add, remove, and the list: see main. Below, `<name>` is that domain's domain name, and X is the instance (the endpoint) that carries it.

## A domain that can be added says what happens when it is added

If a level of another instance can add a domain, that domain's spec says what happens when it is added. If it does not, others must not treat it as something they can add.

- If the domain has its own main block and stands without being carried: what happens when it is added is written as a branch named `as-<name>`; moved to its own file, the file is `as<name>.md` (no hyphen). Example: for domain `a`, the branch is `as-a` and the file is `asa.md`; kernel's is `askernel.md`.
- If the domain exists only as an extension of others: what happens when it is added is its main block, and the four things below go straight into the main block.
- Write only the behavior, not how it is done: a separate program or a part of the program that carries it are both fine.

## At least four things about being added

- Who can carry it: which kind of instance, at which level, and what it requires.
- Adding and removing: how it counts as added at start, whether `add` and `rm` work while running, and what adding and removing each do (including whether `X/<name>/` stays).
- Where its things are: what goes under `X/<name>/`, and where it accepts requests.
- What happens to it when X stops and starts again.

Answer all four, even when the answer is "cannot" or "none". Write anything else only if there is something, for example which other extensions it needs.

## Written in that domain counts as written by that level

Where "Add now: add" and "Remove now: rm" in main leave something to the level's own spec, and it belongs to one domain, writing it in that domain's `as-<name>` (or, for a domain that exists only as an extension, in its main block) counts as that level's spec writing it.
