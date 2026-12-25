This file contains main of the agent spec (starting again): carrying on from the instance, following the source, messages unanswered at stop, being cut off, an instance that cannot be saved, and replies to listen, ask, and chat calls still waiting at stop.

# agent: main (starting again)

← [agent](../readme.md)

`ctl stop` and "Answer pending calls before stopping": see aos-spec/proc. start, wake, sleep, kill, `AOS_KERNEL`: see aos-spec/proc/kernel. The instance goes under `X/agent/`: see "Wrap the endpoint's top level" in aos-spec/base/req. Round, exit code 3, listen, ask, chat: see [main.md](main.md). Failed llm call: see [llm.md](llm.md). Below, X is the endpoint of an agent.

## Starting again after a stop

### Carry on from the instance

When a kernel starts the agent again (start, wake), it carries on from the history and settings in the old instance: system, llm, tools, hook, and cwd. It does not start over from the source.

- The agent therefore stores these under `X/agent/` in its own instance. Storage methods and formats are up to the implementation.
- A cwd changed by `cwd set` stays in use. This is the cwd of the proc.
- Anything another rule calls "carried on" is also stored and carried on per this rule.
- Stored data that is there but cannot be read: the agent does not start, names the file, and leaves it as it was ("Carrying on after a new install" in aos-spec/proc/updatable).
- Timers in the source folder are the one exception: they are applied again at each start (see "Timers from the source" in aos-spec/agent/timer).

### Following the source

The agent is updatable (aos-spec/proc/updatable): `X src diff` and `X src merge` compare and take its items. Its items, named by the words that read them:

| Item | What it is |
|---|---|
| `agent llm` | The llm line |
| `agent llm-timeout` | The limit for one model call |
| `agent system` | The system text (the starting messages of a role JSON are not an item) |
| `agent tools <name>` | One tool, by its registered name |
| `agent hook <event> <name>` | One hook |
| `ext <name>`, `<domain> ext <name>` | One name of a level's list; its base is `"ext-original"` (aos-spec/base/ext) |

- The base of each item is stored in the instance with the rest. A take of an ext name is done as `ext add` or `ext rm` does it.
- Timers from the source are not items: they are applied at each start.

### Message ids keep counting

After starting again, message ids keep counting and do not repeat ids from before the stop.

### Messages unanswered at stop

Messages not yet answered at stop stay in history, as in "Failed llm call", and are sent along with the next round. After starting again, the agent is idle, not paused.

- The same holds for messages not yet taken into the round at stop (waiting for the next model call, including those queued with `--queue`): after starting again, send them all with the next message, not in separate rounds.

### Stopped rounds and answers are saved too

Save stopped rounds in the instance together with the message ids. After starting again, `listen <id>` still works.

A round that gave way to a person at an eca's screen is saved as such and runs again by itself, at once when no screen is open (see "Giving way to a person" in aos-spec/agent/eca).

Also save answers that were ready before the stop but not yet fetched. After starting again, `listen <id>` still gets them.

Save which replies were heard too. If the instance was saved before heard marks existed, count every reply in it as heard.

### Cut off

Being cut off (for example by `kill -9`, with no chance to clean up) follows the same rules. Treat it as stopping at the moment of the last save to the instance.

- Save the round running at that time too. After starting again, it is a stopped round with the reason `the agent was cut off`; write a line in `X/log` saying so plainly.
- The agent does not rerun it on its own, and a tool cut off mid-run is not run again.

### When the instance cannot be saved

A full disk or a file size limit can keep the agent from saving. The agent does not end, and no call fails for it: it goes on from memory, and each later save tries again with everything.

- `X agent status` has a `warning:` line naming the file, the reason, and since when, until a save works. `X/log` gets one line when it starts and one when it is over, not one per try. No half-written file stays behind.
- What a call did stands, and its reply and exit code say that. Exit code 0 then does not mean kept over a restart: what changed since the last save is lost if the agent is cut off, as in "Cut off"; ids given out since then may be given out again.
- A letter is the exception, because its sender keeps no copy: a letter the mailbox cannot save is not taken ("Receiving" in aos-spec/agent/mail).
- At a stop, a message that could not be saved is not called kept: see "ask at stop". A line in `X/log` says since when changes are lost.

### Starting other procs

To start another proc, the agent asks the kernel that manages it through `AOS_KERNEL`. The new proc sits next to the agent, not under it. The only exception is when level X also carries the kernel domain: see as-kernel in aos-spec/proc/kernel.

## Callers still waiting at stop

"The agent is stopped" means `ctl stop`, or a kernel taking it down by letting it stop itself (the kernel's `kill`, `sleep`, or the kernel stopping). All rules below follow "Answer pending calls before stopping" in aos-spec/proc: reply immediately, send the end frame, then stop.

### listen at stop

On `ctl stop`, reply immediately to a `listen` still waiting for an answer: return exit code 1 and explain in English on stdout that the agent stopped (for example `agent stopped`). Send the end frame, then stop.

### ask at stop

When the agent is stopped, reply immediately to an ask still waiting for an answer, with exit code 3. Send the end frame, then stop.

- Per the meaning of exit code 3, the message was accepted; do not send it again. Per "Messages unanswered at stop", keep it and answer it after starting again.
- stdout explains in English that the agent stopped, the message is kept, it will be answered after starting again (not always by itself: name `ctl retry`, see "Messages unanswered at stop"), and it can be fetched later with `listen <id>`. The last line is the message's id (for an example, see details).
- A message still queued and not taken into a round also gets 3. Keep all messages unanswered at stop; do not withdraw them as with the `-t` timeout of ask.
- When the agent cannot save ("When the instance cannot be saved"), return 1 instead: stdout explains in English that the message may be lost, and names the file and the reason.
- An ask with `-k` also gets 3. `-k` waits until answered or the `-t` timeout, but calls still waiting at stop must be answered immediately.
- An agent killed by force (for example SIGKILL after a kernel waits the full 5 seconds; see "kill lets it stop itself first" in aos-spec/proc/kernel) cannot answer; this rule does not cover it. The caller gets what "Exit codes and frames" in aos-spec/base/req specifies.

### chat at stop

When the agent is stopped, reply to the message chat is waiting on as in "ask at stop": chat reads no more messages and ends immediately with exit code 3. Send the end frame, then stop.

- A message still queued and not taken into a round, and a chat with `-k`, also get 3.
- stdout is the same as in "ask at stop"; so is exit code 1 when the agent cannot save.
- An agent killed by force cannot answer, as in "ask at stop".

### Exit code of chat ended at stop

A chat that ends per "chat at stop" returns 3 (1 when the agent cannot save), even if earlier messages were rejected or failed (exit code 1), as in "Both 1 and 3 when chat ends".

The last line of stdout is the id of the message chat was waiting on at stop. Earlier messages stuck in rounds whose llm call failed remain per "Messages unanswered at stop"; the last line still identifies the message chat was waiting on.
