This file contains main of the interface spec: how to judge whether target matches when object A is an executable file, a readable file, a writable file, or a folder.

# iface: main

← [iface](readme.md)

The concept of an interface: see "Interface" in aos-spec/base; `.aosm`, `.exec`, metatable, and "File names and lookup": also see aos-spec/base. Below, A is the object that describes (the interface), and target is the object being described and judged.

Object A describes object target. A must match at least one of the rules below; they are tried one by one, in order.

## (1) Executable file

If A is an executable file, run `A <target>` to judge whether target matches; `<target>` is a unix path.

The answer is in stdout: if the first line is `ok`, target matches. When stdout is empty, exit code 0 means target matches.

Given the single word `help` in place of a target, A prints how it is called and judges nothing (see "What is not called with words" in aos-spec/base); a target that is named `help` is written as a path, for example `./help`.

## (2) Readable file

If A is a readable file, judge with a program paired with it, run as `<program> <interface file> <target>`. Read the answer as in "Executable file".

## (3) Writable file

If A is a writable file, judge by writing one line `<target> <result>` to it; `<result>` is the reply path.

```
echo "<target> <result>" > <interface file>
```

Supporting either `>` (overwrite) or `>>` (append) is enough.

## (4) Folder with an entry

If A is a folder with `A/.iface`, use it to judge as in "Executable file". Without `A/.iface`, look for `A/.exec` (`.exec` is the exec metatable; see "File names and lookup" in aos-spec/base).

- Whichever one is used, `.iface` or `.exec`, must be an executable file that can be judged as in "Executable file". If it is not, this rule fails, and the check does not go on to "Comparing layouts".
- Another spec may later move `.iface` and `.exec` to other paths, written in the meta that `.aosm` points to.

## (5) Comparing layouts

If A is a folder, compare its layout directly with target's.

- What A has, target must also have; what A does not have does not matter.
- Compare only whether something exists and whether it is a folder; do not compare permissions, file attributes, or rwx.
- After comparing, judge every node (object) in the whole tree by the four rules above; it matches only if all pass.
- There may be an escape-like spelling: for example `.aosm` does not count in the judgment, so requiring it may need a name such as `.aosma`.
