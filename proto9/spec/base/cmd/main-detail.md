This file contains the details of the branch "the aos command" of the base spec: edge cases of several rules in main.md, req.md, help.md, and shell.md, mostly the English lines printed; each section uses the corresponding rule's heading.

# base: details of the aos command

← [cmd](readme.md)

## Its own output and exit code

- A usage error is `aos`'s own: no subcommand, a subcommand it does not know, or a known subcommand used wrongly (for example a missing X). In each case, one `aos: ` line on stderr says what is wrong, and the exit code is 2.
- With no subcommand or an unknown one, the full usage follows on stderr. For a known subcommand used wrongly, only that one line is printed.
- A word after X that the called level does not know is not `aos`'s error. That level reports it on stdout, in its reply or in its own output, and `aos` passes that through with the exit code (see "help" in [call-help.md](../call-help.md)).
- A refused part of `AOS_MTPP` (see "File names and lookup" in main) also gives exit code 2 and prints:

  ```
  aos: AOS_MTPP: "<part>" is refused (a prefix may not start with / or contain ..); nothing done
  ```

- For an unexpected error, print `aos: <error name>: <message>` and exit with code 1.

## How arguments are split

The value an option takes is also treated as a path, for example the `80` in `ls -w 80 X`.

## Find and run

- If `aos` cannot hand over to the program (replacing itself fails, or the program cannot be started), print `aos: cannot run <file>: <reason>` and exit with code 126.
- On Windows a process cannot replace itself: `aos` starts the program, waits for it to end, and exits with its exit code. It prints nothing of its own while waiting.
- Notes on an invalid meta are printed per "Its own output and exit code": `aos: warning: <note>`. The same sentence is printed only once per call and does not affect the exit code.

## Without a metatable

The commands named in the table (`stat`, `ls`, `touch`, `mkdir`, `rm`, `chmod`) and the ordinary `mv` are the unix ones. On a system without them (Windows):

- `aos` does the same job itself. Which options it then accepts is up to the implementation.
- `mode=<octal>` is refused: files there have no permission bits (see "Default behavior" in the details of main). Change nothing, say so in one line, and exit with code 2.

In these three cases, write writes nothing and exits with code 2:

| X | Prints |
|---|---|
| Is a sock | `aos: <X> is a socket: write does not send requests (use: aos req <X> ...)` |
| Is a folder | `aos: <X> is a folder: nothing written` |
| Does not exist, and its folder has a create metatable | `aos: <X> is not there and its folder has a create metatable: make it first (aos create <X>); nothing written` |

## Several paths at once

When refusing, print:

```
aos: <operation> got more than one path and <P> has a <operation> metatable: give one path at a time; nothing done
```

## aos mv

- "The same folder" means the folders containing A and B are the same text once made absolute; links are not resolved. Folders that are the same only through a link count as different folders.
- Three or more paths (the last is the destination): always treated as across folders and judged by the across-folders point of "aos mv" in main; the folder of every source is checked.

When refusing a move across folders, print:

```
aos: mv across folders and <folder> has a <operation> metatable: not done (rename inside one folder, or move it by hand)
```

## aos exec

When it cannot run:

| Case | Exit code | Prints |
|---|---|---|
| X does not exist | 127 | `aos: <X>: no such file or folder` |
| X is a folder with no exec metatable found, and the first word after X names no folder `X/<word>` that has one | 126 | `aos: <X> is a folder with no exec metatable: nothing to run (to look inside: aos ls <X>)` |
| X is a file but not an executable file (see "What an executable file is" in the details of main) | 126 | `aos: <X> is not executable (to see what is in it: aos read <X>)` |
| X is an executable file but cannot run (for example a text file that is not a program) | 126 | `aos: cannot run <X>: <reason>` |

## aos req

### Send and receive

- When stdin is a terminal, nothing special is done; it is read directly as usual.
- When the other side closes the connection first, any stdin not yet sent is dropped silently; this is not an error.
- A sock path longer than the system's limit for sock addresses can still be connected to.

### When aos req fails

- No place that accepts requests: `aos: <X> takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests`
- Cannot connect: `aos: <X> is not running (cannot connect: <reason>)`
- Incomplete reply: explain per "Incomplete reply" in aos-spec/base/req and ask the reader to look at the other side's log, for example `aos: the reply from <X> ended without its closing frame "x N" …`, `aos: the reply from <X> is not in frames …`. Print this line on stderr after all reply content has been printed.

## aos call

X is a folder with no place that accepts requests and nothing `aos exec` would run: exit code 126, and the line names both.

```
aos: <X> takes no requests now and has no exec metatable: it is not running, and there is nothing to run
```

Both sides exist (see "aos call" in req.md): exit code 2, nothing sent or run; the line names what each side rests on.

```
aos: <X> answers both ways (exec: <file>; req: <place>); nothing done, aos call does not choose: type aos exec <X> <words…> or aos req <X> <words…>
```

`<file>` is the absolute path `aos exec` would run; `<place>` is the sock, or `.in` and `.out`; `<words…>` are the words after X, shell-quoted.

Every other failure prints what `aos req` or `aos exec` prints.

When X is an aspect folder, some failures above and `aos help` add one line: see "Hints about aspect folders" in aos-spec/base/ext.

## What aos help asks

- A sock that cannot be connected to counts as accepting no requests: stderr gets one sentence, and the other rows are still looked at.
- A folder `X/<word>` counts when an exec metatable is found for it, the way "aos exec" finds one.
- The usage of a tool's line is a remark in parentheses (see the details of "help"), for example `(no words; JSON on stdin)`. The first sentence of the description is in the sentence.

## aos help of what cannot be called

The sentence is one `aos: ` line. It names X, says what X is, and ends with what to type: `aos ls <X>` for a folder, `aos read <X>` or `aos exec <X>` for a file.

## Exit codes of aos help

- X is not there: one `aos: ` line says so. The exit code is 2, not the 127 that "aos exec" gives.
- The program run with `help` ends with a code other than 0, or `aos` gave up waiting for it: that side has failed.

## Entering and leaving special mode

- If zsh cannot be found, print one English error line and exit with code 127.
- If zsh exists but cannot start, likewise print one English error line and exit with code 126.

## Settings read in special mode

- Whether `ZDOTDIR` was set and whether it was exported stay the same inside.
- Temporary files used by the implementation are removed before the user's `.zshrc` is read. The sub-zsh's environment variables retain nothing specific to the implementation.

## Target and prompt

This part remains even when the user's theme redraws the prompt each time.

The last two levels are the same as zsh's `%2~`: the home folder is written `~`; a path with fewer than two levels is printed whole, for example `~`, `~/a`, `/etc`.

## Overridden words

- Only words typed on the command line are overridden: functions already defined in the user's zshrc or plugins keep using the original words (exec inside functions works as usual).
- When a typed `exec` goes through a metatable, it runs in a new process and the sub-zsh comes back after it. When it does not, it is zsh's built-in `exec`: the whole sub-zsh is replaced, so when that program ends, the special mode is over too.
- An exec typed on the command line with only redirections (`exec >file`) does not change the whole shell. To change the whole shell, type `builtin exec >file`.
