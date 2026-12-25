This file contains main of the extension spec: the `ext` request with `ls`, `add`, `rm`; how carrying differs from one more under it; where the source folder specifies what is carried at the start; and where the instance records it once running.

# ext: main

← [ext](readme.md)

Request, endpoint, exit code: see aos-spec/base/req; domain, meta, and the `"meta"` key of `.aosm`: see aos-spec/base. Below, X is the running instance (the endpoint), and S is its source folder.

## Each level manages its own

`ext` is a request every level can have; it covers what that level carries. A level manages only its own: it does not list or carry anything for other levels.

- `X ext …`: which domains endpoint X itself carries; these domains are siblings of one another. Sibling domains are all managed by the `ext` of the level above them.
- `X <domain> ext …`: which extensions that domain carries. Any domain that uses `ext` puts it after its own domain name in this way.

## Carrying is not one more under it

Carrying: X itself has one more domain or extension. The endpoint is still X alone, and requests still go to X. A carried name's folder of the same name, `X/<name>`, is part of X, its aspect folder: see the branch [aspect.md](aspect.md).

One more under it: a new proc is started. It has its own endpoint, and requests for it go to that endpoint. Example: a proc started by a kernel sits at `X/kernel/procs/<proc id>` (see "Instances are in X/kernel/procs" in aos-spec/proc/kernel).

The words are kept apart: "carry" is used only for the first; "start" a proc and it "sits under" X are used only for the second.

## List: ls

`ls`: list what this level carries. The words `ext` itself accepts are printed by `ext help` (see "help" in aos-spec/base).

## Add now: add

`add <name>`: add it now, without a restart.

- Once added, it is recorded in the list in the instance (see "The list in the instance") and remains after a stop and start.
- Nothing is written back to the source folder.
- The spec of the level using this spec defines what can be added now and what happens when it cannot be added.

## Remove now: rm

`rm <name>`: remove it now, without a restart.

- Once removed, it is struck from the list in the instance (see "The list in the instance") and is not carried after a stop and start either.
- Nothing is written back to the source folder. Even if it is still listed there, only the instance's list counts once started.
- Remove it first; strike the record only on success (see "The list is a record").
- An `add` or `rm` of a name that comes while another `add` or `rm` of that name is under way waits for it, then judges by what is there.
- If it cannot be removed, return a non-zero exit code, explain in English on stdout why and what to do, and change nothing.
- The spec of the level using this spec defines what can be removed now, what else happens on removal, and what happens when removal fails.
- If that level says nothing more, treat it as not carried from the next call after removal; a call in progress finishes as usual.

## What to write in the source folder

What is carried at the start is written in the meta of source folder S. There is one meta per level: each level writes only what it has one layer down; the lower layers are not all written at the top.

- The level of X: the topmost meta (default `S/meta.json`) specifies which domains this level has, that is, which to carry on start. For example agent and kernel; agent is written too.
- The level of any subdomain: that level's own meta (default `S/<domain>/meta.json`) specifies what that level has. This applies to every subdomain.

The meta is a JSON object; `"ext"` is a list of names. Only what is listed is carried; what is not listed is not.

Each level's meta defaults to `meta.json` in that level's folder. That level's `.aosm` points with `"meta"` only when the meta is elsewhere.

- `.aosm` covers only its own level: the `.aosm` one layer up does not point for the levels below.
- The list is not written directly in `.aosm`.
- `meta.json` is not a reserved name and is still a member of that level.

Example: `S/meta.json` is `{"ext": ["a", "b"]}`, `S/a/meta.json` is `{"ext": ["c", "d"]}`, and neither level uses `.aosm`.

## The list in the instance

Each level's list is also stored in `meta.json` in the running instance: one file, up to four keys:

| Key | What it records |
|---|---|
| `"ext"` | Everything there now |
| `"ext-original"` | What was taken from the source: at the first start, and at each `src merge` (aos-spec/proc/updatable) |
| `"ext-added"` | What `add` added later; what was already in `"ext-original"` does not count |
| `"ext-deleted"` | What `rm` removed |

- A key not written yet counts as empty: the first start writes only `"ext"` and `"ext-original"`; `"ext-added"` and `"ext-deleted"` appear when `add` or `rm` first has something to record in them.
- All four keys are in this one file, not stored in another file.
- Once started (including after a stop and start), only the instance's copy counts; nothing is written back to the source folder.
- On start, `"ext"` decides; the other three are records.

Locations in the instance:

- For the level of X: `X/meta.json`.
- For the level of any subdomain: `X/<domain>/meta.json`. This applies to every subdomain.

## The list is a record

Which domains an object has is not decided purely by `meta.json`. `meta.json` records the result: first the domain is there, then it is recorded in `meta.json`.

- An object can have a domain without a record of it.
- A program can rely on `meta.json`, but does so at its own risk.

So:

- The list in the source folder is "what to carry on start".
- The list in the instance is a record: add first, record only on success; removal works the same way: remove first, strike the record only on success.
- Whether a domain is there follows "Objects have domains" in aos-spec/base: what is actually there decides.
