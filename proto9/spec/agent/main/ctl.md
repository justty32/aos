This file contains main of the agent spec (ctl, status, history): the agent's own control and state, conversation record, clear, and system prompt.

# agent: main (ctl, status, history)

← [agent](../readme.md)

proc's `ctl`, `state`, `ctl pause`: see aos-spec/proc. start, wake: see aos-spec/proc/kernel. Round, exit code 3, listen: see [main.md](main.md). Failed llm call: see [llm.md](llm.md). Below, X is the endpoint of a running agent.

## agent ctl

### agent ctl and proc's ctl are separate

`X agent ctl`: the agent's own control, separate from proc's `X ctl`. `X ctl stop` still belongs to proc; `X agent ctl` has no stop.

The commands below are only useful while the agent runs. Waking a stopped agent (start, wake) involves the kernel: see "start" and "sleep and wake" in aos-spec/proc/kernel.

### ctl pause

`ctl pause`: halt between steps; the agent stays alive. Pause before changing history to do so safely.

`-t S` (`--timeout S`): wait at most S seconds; if omitted, there is no limit. On timeout, return exit code 3: the pause request remains, and the agent still halts later. Explain in English on stdout.

### ctl resume

`ctl resume`: continue from where `ctl pause` halted the agent.

### ctl cancel

`ctl cancel` with no id: drop everything.

- For the round in progress, drop it and go back to waiting for the next message. Remove everything this round wrote to history, including the messages that triggered it, as if the round never happened.
- If this round has already stopped (failed llm call), drop the stopped messages and remove them from history.

### ctl cancel <id>

`ctl cancel <id>`: drop only that message, if it is waiting. Two kinds wait:

- A stopped one: remove it from history; leave other stopped messages unchanged.
- One not yet taken in (queued, or said while the agent is paused, compacting, or held for a person at an eca's screen): it never enters history; the others keep their order.

Otherwise (it is in the running round, was handed to an eca's CLI turn (see "Joining a running turn" in aos-spec/agent/eca), is already answered or dropped, or the id does not exist), return a non-zero exit code and explain in English on stdout. To drop the running round, use `ctl cancel` with no id.

### Cancelled messages

For a cancelled message, `listen` returns exit code 1, and stdout is `cancelled …`.

### ctl retry

`X agent ctl retry [<id>]`: rerun stopped rounds. A stopped round is a round that stopped because its llm call failed.

- With an id, rerun only the round containing that message. Without one, rerun all rounds in the order they stopped.
- If another round is running, queue the rerun after it and before messages not yet taken in. The rerun round takes no new messages; new messages wait for the next round.
- A round that gave way to a person at an eca's screen (see "Giving way to a person" in aos-spec/agent/eca) is a stopped round here: `retry` asks for it, and it starts once no turn runs in the screen. `ctl cancel` drops it like any other.
- Exit code 0 means the rerun is queued; do not wait for it to finish. Get the answer with `listen <id>` as before.
- If there is no stopped round, or the id is not in one (no such id, still queued, running, already answered), return a non-zero exit code and explain in English on stdout.

### X ctl pause is not agent ctl pause

proc's `X ctl pause` and `X ctl resume` (optional) differ from `X agent ctl pause` and `X agent ctl resume`. agent does not implement the first two: return exit code 2 (the call is wrong), do nothing, and print one English line on stdout (for an example, see details).

- To halt the agent's round, use `X agent ctl pause`.
- `X agent ctl pause` halts the agent's round; it is not proc's pause. It does not change `X/state`; use `X agent status` to see whether the agent is paused.

## status

### agent status

`X agent status` (= `X agent state`): the agent's own state, separate from proc's `X/state`. The first line is one of `idle`, `busy`, `paused`, `stopping`; what follows is not specified.

When the agent ends (stops or is killed), it removes `X/agent/status` together with `X/state`. Calling `X agent status` on an ended agent therefore fails with a non-zero exit code.

### agent commands do not print to stderr

agent commands never print to stderr: by default, stderr is mixed with stdout and would get into the answer. Warnings go in status, from the second line on. Failure reasons go on stdout per "Exit code tells success".

## history and system

### history

`X agent history`: its conversation.

- `ls`: print entries with their numbers, one per line (line number, role, content); line numbers start at 1.
- `append`: add one entry at the end; the text comes through stdin; `--role` sets the role (default user).
- `rm <range> | --all`: take out a range of entries, or all of them with `--all`.
- `set <line>`: replace that entry with the text on stdin. The new entry is plain text.
- `summarize <range>`: replace a range with one entry holding the text read from stdin. It calls no model; for a model-written summary, use `agent compact` if the agent has compact.

`append`, `set`, and `summarize` read stdin to its end; from a terminal they wait until Ctrl-D.

For ranges (`N`, `A-B`, `A-`, and negative numbers that count from the end), truncation, `-j`, and how tool calls appear in `ls`, see details.

### When history is changed

Content replaced by `rm`, `set`, or `summarize` is not kept. `rm --all` edits the record and checks nothing; `clear` starts a new conversation: see "clear". If the conversation is changed while the agent runs, the change takes effect at its next model call. If a partial change leaves inconsistent content, whoever changed it handles that.

### clear

`X agent clear`: start a new conversation. The agent stays what it is and forgets what was said. It is to `history rm --all` what `compact` is to `history summarize`. It takes no arguments and prints nothing; exit code 0 means it is done.

- It empties history, and `last` in tokens becomes unknown (as after compact). On an eca or a wca, the conversation the CLI or the page keeps is forgotten too: the next round opens a new one (see "clear on an eca" in aos-spec/agent/eca, and "Four reasons to switch" in aos-spec/agent/wca).
- It keeps the goal, the token totals, the message ids and the answers already given (ids are never reused; `listen` on an old id still works), tools, hooks, mail, timers, and the system prompt. Images of the emptied entries are dropped per "No entry, no image" in aos-spec/agent/image.
- Messages in the inbox that the agent has not yet taken in stay there and go into the new conversation.
- No event fires.
- Empty history is not an error: exit code 0.

It refuses, with a non-zero exit code and an English line on stdout, changing nothing. The checks run in this order, and the first that fails decides:

- Any argument: exit code 2, `usage: agent clear`.
- The agent is stopping: exit code 1.
- On an eca, the screen is open or being opened: exit code 1; close the screen and run `clear` again.
- A compact is running: exit code 1; call it again when it is done.
- A round is unfinished (running, stopped by a failed llm call, parked, or queued for a rerun by `ctl retry`): exit code 1, and the line lists the ids of those rounds' messages.

The check and the clearing happen as one step: no round and no compact can start between them.

To clear a busy agent, run `ctl cancel` and then `clear`; if a new round started in between, `clear` refuses again, so repeat. An agent cannot clear itself from inside its own round, because that round is unfinished.

### system

`X agent system`: its system prompt text, kept together with history.

- `X agent system`: print it.
- `X agent system set`: replace the whole text; new content comes through stdin. Changes made while running also take effect at the next model call.
