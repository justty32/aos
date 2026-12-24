This file covers the "how a kernel shuts in" branch of the namespace spec: `exec --ns`, the shared list, what a list can give of the kernel, programs run from outside, restarting, and `ns` in `ls -j`; details are at the end.

# ns: how a kernel shuts in

← [ns](readme.md)

kernel, `exec`, `start`, `wake`, `add`, `ls -j`, proc id, instance, `AOS_KERNEL`, a kernel under a kernel, as-kernel: see aos-spec/proc/kernel. The list, merging, only narrower, not started when it cannot be done, the record: see main. X is the kernel's endpoint, and P is the instance of a proc under it (`X/kernel/procs/<proc id>`).

## exec --ns

`exec --ns <list file> <target>`: shut this proc in using this list. `<list file>` is the list file's absolute path.

- Several may be given: `--ns /a.json --ns /b.json`; merge them per "Merging" in main.
- Combine it with `--cwd`, `--name`, `--env`, and `--log` in any order.
- `--ns` stays with this proc: `start`, `wake`, and waking when the kernel restarts all keep it. Which files are given cannot change after start.
- The kernel records the paths and rereads the files before each start. Changes to a list file take effect at the next start.
- A list file under a path this proc is given writable (a writable cwd too) is refused at `exec` and at each start: the proc could rewrite its own list.

Without `--ns` or a shared list, the proc is not shut in. Lists that only limit use shut nothing in: none of the refusals here on paths apply.

## The shared list

If `X/kernel/ns.json` exists, give it to every proc this kernel starts. It is a list in the format of "The list" in main.

- Merge `--ns` with it per "Merging" in main: `--ns` cannot loosen its limits (`hide`, `rest`, `net`, `ps`, `mem`, `cpu`). It can only add paths and `env` names for that proc.
- Read it before each proc start. Adding, changing, or removing it takes effect at the next proc start, without changing running procs.
- Do not shut in added procs: this kernel did not start them.

For an agent carrying the kernel domain, the same list is at its own `X/kernel/ns.json`.

## The kernel is a path like any other

Nothing about X is special: the list alone decides whether a proc shut in reaches the kernel that starts it.

- With `rest` `"hidden"`, X is hidden except P and what the list names. A cwd or source folder that is in X or holds X gives that too ("What fs always gives" in main).
- With `rest` `"ro"` or `"open"`, or no `fs`, X is seen as the rest is, its socks included. To block it, list X in `hide`; P stays visible. As main-detail-fs says, only `"hidden"` holds a hostile proc.
- It gets X as `AOS_KERNEL` either way.

What giving these means (a folder gives all in it):

| Path | What the proc can then do |
|---|---|
| A sock of X (in `X/`, `X/kernel/`, `X/agent/`, `X/ext/`), also in `ro` | Request X: start procs that are not shut in |
| `X/kernel/registry.json`, `X/agent/`, in `ro` | Read `--env` values, X's conversation and letters |
| `X/kernel/ns.json`, in `rw` | Change the shared list for the next starts |
| Anything else of X in `rw` | Change what X and others run outside |
| `X/agent/mail/door`, in `ro`, X an agent | Only send X letters (aos-spec/agent/mail); also read those waiting in `door/spool`, unless in `hide` |

To let it start things itself without X, give it the kernel domain: what it starts lives under P, per "Only narrower" in main.

## Programs those outside run from P

Some programs under P are run by callers outside in their own processes, not through requests. One example is a delivery program whose instance location another spec fixes. If a proc shut in could replace such a program, its own program would run outside.

For each proc it shuts in, the kernel installs these programs itself before every start. Inside, they can be read and run, but not changed, replaced, or moved away.

## Shutting in again on a start after a stop

`start`, `wake`, and waking when the kernel restarts all reread the lists (shared and `--ns`), shut the proc in again, and rewrite the record.

- If the lists cannot be applied ("Not started when it cannot be done" in main), do not start the proc. `start` and `wake` return a non-zero exit code with an English explanation on stdout; keep its state unchanged.
- If this happens while waking on restart, record the proc as `sleeping`, write one English line in the kernel's log, and wake the others as usual.
- `kill`, `sleep`, and stopping the kernel follow aos-spec/proc/kernel: kill the proc and its entire process tree inside.

## ns in ls -j

`ls -j` adds `"ns"` only for a proc started shut in. Its value is an array of the list file paths used, with the shared list first.

`ls` and `ls -l` stay unchanged.

## Details

### exec --ns

- `<list file>` accepts only absolute paths per "How absolute paths are recognized" in aos-spec/proc. For a relative path, missing file, or non-regular file, return a non-zero exit code with an English explanation on stdout and start nothing.
- Count the same file only once.
- If a list cannot be applied, follow "Not started when it cannot be done" in main. As in "target exits right after start" in aos-spec/proc/kernel, the proc does not count as started: give no proc id, omit it from `ls`, and keep no instance.
- The cwd in "What fs always gives" in main is the `--cwd` path, or P if omitted.
- A list's `env` controls the kernel's own env; shut in with no `env` in any list, only the default names of main-detail pass. Still give this proc the extra variables: `AOS_PROC_SELF`, `AOS_KERNEL`, and those from `--env`.
- The kernel does not read lists in the target's source folder. The `exec` caller and kernel decide whether to shut it in, not the target.
- `rename` does not change recorded `--ns` paths. If one points inside the old instance, the caller is responsible.
- With registry list saving off, the kernel forgets this proc after restart, so there is no `--ns` to keep.

### The shared list

- If it is unreadable, not a list, or cannot be applied, start no proc until it is fixed or removed. `exec`, `start`, and `wake` return a non-zero exit code with an English explanation on stdout.
- The kernel never writes or deletes this file.
- Give its `ro` and `rw` paths to every proc. Each proc gets its own instance, cwd, and temp folder per "What fs always gives" in main.
- It controls procs this kernel starts, not the kernel itself. To shut in the kernel, what starts the kernel does so.
- A kernel under another kernel can be shut in by the level above and have its own `ns.json`, per "Only narrower" in main.
- If an agent removes the kernel domain, keep `X/kernel/` and `ns.json`. Apply it again when kernel is added back.

### The kernel is a path like any other

- Connecting to a sock needs no write access: `ro` does not block requests.
- A door listed `rw` lets the proc put its own sock there and take others' letters.
- Refuse a path inside a proc instance under this kernel if it passes through a link: the proc itself can change its instance's contents.
- Refuse the same for a listed path or the cwd that passes through a link lying under any path this proc may write (its `rw` paths, its cwd, its instance). Other links keep being followed ("For a link, give access to its target" in main-detail-fs).
- Inside, `P/ns/list.json` and the name `P/ns` cannot be changed or moved away, nor, unless `rest` is `"open"`, a folder above P (in its own `/tmp`: only its view changes).

### Programs those outside run from P

- One such program is the delivery program in aos-spec/agent/mail: `P/agent/mail/.exec`. Inside, `P/agent/mail` is read only except for letter storage.
- Do this even for a non-agent: it could put a program at the same location.
- If a program cannot be installed, follow "Not started when it cannot be done" in main.

### Shutting in again on a start after a stop

- Empty the temp folder before each start per "What fs always gives" in the details of main.
- Use the list files as they are then. If a file is gone, follow "Not started when it cannot be done".

### ns in ls -j

- List paths only, not contents. Read `P/ns/list.json` for the merged content.
- Omit this key for a proc not started shut in.
