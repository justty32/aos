This file covers the links a kernel's folder has at fixed places: the file X/kernel/links.json that names them and the command aos-link that makes them; details are at the end.

# kernel: link

← [kernel](readme.md)

instance, added procs: see main. X is a kernel's endpoint.

A symbolic link at a fixed place lets others write one path to something that may move: when it moves, only the link changes. Such a path is like any other: a request, a letter or a list that names it reaches what the link leads to at that moment, and fails as for any endpoint that is not running, or not there.

The kernel does nothing with these links or with the file.

## links.json

`X/kernel/links.json` is a JSON object a person writes. Each entry is a place and its target, both strings, both relative to X or absolute:

```json
{"kernel/srv/api-proxy": "kernel/procs/llms/kernel/procs/api-proxy"}
```

A place is inside X and not in `X/kernel/procs/`: what is there belongs to the kernels below, which have files of their own. So no two kernels of a tree name the same place.

## aos-link

`aos-link [<root>]`: for the kernel at `<root>`, then for every kernel below it that has the file, make or repoint the link at each place. Print one line for each change. Without `<root>`: `~/aos/run/root`.

`aos-boot <root>` runs it before it starts the kernel. After something moved: edit the file, run `aos-link` again.

It removes nothing: for a link that is no longer wanted, take its entry out and delete the link.

`aos-link --check [<root>]` changes nothing and prints one line for each place: the link, the target, and what is said to `state` there, separated by TAB.

For a role an older kernel had (`srv` in a registry, the link `kernel/srv/<role>` of `<root>`) whose place `<root>/kernel/links.json` does not name, `aos-link` says on stderr what to put into that file; `--check` then exits 1.

Exit codes: 0 done; 1 something is wrong, said in English on stderr (with `--check` also a link that is not as the file says, or a target that is not there; not a target that does not answer); 2 bad use.

## Details

- A link is relative when its target is. A target that is not there still gets its link, with a warning on stderr (exit code 0).
- An absolute place may spell X's folder through symbolic links: its shortest leading part that is really that folder counts as X.
- Folders missing above a place are made.
- What is not a symbolic link is never replaced, and no link is made behind another symbolic link, also when a proc puts one there meanwhile: a sub-tree's file changes nothing outside the sub-tree. That entry is left out with exit code 1; the others are done.
- A file that is not such an object, is itself a link, is over 1 MiB, or has a place twice (also written two ways) changes nothing for that kernel; the other kernels are done.
- A link is replaced in one step: no caller finds it missing. A caller already connected stays with the old target until that connection ends.
- No link is followed when looking for kernels, so an added proc is left out.
- What `aos-link` cannot do does not stop `aos-boot`.
- A box list that names something behind a link gets what the link leads to when the proc starts; after a change, start that proc again.
