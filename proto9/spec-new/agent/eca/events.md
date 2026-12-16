This file is the "event files written by hooks" branch of the eca spec: write only what is read, and define the steps event file's contents, limit, and rotation.

# eca: event files written by hooks

← [eca](readme.md)

"Write little, and nothing that grows forever": see aos-spec/proc. The screen, the CLI, open: see main. Below, X is the endpoint of an eca; the CLI is the program running in the screen.

## Hooks write only what is read

The hooks eca registers on the CLI write files under `X/eca/`. Write only what someone will read, and write each thing only once.

## The steps event file

`X/eca/steps/events.jsonl`: for each CLI tool call, write one line before the call and one after.

- The line before records the whole step: the tool, input, and folder.
- The line after records only which step it is, whether it finished, and whether it was interrupted. Record the input too only if it cannot be paired with the line before (no `tool_use_id`).
- Each line has a `seq`, one greater than the last in the file; do not store it in a separate file.
- If `X/eca/steps/off` exists, record nothing.

## The steps event file's limit

- If adding a line would exceed 4 MiB, first rename `events.jsonl` to `events.1.jsonl` (replacing the old file), then write the line into a new `events.jsonl`. Keep at most two files, totaling 8 MiB.
- The writing hook does this before writing each line. Check the size, rename, and write only while holding the lock `X/eca/steps/.lock`. Write each line in one go so there are no partial lines.
- No one else truncates these two files; people can delete them at any time.
- The reader recalculates from these two files each time. Mark a step whose before-call line is gone as `unknown`.
