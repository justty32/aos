Details of the "how a kernel shuts in" branch of the namespace spec (kernel); sections use its headings.

# ns: details of how a kernel shuts in

← [ns](readme.md)

X is the kernel's endpoint, and P is the instance of a proc under it (`X/kernel/procs/<proc id>`).

## exec --ns

- `<list file>` accepts only absolute paths per "How absolute paths are recognized" in aos-spec/proc. For a relative path, missing file, or non-regular file, return a non-zero exit code with an English explanation on stdout and start nothing.
- Count the same file only once.
- If a list cannot be applied, follow "Not started when it cannot be done" in main. As in "target exits right after start" in aos-spec/proc/kernel, the proc does not count as started: give no proc id, omit it from `ls`, and keep no instance.
- The cwd in "What fs always gives" in main is the `--cwd` path, or P if omitted.
- A list's `env` controls the kernel's own env; shut in with no `env` in any list, only the default names of main-detail pass. Still give this proc the extra variables: `AOS_PROC_SELF`, `AOS_KERNEL`, and those from `--env`.
- The kernel does not read lists in the target's source folder. The `exec` caller and kernel decide whether to shut it in, not the target.
- `rename` does not change recorded `--ns` paths. If one points inside the old instance, the caller is responsible.
- With registry list saving off, the kernel forgets this proc after restart, so there is no `--ns` to keep.

## The shared list

- If it is unreadable, not a list, or cannot be applied, start no proc until it is fixed or removed. `exec`, `start`, and `wake` return a non-zero exit code with an English explanation on stdout.
- The kernel never writes or deletes this file.
- Give its `ro` and `rw` paths to every proc. Each proc gets its own instance, cwd, and temp folder per "What fs always gives" in main.
- It controls procs this kernel starts, not the kernel itself. To shut in the kernel, what starts the kernel does so.
- A kernel under another kernel can be shut in by the level above and have its own `ns.json`, per "Only narrower" in main.
- If an agent removes the kernel domain, keep `X/kernel/` and `ns.json`. Apply it again when kernel is added back.

## The kernel is a path like any other

- Connecting to a sock needs no write access: `ro` does not block requests.
- A door listed `rw` lets the proc put its own sock there and take others' letters.
- Refuse a path inside a proc instance under this kernel if it passes through a link: the proc itself can change its instance's contents.
- Refuse the same for a listed path, the cwd or a `--ns` list file that passes through a link lying under any path this proc may write (its `rw` paths, its cwd, its instance). Other links keep being followed ("For a link, give access to its target" in main-detail-fs).
- With `rest` `"open"` or no `fs` none of this is refused for a `--ns` list file. The file it leads to is read only inside; a link on the way to it, or the `--ns` path itself being a link, is not held. Neither is a list file that somebody outside replaces by renaming another over it while the proc runs: the new one is writable where its folder is, until the next start.
- Inside, `P/ns/list.json` and the name `P/ns` cannot be changed or moved away, nor, unless `rest` is `"open"`, a folder above P (in its own `/tmp`: only its view changes).

## A working folder is no way round the list

- Judged at start, by real paths. A top-level entry of X counts as part of what makes it an instance when it is a name the request format, base, proc or a shipped domain uses, a log (`log.*`, `*.log`), listed in `X/meta.json`, a sock or FIFO, or a folder with one directly in it. A log under any other name is not known as one.
- Read only among the other entries: `.claude`, `.codex`, `.mcp.json`, `.git`, `.githooks`, `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, and a folder with a `.exec` directly in it.
- Each entry is a mount point inside: a file right in X can be written, but not removed or replaced by renaming another over it.
- The same folder by another mount of its file system (WSL shows `/` again at `/mnt/wslg/distro`) counts as X: as the cwd it is given as X is, in the cwd it is covered. Not looked for: a mount of only a part of X, and other mounts of what `hide` names; list those in `hide` too.
- Another file or folder of X is given as it was at start: one made, or put in place of an old one, in X later is not seen until the next start. A link is there as the same link; what it leads to is not given by it.
- At most 500 of them are given, folders first; to give more, name them or X in a list.
- When `X/kernel` is a link out of X, the folder it leads to is covered in a cwd that holds it.
- Another instance that lies in the cwd and is not X or a kernel above it is given like any folder.

## Programs those outside run from P

- One such program is the delivery program in aos-spec/agent/mail: `P/agent/mail/.exec`. Inside, `P/agent/mail` is read only except for letter storage.
- Do this even for a non-agent: it could put a program at the same location.
- If a program cannot be installed, follow "Not started when it cannot be done" in main.

## Shutting in again on a start after a stop

- Empty the temp folder before each start per "What fs always gives" in the details of main.
- Use the list files as they are then. If a file is gone, follow "Not started when it cannot be done".

## ns in ls -j

- List paths only, not contents. Read `P/ns/list.json` for the merged content.
- Omit this key for a proc not started shut in.
