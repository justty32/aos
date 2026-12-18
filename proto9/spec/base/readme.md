This file is the aos base spec: the spec every domain must follow, covering objects, domains, the seven base operations, and metatables.

# base: the base spec

← [spec](../readme.md)

aos works with the file system: a file or folder that a unix path can point to is an object. There are seven base operations: six taken from 9P, plus exec. A folder can hold a program for an operation; that program is called a metatable. Objects, the seven base operations, and metatable lookup together form aoslua. `.aosm` is the reserved name. `AOS_HOME` is the folder where aos is installed.

Every domain must follow this spec; every other spec builds on its operations.

For the contents of this folder, see [index.md](index.md).
