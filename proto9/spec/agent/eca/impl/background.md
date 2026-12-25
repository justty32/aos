This file is the "background work after the answer" branch of the eca spec's implementation file: the process that holds a CLI off screen, its files, and the status line.

# eca: implementation (background work)

← [implementation](readme.md)

Nothing here is required by the spec. The rules: see "Background work after the answer" in [background.md](../background.md). The joined messages: see "Joining a running turn" in [main.md](main.md). The status lines and their time form: see the `impl.md` of aos-spec/agent. Below, X is the endpoint of an eca.

## Which CLIs stay

Only Claude Code, on a round whose prompt does not start with `/`. codex, pi and agy report no background work and end with their answer. `AOS_ECA_STAY=0` in the agent's env: no CLI stays, and a round ends when its CLI does. The same holds for an `eca-llm` run with no agent process to watch.

## The keeper

- `eca-llm` starts one process per such CLI, the keeper, in a session of its own. It alone holds the CLI's stdin, stdout and stderr, and it lives as long as the CLI.
- The live set is the last `background_tasks_changed` of the stream; tasks marked `ambient` are not counted. A subagent's own events are not a turn of the main conversation.
- All messages answered, no turn running: the set empty, the keeper closes stdin, waits up to 5 s for the CLI's end, and replies; not empty, it leaves stdin open and replies at once.
- A staying CLI's stdin is closed after 2 s with no work and no turn. A call that comes once it is closed waits up to 10 s for the CLI's end, then ends it. Claude Code's own time limits on background work at exit run only once stdin is closed.
- A result that names none of the call's messages in `user_message_uuids`, or names none at all while none of them was taken in, is a turn of the CLI's own.
- The keeper ends the CLI and all below it when the agent's process is gone, when the `eca-llm` of an open call is gone, and one llm time limit after the last reply.

## The CLI of a screen that is gone

The agent notes the pid and start time of the processes in the screen's panes when it opens the screen, and when it starts with one left open. Before a model call and before opening: if one still runs and tmux says there is no screen, it waits for it, sends SIGTERM after 5 s and SIGKILL after 8 s. A tmux that cannot be asked is no answer: nothing is waited for or ended then.

## The files

In `X/eca/interject/`, each renamed into place; `X/eca/interject.lock` is held around handing a call over, closing stdin, and removing the folder.

| File | Writer | Meaning |
|---|---|---|
| `cli` | keeper | The keeper, the CLI and the agent as (pid, start time); the conversation; how the CLI was started, as hashes |
| `call`, `call.in` | eca-llm, keeper | A call's prompt; renamed when picked up. A `call` never picked up runs in a new CLI; one picked up and not answered is a failed llm call |
| `<id>.json`, `<id>.taken`, `closed` | agent, keeper | As in "Joining a running turn"; per call |
| `reply` | keeper | The results of the call, with its id |
| `shut` | keeper | stdin is being closed |
| `background` | keeper | `{"since", "tasks": [{"type", "what"}], "turn"}`; `turn`: the CLI runs a turn of its own |

`X/eca/own/<n>.json`, `{"at", "text"}`: what an own turn said, until the agent has put it into history. `X/log` gets at most 2000 characters of it.

"Started the same way" compares argv without the conversation flags, the settings file, the env added, and the working folder. The log line names the part that differs.

## The status line

While a CLI stays, `X agent status` has one more line, one of:

`background: only background work left since <UTC>: <n> (<type> <what>; …)`
`background: a turn of the CLI's own since <UTC>: <n> (<type> <what>; …)`
`background: a CLI stays since <UTC>`

The last one is used between calls, when no jobs are known and no turn of the CLI's own is running.

The line names at most three tasks; with none left, the line ends after the time. `AOS_ECA_BACKGROUND_TEXT` in the agent's env replaces the words `only background work left`; the rest is fixed, since programs read it.
