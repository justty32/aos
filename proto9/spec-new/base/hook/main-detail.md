This file contains the details of the hook interface: edge cases of several rules in main; each section uses the corresponding rule's heading from main.

# hook: details

← [hook](readme.md)

## Register: add

`<target>` accepts only absolute paths. For a relative unix path, return a non-zero exit code and explain in English on stdout, reminding the caller to use an absolute path instead (for example `$(realpath x)`).

`<target>` is the program to run, one of:

- An executable file.
- A folder whose exec metatable can be found per "File names and lookup" in aos-spec/base.

To send a request, register a small program that sends it (for example a shell script).

## Notify-only hooks

Notify-only hooks have an order:

- The notify hooks of the same R form one queue, in the order the events occur; one finishes before the next runs.
- Several hooks on the same event run in the order of `ls`.
- The timeout likewise defaults to 60 seconds and can be changed with `-t`. On timeout, kill the hook and run the next one.

## Blocking hooks

When a `-b` hook returns exit code 0, R does not look at its stdout, so a hook cannot change the action to be performed unless the domain's spec says to look at it.

## A hook cannot be called

Cannot be called = never started at all, for one of these reasons:

- target is absent, including a broken link.
- It is a file but cannot be run: it is not an executable file (see "What an executable file is" in aos-spec/base), the system says it is not a program, or the program named by `#!` is absent.
- It is a folder, but no exec metatable is found per "File names and lookup" in aos-spec/base.

When the hook is a small program that sends a request, and the destination cannot be connected to or does not accept requests, that counts as the program having run and failed (non-zero). A `-b` hook still blocks; this is not "cannot be called".

An example warning line:

```
<time> <D>: <event> hook <name> could not be started (<target>: no such file); let it through
```

Also:

- With several `-b` hooks on one event, a hook that cannot be called lets the action through, and the next runs in the order of `ls`; a later hook can still block.
- What hooks without `-b` (notify-only) return is ignored anyway, so not being callable has no effect either; the same warning line is still written.
