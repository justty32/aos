This file contains the details of the extension spec: edge cases of several rules in main; each section uses the corresponding rule's heading from main.

# ext: details

← [ext](readme.md)

## List: ls

stdout has one name per line. What that level has anyway, which `add` and `rm` do not manage (`rm` of such a name exits non-zero), comes first (for example agent at X's level); the rest follow the order of the list.

## Add now: add

- Added: exit code 0, and one English line on stdout, for example `carries a now`.
- `add` on something already carried: exit code 0, do nothing, and print a line like `it carries a already`.
- Cannot be added (this level does not know it, it cannot be added while running, or adding it failed this time): exit code 1, stdout says why in English, and nothing is recorded.

When that level's `meta.json` in the instance is broken (see "The list in the instance"), it is not overwritten; `add` applies only to this run, and its effect is lost after a stop.

## Remove now: rm

Exit codes:

- Removed: 0.
- A name this level knows but does not currently carry: also 0; do nothing, like `add` on something already carried.
- A name this level does not know: non-zero.

All three cases print one English line on stdout. When it was removed, one more line may say who still needs it; the exit code remains 0.

Also:

- It does not check who else needs it. After removal, whatever needs it continues as if it were not carried.
- What was removed can be added back with `add`. Its behavior when added back follows that level's spec; if unspecified, it behaves as it did the first time it was added.
- When that level's `meta.json` in the instance is broken (see "The list in the instance"), it is not overwritten; `rm` applies only to this run.

## What to write in the source folder

Which meta a level uses:

| That level's `.aosm` | Which meta |
|---|---|
| No `.aosm`, or no `"meta"` in `.aosm` (including `{}`) | `meta.json` in that level's folder |
| `"meta"` is a string, or the object has a `"."` entry | The file it points to. Resolve the path per "The meta key in .aosm" in aos-spec/base: absolute paths are used as they are; a path starting with `$AOS_HOME/` has that part replaced by the value of `AOS_HOME`; anything else is relative to the folder containing this `.aosm` |
| `"meta"` is an object with no `"."` entry | This level counts as not written; the default `meta.json` is used. For now the object has no entry for `ext` |
| `"meta"` is an empty string, neither a string nor an object (a number, null…), the `"."` entry is an empty string or not a string, or the path starts with `$AOS_HOME/` but `AOS_HOME` is not in env | An error: this level carries nothing, with a warning |
| `.aosm` cannot be read as a JSON object | A one-line warning; the default `meta.json` is used |

When the meta is absent or invalid:

- If the default `meta.json` is absent, this level carries nothing, with no warning.
- If the file `"meta"` points to is absent, this level carries nothing; it does not fall back to reading `meta.json`.
- If the meta has no `"ext"`, the list is empty, with no warning.
- If the meta cannot be read as a JSON object, or `"ext"` is not a list of names, this level carries nothing, with a warning.

Every warning in this spec is one English line.

## The list in the instance

`"ext-original"`: on the first start, it is copied from the list in the source folder. The key there is still called `"ext"`. If the instance has no `meta.json` yet, it is the first start.

It is the base of each name for `src merge` (aos-spec/proc/updatable): a merge sets it to the source's list as it is then, and brings `"ext-added"` and `"ext-deleted"` into line (`"ext"` minus it, and it minus `"ext"`).

An empty list is no different: the first start still writes this `meta.json`. What that level has anyway (see "List: ls") is recorded in `"ext"` too.

Other keys in the file (for example `"mapping"` from "File names and lookup" in aos-spec/base) are outside this spec's scope; they are kept when the file is written.

When that level's `meta.json` in the instance is broken (cannot be read) on start:

- It is not overwritten.
- This run uses that level's list from the source folder (see "What to write in the source folder"), with a warning.
- Then `add` and `rm` apply only to this run, and their effects are lost after a stop.

When writing the file, keep the four keys consistent: `"ext"` = `"ext-original"` plus `"ext-added"`, minus `"ext-deleted"`.

- `add`: record the name in `"ext"` and `"ext-added"`, and write the file at once. A name already in `"ext-original"` is recorded only in `"ext"`. First remove a name from `"ext-deleted"` if it is there.
- `rm`: remove the name from `"ext"`, record it in `"ext-deleted"`, and write the file at once. Do not change `"ext-original"` or `"ext-added"`.
- If `"ext"` is edited by hand while stopped, the next start carries what the edit specifies. The next time the file is written, the other three keys are brought into line: a name that was added is recorded as `add` records it, and a name that was removed goes into `"ext-deleted"`.

Locations in the instance:

- A level's file exists only if that level exists: if the instance does not have that domain, `X/<domain>/meta.json` is not written.
- Each level's meta in the instance is in exactly this location; no `.aosm` is written to point to it, and an `.aosm`'s `"meta"` is not followed to find it. The default and the option to point elsewhere with `.aosm` apply only to the source folder.
