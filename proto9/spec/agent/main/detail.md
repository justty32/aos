This file contains the details of main of the agent spec: splitting messages from flags, example explanations in English, cases using exit code 3, the history ls format, and edge cases of llm set and tools add. Each section uses the corresponding rule's heading from main.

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
ask timed out after 600s. The message (id 42) was already taken into the current round, so it could not be withdrawn: the agent may still answer it. Use "X agent listen 42" to get the answer later.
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
- Truncate entries longer than 200 characters; `-l` disables truncation.
- `-j` prints JSON; each entry follows "stdin" in aos-spec/llm.
- Tool calls have three display modes: skip, brief (one line saying only which tool was used and whether it succeeded), and full. The default is brief; set it with `--tools skip|brief|full`.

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
agent stopped. The message (id 42) is kept: it will be answered after the agent is started again. Use "X agent listen 42" to get the answer then.
42
```
