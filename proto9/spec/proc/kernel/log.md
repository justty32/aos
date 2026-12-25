This file covers the "log" branch of the kernel spec: the kernel writes a proc's log only with `exec --log`, not by default; how the file is opened before start, and where the kernel's own log goes; details are at the end.

# kernel: log

← [kernel](readme.md)

The log's file name, content, limits, and cleanup follow the log of aos-spec/proc. This file covers only what the kernel does as what starts it.

log, what starts it, target: see aos-spec/proc. Endpoint: see aos-spec/base/req. `exec`, `start`, `wake`, target exits right after start: see main. X is the kernel's endpoint, and P is the instance of a proc under it.

## No log by default

By default, no log is written. When `exec` has no `--log`, the target's stdout and stderr go to `/dev/null`.

With `--log <name>`, the kernel opens the proc's `P/<name>`, connects the target's stdout and stderr to it, and then starts the target. This file is the optional log described in aos-spec/proc.

When the target exits right after start (see "target exits right after start" in main) and `--log` was given, the stdout of `exec`, `start`, or `wake` also includes the last lines of the log (at most 20 lines).

## exec --log

`exec --log <name> <target>`: this proc's stdout and stderr go to `P/<name>` at the top level of its instance. Without `--log`, no log is written.

- `<name>` accepts only a single file name at the endpoint's top level. A name that starts with `-` is refused.
- `--log` stays with the proc: `start`, `wake`, and waking when the kernel starts again all keep it. A stopped or sleeping proc's can be changed: see [set.md](set.md).

## Opening the file before start

For a proc with `--log`, before `exec`, `start`, or `wake` starts it, the kernel follows "Who opens the file" and "Limits" in the log of aos-spec/proc:

- Open the proc's `P/<name>` in append mode, with permissions for the owner only (0600 on unix).
- If it exceeds the limit (1 MiB), keep only the last part (64 KiB), starting at a whole line; see "Log limits".
- Write a separator line: `<time> kernel: starting <target>`.
- Then connect the target's stdout and stderr to it.

A proc without `--log` gets no file; its output goes to `/dev/null` (on a system without it, to its equivalent).

## Log limits

`X/kernel/conf.json` may hold `"log_max"` and `"log_keep"`, whole numbers of bytes (default 1048576 and 65536). A log larger than `log_max` is cut to its last `log_keep` bytes (never more than `log_max`). `log_max` 0 means never cut. It covers the logs the kernel opens: its procs' `--log` files and the top kernel's own. It is read at each start, so a change counts from the next start. A wrong value is not used: the default is, and the kernel writes one line in its own log.

## The kernel's own log

By default, the kernel's own log is not written. To log, the kernel prints to its own stderr, which goes where what starts it directs it (per "Where the content comes from" and "Who opens the file" in the log of aos-spec/proc).

- When started by someone else's `exec`, follow that side's `--log`; without one, use `/dev/null`.
- The top-level kernel (one not started by anything else) connects its own stdout and stderr to `X/<name>` only when started with `kernel --log <name> X`; without it, use `/dev/null`.

## Details

### No log by default

- Without `--log`, the only diagnostic information left is the exit status (or signal): stdout still says the target exited right after start and has no log. To see why, add `--log` and start it again, for example `exec --log log.txt <target>`.

### exec --log

Rules for `<name>`:

- A relative path with no `/`; it cannot be empty, `.`, or `..`.
- Names with `/` (including `../x`, `a/b`) and absolute paths are not accepted: return a non-zero exit code, explain in one English line on stdout, and start nothing.
- The names aos keeps at the top level are not accepted either, in the same way: `state`, `kernel`, `ns`, `.in`, `.out`, and any name ending in `.sock`.

Do not open through a link: if `P/<name>` is a link or is not a regular file, do not open it. That start fails: return a non-zero exit code and explain in English on stdout.

`--log` may be given with `--cwd`, `--name`, `--env`, in any order.

The registry list records the name the caller gave, not a path. Each start (`exec`, `start`, `wake`, waking when the kernel starts again) resolves it against the current endpoint, so after `rename` (see the branch [rename.md](rename.md)), it still writes to that file inside the new instance.

Whether `P log` finds it (per "Finding the file" in the log of aos-spec/proc, which looks only for `log` and `log.*`):

- With a name like `log.txt`, `P log` finds it.
- With another name (for example `out.txt`), `P log` does not find it; read the file yourself.
- When an old `P/log` is already at the endpoint, it is found first, per the order in "Finding the file". Example: `--log log.txt` while the old `P/log` is still there; `P log` prints the old one.

For the top-level kernel, use `kernel --log <name> X`, with `--log` before X. The same rules for `<name>` apply relative to X, giving `X/<name>`.

### Opening the file before start

- The "last lines of the log (at most 20 lines)" included when the target exits right after start come only from after this start's separator line and are included unchanged for people to read.
- The kernel handles only the file given by `--log`. It does not touch `P/logs/`: no trimming, no separator lines.
- When a proc ends, the kernel writes no end line into its log. For how it ended, see `ls -l` and the kernel's own log.
- A proc started by the kernel has `AOS_PROC_SELF` in its env: its stdout and stderr are already connected (to the log or `/dev/null`), so per "Who opens the file" in the log of aos-spec/proc, it does not open a log itself.
- For an added proc, nobody opens a log; it decides for itself per the same rule.

### The kernel's own log

- When the top-level kernel has no `--log` and fails to start (for example it exits right after start), the only diagnostic information left is the exit status. To see why, add `--log` and start it again.
- The kernel's own log follows the log of aos-spec/proc; there is no separate log spec.
- When an agent is also a kernel (see the branch [as-kernel.md](as-kernel.md)), there is only one log. Lines from the kernel part start with `kernel:`, per "Format" in the log of aos-spec/proc: `<time> kernel: <one sentence>`.
