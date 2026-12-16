This file contains the details of the install layout: edge cases of several rules in main; each section uses the corresponding rule's heading from main.

# home: details

← [home](readme.md)

## lib/

Libraries used by tools and interface files go in `$AOS_HOME/lib/<name>/`. How they are found is up to the implementation.

## Finding node interface definitions by name

`AOS_IFACE_DEFS` may be left unset. Its value is a comma-separated list of folders, each an absolute path; paths cannot contain commas.

- An unset variable, an empty string, and empty items do not count.
- An item that is not an absolute path is an error (on unix: it does not start with `/`; for other systems see "The file system and objects" in the details of aos-spec/base).
- A missing folder is skipped. A missing `$AOS_HOME/iface/` is also skipped.

Each folder is a tree laid out like "iface/" in main, and the whole tree is searched:

- A folder named `<name>` that has a readme.md, at any depth, is the definition of node interface `<name>`. A folder without one (for example a `main/` that only holds split files) is not.
- A file does not count: `<name>.md` is not a definition, at the top of the tree or anywhere else.
- When one tree has several such folders, none is chosen, by depth or by order: the lookup fails there and does not go on to the next tree. The program that searches returns a non-zero exit code and says in English which folders carry the name and to write the path of one.
- `<name>` may be written as a path from the top of the tree, with `/`: `proc/kernel`. Then only the folder at that path is looked at; it must have a readme.md.
- A link to a folder counts as that folder. The search does not go down into a linked folder.

The program that searches defines how the definition is used once found.

## Programs do not write into it

Anything a program must remember itself (for example timeout or readonly changed in the interface checker) is stored outside `$AOS_HOME`. The location is up to the implementation.

## Install

To switch versions, stop the kernels using it, delete the whole tree, install to the same path, and start again.

- The previous version is not kept, and versions are not installed side by side.
- To go back, install the old version again the same way.
- Installation takes no per-machine options (see "No keys or machine settings" in main).
- Installation does not check whether anything is using `$AOS_HOME`.
