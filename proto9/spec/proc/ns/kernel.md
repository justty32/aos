This file covers the "how a kernel shuts in" branch of the namespace spec: `exec --ns`, the shared list, what a list can give of the kernel, programs run from outside, restarting, and `ns` in `ls -j`; details are in kernel-detail.

# ns: how a kernel shuts in

← [ns](readme.md)

kernel, `exec`, `start`, `wake`, `add`, `ls -j`, proc id, instance, `AOS_KERNEL`, a kernel under a kernel, as-kernel: see aos-spec/proc/kernel. The list, merging, only narrower, not started when it cannot be done, the record: see main. X is the kernel's endpoint, and P is the instance of a proc under it (`X/kernel/procs/<proc id>`).

## exec --ns

`exec --ns <list file> <target>`: shut this proc in using this list. `<list file>` is the list file's absolute path.

- Several may be given: `--ns /a.json --ns /b.json`; merge them per "Merging" in main.
- A path in the target's arguments is not given: the list must name it.
- `--ns` stays with this proc: `start`, `wake`, and waking when the kernel restarts all keep it. `set` can change them (aos-spec/proc/kernel).
- The kernel records the paths and rereads the files before each start. Changes to a list file take effect at the next start.
- A list file under a path this proc is given writable (a writable cwd too) is refused at `exec` and at each start: the proc could rewrite its own list. With `rest` `"open"` or no `fs` it is not refused: each `--ns` file the proc sees (not the shared list) is read only inside, and the folders on the way to it are held, as in "fs: which paths can be seen" of main-detail-fs.

Without `--ns` or a shared list, the proc is not shut in. Lists that only limit use shut nothing in: none of the refusals here on paths apply.

## The shared list

If `X/kernel/ns.json` exists, give it to every proc this kernel starts. It is a list in the format of "The list" in main.

- Merge `--ns` with it per "Merging" in main: `--ns` cannot loosen its limits (`hide`, `rest`, `net`, `ps`, `ipc`, `mem`, `cpu`). It can only add paths and `env` names for that proc.
- Read it before each proc start. Adding, changing, or removing it takes effect at the next proc start, without changing running procs.
- Do not shut in added procs: this kernel did not start them.

For an agent carrying the kernel domain, the same list is at its own `X/kernel/ns.json`.

## The kernel is a path like any other

Nothing about X is special: the list alone decides whether a proc shut in reaches the kernel that starts it.

- With `rest` `"hidden"`, X is hidden except P and what the list names. A source folder that is in X or holds X gives that too ("What fs always gives" in main); a cwd does not (next section).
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
| `L/llm/door`, in `ro`, L an llm kernel | Only call its models and see its models, presets and status (aos-spec/llm/kernel/door) |

Warning: a sock of an llm kernel L (`L/llm/.sock` or `L/.sock`), also in `ro`, gives all of its `llm` words, not only `call`: `llm hook ... add` runs programs outside the box with L's rights, `hold`, `limit set` and `drop` act on every caller, and `call` has L open image files the proc cannot see. So give it only to a proc trusted with that. For calls to a model, give the door instead, `L/llm/door` in `ro` (aos-spec/llm/kernel/door).

To let it start things itself without X, give it the kernel domain: what it starts lives under P, per "Only narrower" in main.

## A working folder is no way round the list

A cwd that is X or holds X does not give what makes X an instance, unless a list names it or a folder above it, or X is seen as the rest is. The same goes for each kernel above X, since it too can start procs that are not shut in.

What makes X an instance: its socks, metatable files, `meta.json`, `state` and logs, its domain folders (`kernel/`, `agent/`, `ext/`, ...), and `ns/`.

| The cwd | What the proc gets |
|---|---|
| X | The other files and folders in X, writable except what somebody working in X obeys (read only: see kernel-detail). Nothing new can be made right in X |
| A folder that holds X | That folder, writable; X in it as above; a second mount of X in it is an empty folder |
| In a folder of X that is not part of what makes it an instance | That folder, writable |
| In what makes X an instance (`X/agent`, `X/kernel`, ...), outside P | That folder, as asked: writable, or read only when a list gives it so |
| P or in P | As always, writable |

- A cwd in what makes X an instance is the choice of who sets it: the proc can use the socks in it, read and change X's files there, and with `X/kernel` ask X's kernel to start procs that are not shut in.
- What the list names of X is there as well, as listed.
- `hide` of exactly the cwd wins over the cwd: the proc starts in an empty folder.
- When a list gives X read only through a folder above it, a cwd of X makes only the other files and folders writable.

## Programs those outside run from P

Some programs under P are run by callers outside in their own processes, not through requests. One example is a delivery program whose instance location another spec fixes. If a proc shut in could replace such a program, its own program would run outside.

For each proc it shuts in, the kernel installs these programs itself before every start. Inside, they can be read and run, but not changed, replaced, or moved away.

## Shutting in again on a start after a stop

`start`, `wake`, and waking when the kernel restarts all reread the lists (shared and `--ns`), shut the proc in again, and rewrite the record.

- If the lists cannot be applied ("Not started when it cannot be done" in main), do not start the proc. `start` and `wake` return a non-zero exit code with an English explanation on stdout; keep its state unchanged.
- If this happens while waking on restart, record the proc as `sleeping`, write one English line in the kernel's log, and wake the others as usual. The kernel tries again for a while (aos-spec/proc/kernel): a path missing from `ro` or `rw` may appear.
- `kill`, `sleep`, and stopping the kernel follow aos-spec/proc/kernel: kill the proc and its entire process tree inside.

## ns in ls -j

`ls -j` adds `"ns"` only for a proc started shut in. Its value is an array of the list file paths used, with the shared list first.

`ls` and `ls -l` stay unchanged.
