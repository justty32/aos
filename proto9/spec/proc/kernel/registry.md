This file covers the "Switch for saving the registry list" branch of the kernel spec: by default, the kernel saves its registry list to a file; writing `{"registry": "off"}` in `conf.json` switches saving off; details are at the end.

# kernel: switch for saving the registry list

← [kernel](readme.md)

X is the kernel's endpoint. The registry list records every proc under the kernel; see "Where the list and state are stored" in main.

## Switch for saving the registry list

Saving the registry list is on by default: the kernel writes the registry list to a file and reads it when it starts again.

Only `{"registry": "off"}` in `X/kernel/conf.json` switches saving off.

When saving is off, the registry list and state live only in memory; no file is written or read.

## Details

### Switch for saving the registry list

What counts as on:

- A missing file or key, an unreadable or non-JSON file, or a value other than `"off"` (including a typo) all count as on.
- When the value is neither `"on"` nor `"off"`, or the file cannot be read or is not JSON, the kernel writes one English sentence in its log (when there is a log). A missing file or key writes nothing.

The kernel reads this setting only once, at start, not before each registry list write. A change while running takes effect at the next start.

When saving is off:

- An old registry list file on disk is neither read nor deleted.
- The kernel does not touch instance folders under `X/kernel/procs/` that it does not know in this run: it neither lists nor deletes them.
- A `--name` that matches one is blocked per "exec --name" in the branch [exec.md](exec.md); without `--name`, the proc ids the kernel picks avoid them.

The effects of switching saving off are defined in the details of each rule:

- In main: "Kept after stopping", "When the kernel stops and starts again", "Where the list and state are stored", "A kernel under a kernel".
- In the branches: "exec --env" in [exec.md](exec.md), "rename" in [rename.md](rename.md).
- In the branch [as-kernel.md](as-kernel.md): "How to carry it" and "Remove"; that file also defines when an agent carrying the kernel domain reads this file.
