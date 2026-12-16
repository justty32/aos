This file contains the details of the proc spec: edge cases of four rules in main; each section uses the corresponding rule's heading from main.

# proc: details

← [proc](readme.md)

## state

- When X itself is a sock file, there is no `X/state` to read: send the request `X state` to X instead; its stdout is the state.
- An ended proc's `X/state` cannot be read; the request `X state` also gets no state and returns a non-zero exit code.
- Anything the proc had no time to remove (for example when killed by SIGKILL) is cleaned up by what starts it. For a proc not started by anything else, anything left behind stays.

## A proc with a sock also accepts state and log

- For how much `X log` prints, see "How to read it" in the branch [log.md](log.md).
- When there is no `X/log` (not provided; see "log is optional" in the branch [log.md](log.md)), `X log` exits non-zero and explains in English on stdout.

## ctl and state belong to proc

- This is the current rule; whether it opens up later is not decided.
- Reading `state` and stopping another proc with `X ctl stop` are still allowed.
- Each domain defines how it answers pending calls when stopping, per "Answer pending calls before stopping".

## How absolute paths are recognized

- Each of the first two rows applies only on its own system. On unix, `C:\x` is an ordinary file name and a relative path.
- On Windows, a path that starts with a single `/` or `\`, or with a drive letter and no separator after the `:` (`C:x`), is a relative path: where it leads depends on the current drive or on that drive's cwd.
- For how a unix path is spelled on each system, see "The file system and objects" in the details of aos-spec/base.
