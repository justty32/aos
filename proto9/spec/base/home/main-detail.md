This file contains the details of the install layout: edge cases of several rules in main; each section uses the corresponding rule's heading from main.

# home: details

← [home](readme.md)

## lib/

Libraries used by tools and interface files go in `$AOS_HOME/lib/<name>/`. How they are found is up to the implementation.

## Finding node interface definitions by name

`AOS_SPEC_DEFS` may be left unset. Its value is a comma-separated list of folders, each an absolute path; paths cannot contain commas.

When `AOS_SPEC_DEFS` is unset or empty, read `AOS_IFACE_DEFS` (its name before 12-22) the same way.

- An unset variable, an empty string, and empty items do not count.
- A nonabsolute item is an error (on unix, it does not start with `/`; for other systems, see "The file system and objects" in the details of aos-spec/base).
- Skip missing folders, including a missing `$AOS_HOME/spec/`.

Each folder has the tree layout of "spec/" in main. Search the whole tree:

- A folder named `<name>` with readme.md, at any depth, defines node interface `<name>`. A folder without readme.md (for example `main/` holding split files) does not.
- Files never count: `<name>.md` is not a definition at any depth.
- If multiple folders match within a tree, choose none by depth or order. Fail there without searching the next tree. Return a non-zero exit code, name the matching folders in English, and ask for one folder's path.
- `<name>` may instead be a path from the tree's top using `/`, such as `proc/kernel`. Inspect only that folder; it must have readme.md.
- A folder symlink counts as that folder, but do not descend into it.

The searching program defines how to use the definition once found.

## Programs do not write into it

Anything a program must remember itself is stored outside `$AOS_HOME`. The location is up to the implementation.

## Install

To switch versions, stop the kernels using it, delete the whole tree, install to the same path, and start again.

- The previous version is not kept, and versions are not installed side by side.
- To go back, install the old version again the same way.
- Installation takes no per-machine options (see "No keys or machine settings" in main).
- Installation does not check whether anything is using `$AOS_HOME`.
