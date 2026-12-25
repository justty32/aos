This file contains the details of the proc spec: edge cases of six rules in main; each section uses the corresponding rule's heading from main.

# proc: details

← [proc](readme.md)

## ctl stop

- Exit code 0 does not wait for the stop to finish: this call, like the other calls in hand, is answered per "Answer pending calls before stopping".

## Answer pending calls before stopping

- When it starts stopping, it first removes its own entries that accept requests (for example `X/.sock`), and still answers the calls in hand. A call that comes after that cannot connect: the caller gets the exit code given on the caller's side (see "Common exit codes" in aos-spec/base), not one from this proc.

## state

- When X itself is a sock file, there is no `X/state` to read: send the request `X state` to X instead; its stdout is the state.
- An ended proc's `X/state` cannot be read; the request `X state` also gets no state and returns a non-zero exit code.
- Anything the proc had no time to remove (for example when killed by SIGKILL) is cleaned up by what starts it. For a proc not started by anything else, anything left behind stays.

- A program that cannot start may say why in `X/state` just before it exits: the first line is `stopping`, the second `error: ` and one line in English. Its stdout may lead nowhere, for example when a kernel started it without a log. What started it reads this before it removes the file (for a kernel, see `unwoken` in the branch [kernel/ls.md](kernel/ls.md)). Any program may have written it: cut it to a fair length and take out control characters before showing it.

## A proc with a sock also accepts state and log

- For how much `X log` prints, see "How to read it" in the branch [log.md](log.md).
- When there is no `X/log` (not provided; see "log is optional" in the branch [log.md](log.md)), `X log` exits non-zero and explains in English on stdout.

## ctl and state belong to proc

- Reading `state` and stopping another proc with `X ctl stop` are still allowed.
- Each domain defines how it answers pending calls when stopping, per "Answer pending calls before stopping".

## How absolute paths are recognized

- Each of the first two rows applies only on its own system. On unix, `C:\x` is an ordinary file name and a relative path.
- On Windows, a path that starts with a single `/` or `\`, or with a drive letter and no separator after the `:` (`C:x`), is a relative path: where it leads depends on the current drive or on that drive's cwd.
- For how a unix path is spelled on each system, see "The file system and objects" in the details of aos-spec/base.
