This file contains the details of main of the agent spec: splitting messages from flags, example explanations in English, cases using exit code 3, the history ls format, ranges, and edge cases of llm set and tools add. Each section uses the corresponding rule's heading from main.

# agent: details

← [agent](../readme.md)

## say

When the message is written after argv, split it from flags as follows:

- The message starts at the first word that is not a flag; join multiple words into one message with spaces.
- Read a word starting with `-` after the message as a flag (a flag that takes a value consumes the next word); all other non-flag words belong to the message. Example: in `X agent ask hi -t 5`, the message is `hi` and `-t 5` is a flag. The same holds when flags come before the message.

When the message must contain a word starting with `-`:

- Quote the whole message as one argument: `X agent ask "fix the -t bug"`. The `-t` inside one argument is not a flag. Over `.sock` or `.in`/`.out`, the caller adds the quotes back per "Forwarding argv" in aos-spec/base/req.
- Or write `--` before the message: `X agent ask -- fix the -t bug`. Everything after `--` is the message.

## ask waits too long

If the message was not yet taken in and was withdrawn, stdout is, for example:

```
ask timed out after 600s. The message (id 42) had not been taken in yet, so it was withdrawn: the agent never saw it and will not answer it. Say or ask again if you still want an answer.
```

If it was already taken into this round and cannot be withdrawn, stdout is, for example:

```
ask timed out after 600s. The message (id 42) was already taken into the current round, so it could not be withdrawn: the agent may still answer it. Use "aos req X agent listen 42" to get the answer later.
42
```

## Exit code 3 only where stated

Use exit code 3 only in these cases:

- ask: a failed llm call ("ask on a failed llm call" in main, including being blocked by before_llm in the branch [../hook.md](../hook.md)), the case of "ask waits too long" where the message cannot be withdrawn, the llm returning 3 (the branch [../park.md](../park.md)), and "ask at stop".
- chat: the last message stuck in a round whose llm call failed (including parking in the branch [../park.md](../park.md)), and "chat at stop".
- A `ctl pause -t` timeout.

## X ctl pause is not agent ctl pause

The English line on stdout is, for example:

```
ctl pause is not supported by this agent; "agent ctl pause" is a different thing
```

## history

`ls`:

- By default, print the last 20 entries. `-a` prints all entries, `-n K` prints the last K, or give a range `N`, `A-B`, `A-`.
- Truncate entries longer than 200 characters to their first 200 and `...`; one that this would not make shorter is printed whole. `-l` disables truncation.
- `-j` prints JSON; each entry follows "stdin" in aos-spec/llm.
- Tool calls have three display modes: skip, brief (one line saying only which tool was used and whether it succeeded), and full. The default is brief; set it with `--tools skip|brief|full`.

### Ranges

`ls`, `rm`, `summarize`, and `set` take their entries by number. The forms:

```
range = index | index "-" | index "-" index
index = digits  |  "-" digits
```

A plain number counts from the start (1 is the first entry); a number with a leading `-` counts from the end (`-1` is the last). The separator is the first `-` after the first number. With N entries (here N = 10):

| Written | Entries | Meaning |
|---|---|---|
| `3` | 3 | entry 3 |
| `3-5` | 3 to 5 | |
| `3-` | 3 to 10 | from 3 to the end |
| `-1` | 10 | the last entry |
| `-3` | 8 | the third from the end, one entry |
| `-3-` | 8 to 10 | the last three |
| `2--2` | 2 to 9 | from 2 to the one before the last |
| `-3--2` | 8 to 9 | |

- The whole word must match the grammar: `3--`, `-3-x`, and `--3` are bad ranges.
- It is strict: there is no clamping, and zero is never valid. A range needs 1 ≤ start ≤ end ≤ N. (`ls -n K` takes the last K entries and clamps to N; a range does not.)
- A bad range exits 2, changes nothing, and prints an English line on stdout. The checks run in this order, and the first that fails gives the line: the syntax; then the history being empty; then an index outside 1 to N; then the range ending before it starts. The lines are:
  - `bad range "X": use N, A-B or A-; a negative number counts from the end (-1 is the last entry)`
  - `range "X": the history is empty`
  - `range "X" is outside 1-N`
  - `range "-1--3" ends before it starts (10-8)`, where the numbers are the two ends counted from the start.
- An argument that starts with `-` followed by a digit is a range, never a flag; no flag starts with a digit. After `--`, every word is a range word (so `rm -- --all` is a bad range).
- At most one range: with two, exit code 2 and a usage line.
- `-n` takes a count of 0 or more, and the word after `-n` is never read as a range: `ls -n -3` is a usage error saying that `-n` takes a count (for the last 3, write `-n 3` or the range `-3-`).
- `set` takes one entry: a range with a separator is a bad range.
- `set` and `summarize` check the range, against the history, before they read stdin; a bad range ends at once, also from a terminal.

## llm

- Example of sending requests to an llm that accepts requests: `X agent llm set $AOS_HOME/bin/aos req /abs/L llm call fast`. Typed this way in a shell, the shell replaces `$AOS_HOME` first and the replaced path is recorded; to record the unreplaced form, write `'$AOS_HOME/bin/aos'`.
- `X agent llm` prints the unreplaced form, per "Words with $" in the details of aos-spec/base/req.
- An llm that cannot be called (see "Cannot be called, and ran and failed" in aos-spec/base/req) counts as a failed llm call in main.
- When it connects to an llm kernel, nobody adds `--from` for the agent: to carry one, write it in the `llm set` line.
- If `<path>` is a relative unix path, return a non-zero exit code, explain in English on stdout, and suggest using an absolute path instead (for example `$(realpath x)`).

## ask on a failed llm call

On stdout, write `llm failed` or `blocked`, followed by the reason unchanged, in any number of lines.

## tools

`add [--] <target> [argv...]`:

- `add` has flags of its own: to pass argv, write `--` before target; without argv it may be left out.
- With argv: the description is read by running `<target> [argv...] tooldef`; the `tooldef` the agent adds goes after the registered argv. For a folder, the description is its `tooldef.json`, and argv plays no part in it, as in the branch tooldef of aos-spec/llm.
- The target must match the tooldef interface and be runnable (an executable file, or a folder with an exec metatable found per "File names and lookup" in aos-spec/base). Otherwise, it cannot be added.
- `<target>` accepts only an absolute path, or a replaced word per "Words with $" in aos-spec/base/req. For a relative unix path, return a non-zero exit code, explain in English on stdout, and suggest using an absolute path instead (for example `$(realpath x)`).
- By default, send the tooldef's description to the model unchanged. `--desc TEXT` uses text written by the person adding it instead; use this when you do not trust the tool's own description.

## ask at stop

stdout is, for example:

```
agent stopped. The message (id 42) is kept, do not send it again: it will be answered after the agent is started again, but not always by itself. "aos req X agent ctl retry" runs the waiting rounds (a parked one only that way; a stopped one also goes with your next message). Use "aos req X agent listen 42" to get the answer then.
42
```
