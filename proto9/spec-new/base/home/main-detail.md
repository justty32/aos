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

Each folder is laid out like "iface/" in main, and only its first level is searched:

- `<name>/` or `<name>.md` is the definition of node interface `<name>`. Links are followed; when both exist, use the folder.
- `README`, `map`, `other` are not node interface names.

The program that searches defines how the definition is used once found.

## Programs do not write into it

Anything a program must remember itself (for example timeout or readonly changed in the interface checker) is stored outside `$AOS_HOME`. The location is up to the implementation.

## Install

To switch versions, stop the kernels using it, delete the whole tree, install to the same path, and start again.

- The previous version is not kept, and versions are not installed side by side.
- To go back, install the old version again the same way.
- Installation takes no per-machine options (see "No keys or machine settings" in main).
- Installation does not check whether anything is using `$AOS_HOME`.
