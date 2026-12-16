This file covers the "how a kernel shuts in" branch of the namespace spec: which lists a kernel uses to shut in the procs it starts: `exec --ns`, the shared list, the kernel itself is never given away, programs those outside run from P, shutting in again on a start after a stop, `ns` in `ls -j`; details are at the end.

# ns: how a kernel shuts in

← [ns](readme.md)

kernel, `exec`, `start`, `wake`, `add`, `ls -j`, proc id, instance, `AOS_KERNEL`, a kernel under a kernel, as-kernel: see aos-spec/proc/kernel. The list, merging, only narrower, not started when it cannot be done, the record: see main. X is the kernel's endpoint, and P is the instance of a proc under it (`X/kernel/procs/<proc id>`).

## exec --ns

`exec --ns <list file> <target>`: shut this proc in by this list. `<list file>` is the absolute path of a list file.

- Several may be given: `--ns /a.json --ns /b.json`; they are merged into one per "Merging" in main.
- It may be given together with `--cwd`, `--name`, `--env`, `--log`, in any order.
- `--ns` stays with this proc: `start`, `wake`, and waking when the kernel starts again all keep it. Which files are given cannot be changed after start.
- The kernel records the paths and reads the files again before every start. So after a list file is changed, the next start uses the new one.

Without `--ns` and without a shared list, the proc is not shut in.

## The shared list

When `X/kernel/ns.json` exists, every proc this kernel starts is shut in. It is a list, in the format of "The list" in main.

- It applies to every proc. What `--ns` gives is merged with it per "Merging" in main: the limits it writes (`hide`, `rest`, `net`, `ps`, `mem`, `cpu`) cannot be loosened by `--ns`; `--ns` can only give that one proc more paths and more `env` names.
- The kernel reads it before every start of a proc. Put there, changed or removed while running, it counts from the next proc started; those already running do not change.
- Added procs are not shut in: this kernel did not start them.

The same holds for an agent that carries the kernel domain: the list is at its own `X/kernel/ns.json`.

## The kernel itself is never given away

A proc shut in cannot see the kernel that manages it. Under X it sees nothing but its own instance P, whatever the list says:

- With `rest` as `"ro"` or `"open"`, or with a path given that contains X: what is under X outside P is still not seen.
- With `ro` or `rw` listing X itself or something under X outside P: the proc is not started. A folder or file inside another proc's instance may be listed.
- With no `"fs"` in the lists: paths are as outside, but what is under X outside P is still not seen. "What fs always gives" in main applies only when `"fs"` is written.
- The `AOS_KERNEL` it gets is still X, but it cannot connect.

To have the kernel do something for it, one outside sends the request. For it to start things itself, let it carry the kernel domain: what it starts sits under P, per "Only narrower" in main.

## Programs those outside run from P

Some programs under P are run by those outside in their own process, not asked by request: for example a delivery program another spec fixes at a place in the instance. A proc shut in that could replace one would have its own program run outside.

For every proc it shuts in, the kernel puts these programs in place itself before each start. From inside they can be read and run, not changed, replaced or moved away.

## Shutting in again on a start after a stop

`start`, `wake`, and waking when the kernel starts again all read the lists again (the shared one and those of `--ns`), shut the proc in again, and write the record again.

- If the lists cannot be done then ("Not started when it cannot be done" in main), that proc is not started: `start` and `wake` return a non-zero exit code and explain in English on stdout, and its state stays as it was.
- When this happens while waking on restart: that proc is recorded `sleeping`, the kernel's log gets one line in English, and the others are woken as usual.
- `kill`, `sleep`, and the kernel stopping kill per aos-spec/proc/kernel; a proc shut in is killed together with the whole tree inside.

## ns in ls -j

`ls -j` has one more key, `"ns"`: present only for a proc started shut in; its value is the paths of the list files used, as an array, with the shared list first.

`ls` and `ls -l` do not change.

## Details

### exec --ns

- `<list file>` accepts only absolute paths, recognized per "How absolute paths are recognized" in aos-spec/proc. For a relative path, a missing file, or one that is not a regular file, return a non-zero exit code, explain in English on stdout, and start nothing.
- The same file given twice counts once.
- A list that cannot be done follows "Not started when it cannot be done" in main and, as with "target exits right after start" in aos-spec/proc/kernel, the proc does not count as started: no proc id is given, it is not listed in `ls`, and its instance is not kept.
- The cwd of "What fs always gives" in main is the one given by `--cwd`; without it, the instance P.
- `env` in a list controls the kernel's own env. What the kernel gives this proc in addition is still given: `AOS_PROC_SELF`, `AOS_KERNEL`, and what `--env` gives.
- A list carried in the target's source folder is not read by the kernel. Whether a proc is shut in is decided by the caller of `exec` and the kernel, not by the one being shut in.
- After `rename`, the kernel does not change the paths recorded for `--ns`. If one points inside the old instance, the caller is responsible.
- When saving the registry list is switched off: after restarting, the kernel does not know this proc, so there is no `--ns` to keep.

### The shared list

- When it cannot be read, is not a list, or cannot be done: no proc is started until it is fixed or removed. `exec`, `start` and `wake` all return a non-zero exit code and explain in English on stdout.
- The kernel itself never writes or deletes this file.
- Its `ro` and `rw` are given to every proc. Each proc's instance, cwd and temp folder follow "What fs always gives" in main, each its own.
- It controls what this kernel starts, not the kernel itself. To shut in the kernel itself, what starts the kernel does it.
- A kernel under a kernel: the level above can shut it in; it can have an `ns.json` of its own, per "Only narrower" in main.
- After an agent that carries the kernel domain removes kernel, `X/kernel/` stays and so does `ns.json`; when kernel is carried again, it applies as before.

### The kernel itself is never given away

- Whoever can reach X's sock can ask the kernel to start a proc that is not shut in; whoever can reach `X/kernel/ns.json` can change the list. So neither is given.
- Giving another proc's sock lets this proc send requests to it. Whether to give it is the responsibility of whoever writes the list.
- For a path inside the instance of a proc under this kernel, a path with a link on the way is refused: what is inside an instance can be changed by that proc itself.
- From inside, `P/ns/list.json` and the name `P/ns` cannot be changed or moved away.
- Only this kernel itself is kept away. Whether the sock of another kernel can be seen follows the list.

### Programs those outside run from P

- One such program: the delivery program of aos-spec/agent/mail, `P/agent/mail/.exec`. Inside, `P/agent/mail` is read only except where letters are stored.
- It is done whether or not the proc is an agent: one that is not could put a program at the same place.
- When one cannot be put in place, "Not started when it cannot be done" in main applies.

### Shutting in again on a start after a stop

- The temp folder is emptied before every start, per "What fs always gives" in the details of main.
- The list files as they are then are used. If a list file is gone, "Not started when it cannot be done" applies.

### ns in ls -j

- Only paths are listed, not contents. For the merged content, read `P/ns/list.json`.
- A proc not started shut in has no such key.
