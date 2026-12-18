This file covers the "as" branch of the extension spec: domains others can add must define what happens when added, covering at least four points.

# ext: as

← [ext](readme.md)

Domain and domain name: see aos-spec/base; carry, add, remove, and the list: see main. Below, `<name>` is the domain name; X is the carrying instance (endpoint).

## A domain that can be added says what happens when it is added

If another instance can add a domain at some level, that domain's spec defines what happens. Without this definition, others must not treat it as addable.

- For a domain with its own main block that stands without being carried, define adding in a branch named `as-<name>`, or file `as-<name>.md` when split out. Example: domain `a` uses branch `as-a` and file `as-a.md`; kernel uses `as-kernel.md`.
- For a domain existing only as an extension, define adding in main, including the four points below.
- Describe behavior, not implementation: either a separate program or part of the carrying program is fine.

## At least four things about being added

- Who can carry it: instance kind, level, and prerequisites.
- Adding and removing: initial inclusion, runtime `add` and `rm` support, and their effects (including whether `X/<name>/` stays).
- Storage and requests: what goes under `X/<name>/` and where requests are accepted; whether `X/<name>` is an aspect folder, which of `X/<name>/.exec` and `X/<name>/.sock` it opens, and what happens to them after `rm` (see the branch [aspect.md](aspect.md)).
- Behavior when X stops and starts again.

Answer all four, even with "cannot" or "none". Add other points only when relevant, for example required extensions.

## Written in that domain counts as written by that level

When "Add now: add" or "Remove now: rm" in main leaves a domain-specific choice to the level's spec, defining it in that domain's `as-<name>` counts as the level defining it. For extension-only domains, use main instead.
