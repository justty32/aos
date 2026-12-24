This file contains main of the goal extension: the four parts of being an extension, `goal`, `set`, `done`, `clear`, `remind`, reminder counts, and the three events.

# goal: main

← [goal](readme.md)

`ext` and the meta of the source folder: see aos-spec/base/ext. say, splitting messages from flags, the `done` event, hook, tools, emit, `AOS_AGENT_SELF`, and "Carry on from the instance": see aos-spec/agent. Below, X is the endpoint of an agent.

## As an extension

### Who can add goal

An agent can carry goal at the agent level (`X agent ext`); there are no other preconditions. Other domains and levels do not carry it.

### Adding and removing goal

- To carry goal from the start, list `goal` in `"ext"` in the source folder's agent-level meta (by default `S/agent/meta.json`).
- While running, `X agent ext add goal` adds it immediately, with no goal set.
- `X agent ext rm goal` removes it immediately. If a goal is set, first delete it per "goal clear" and remove its registered hook and tool, then remove the extension. Adding it back leaves no goal set.

### Where goal's things are

- Requests: `X agent goal …`, a request to agent.
- Store the goal and counts under `X/agent/` in the agent's instance; storage is up to the implementation. Removing goal deletes these records.
- Its registered hook and tool appear in `X agent hook ls` and `X agent tools ls`.

### goal when X stops and starts again

goal follows "Carry on from the instance" in aos-spec/agent: after a stop and a start, the goal, state, and counts carry on.

## goal commands

### goal

`X agent goal`: print the current goal (state, content, consecutive reminders, total reminders, and, if it has one, its check, with the check's time limit when `-t` gave one). If none is set, print nothing.

### goal set

`goal set [-n|--nudges N] [-m|--max M] [--check LINE [-t|--timeout SEC]]`: set a new goal. Read its content from stdin or after argv. Split content from flags as in agent's say, treating the content as that rule's message. Start the reminder count at 0.

- N: pause after this many consecutive reminders without progress. Default 3.
- M: pause after this many reminders in total since set. If not set, there is no limit.
- LINE: a program that says whether the goal is reached, one line of text `<target> [argv...]` per "Programs to run later" in aos-spec/base/req (for example `--check "/abs/check a.txt"`). See "goal done and goal clear". Not set by default.
- SEC: seconds the check may run; then it is killed and has not passed. Default 20; above 0, at most 280, because `goal_done` is a tool that may run 300 s and waits for the check. A larger value, or `-t` without `--check`, is refused and no goal is set.

Also register one notify hook and one tool:

- `done` event → call `X agent goal remind`, passing the event's `"tools"` (nudge).
- Tool `goal_done` → call `X agent goal done`, so the agent can say it is done. The tool finds the agent through `AOS_AGENT_SELF` in env. The description sent to the model holds the goal's content, so the model knows the goal from its next round on, before any reminder. A new `goal set` replaces it.

### goal done and goal clear

- `goal done [--force]`: mark the goal done; stop reminders. If the goal has a check, run it first (exec, in the agent's cwd, with a tool's env, the current goal as JSON on stdin). Exit code 0 passes. Otherwise change nothing: return a non-zero exit code and say in English why, with what the check printed, so the model that called `goal_done` reads what is missing. `--force` marks it done without the check. The check's time limit is that of `goal set`, also for `goal done` by a person; it is kept over a restart.
- `goal clear`: delete the goal and remove its hook and tool. The implementation handles a hook or tool already removed by someone else.

### goal_done before any work

When the agent's own model calls `goal_done` in a round and no other tool of its rounds has worked (exit code 0) since `goal set`, do not mark the goal done: the tool fails and says to do the goal first, or to call again if the goal needs no tool. This happens at most once for a goal; the next call goes through (and runs the check, if there is one). `goal done` by a person, and an eca, whose CLI has tools of its own that the agent does not see, are not affected.

### goal remind

`goal remind [--tools K]`: intended for the hook; people can call it too (without `--tools`, K is 0).

- K > 0 (tools were used in this round) counts as progress: reset the consecutive count to 0, but still nudge.
- If no message is queued and the goal is still in progress, say `goal: <content> (reminder N)` to the agent.
- After N consecutive reminders without progress or M reminders in total, pause the goal and send one more message saying it is paused. `goal set` starts again.

### How reminders are counted

In `goal: <content> (reminder N)`, N is the total reminder number since `goal set`, not the consecutive count. When tool use resets the consecutive count to 0, still nudge and increment N.

This is the same count used by "M reminders in total" in `goal set -m M`. The message saying the goal is paused is not a reminder and is not counted.

### The three goal events

goal sends three events with emit:

- `goal_set`: a new goal was set.
- `goal_done`: the goal was marked done.
- `goal_paused`: the goal was paused for lack of progress.

The content is the current goal as JSON: `"agent"`, state, content, consecutive reminders, total reminders. The names are not reserved; others can emit them too.
