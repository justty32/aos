This file is the implementation file of the agent spec: the standard agent's default time limits, the lines after the first in its status, how it calls tools, when it saves for being cut off, and the env it drops at start.

# agent: implementation

← [agent](readme.md)

Nothing in this file is required by the spec: another implementation may choose other numbers, lines, and ways.

## llm timeout

The default limit on one model call is 300 seconds.

## ask waits too long

Without `-t`, `ask` waits at most 600 seconds.

## agent status

After the first line come, in this order:

- `round: <ids> <phase> since <UTC> step <n> [deadline <UTC>]`, while a round runs. Rewrite the line at each phase change and remove it when the round ends.
  - `<ids>` is the round's message ids joined by commas without spaces.
  - `<phase>` is `llm` for a model call, `tool <name>` for a tool call, or `hook <name>` for a blockable hook run inside the round. Use the tool name as the model gave it, or `?` if it gave none.
  - `since` is when the phase began, in UTC as `YYYY-MM-DDTHH:MM:SSZ`. `step` starts at 1 for the first phase and increases by 1 at each new phase.
  - `deadline` is `since` plus the phase's own time limit, in the same UTC form. Omit it when the phase has no limit.
- `compacting: …`, while the compact extension runs, one line rewritten at each phase change. Times are written as in the log (see "Format" in the log of aos-spec/proc), for example `2026-12-21T15:02:11Z`; `<t>` is when the phase began and `<t0>` when compact was accepted:
  - `compacting: waiting for a stop between steps since <t>, asked <t0>, gives up at <t0+300s>`
  - `compacting: before_llm hooks since <t>, asked <t0>, gives up at <t0+300s>`
  - `compacting: waiting for the screen since <t>, asked <t0>, gives up at <t0+300s>`
  - `compacting: model call since <t>, asked <t0>, gives up at <t+llm limit>`
  - `compacting: replacing history since <t>, asked <t0>`

  `gives up at` in the first three is `<t0>` plus the budget fixed when compact was accepted (see "Time limit before the model call" in aos-spec/agent/compact; 300 s as printed here, or the llm limit when that is shorter); in the model phase it is `<t>` plus the llm limit. The file is written on change, so it shows times, not a count of seconds.
- `background: … since <UTC>: …`, on an eca, while only background work is left of the round (see "The status line" in the implementation file of aos-spec/agent/eca).
- `yielded: …`, on an eca, while the agent starts no round because a person has the screen (see "The lines shown" in the implementation file of aos-spec/agent/eca).
- `waiting: <ids> (…)`, for a stopped round whose messages go to the model with the next message.
- `parked: <ids> (…)`, one line per parked round.
- `warning: …` lines.

A reason inside these lines is put on one line. One over 800 characters keeps its first 495 and its last 300, with ` ... ` between: what to do about it is said last. A warning already listed is not added again; only the last 10 are kept, and they are not cleared by themselves.

## Calling a tool

- A tool may run for at most 300 seconds; this cannot be changed. When the time is up, the tool and everything it started are killed, and the model gets `error (exit 124): timed out after 300 s` as the result.
- A failed tool's result is `error (exit N): ` followed by its stdout.
- The tool's stderr is not given to the model ("Only stdout is the result" in aos-spec/llm leaves where it goes open). It goes to a temporary file. After the call, `X/log` gets one line, `tool <name>: N bytes on stderr, not given to the model …`, and the file is dropped. A tool that wants its errors seen prints them on stdout.
- The inputSchema check knows only these keywords: `type` (one or a list), `enum`, `const`, `properties`, `required`, `additionalProperties` (false or a schema), `items`, `minimum`, `maximum`, `minLength`, `maxLength`, `minItems`, `maxItems`. Others are ignored.

## Cut off

The instance is saved after each step of a round: when the round starts (its ids are fixed and its messages are in history), when a message joins it midway, after the model's reply that carries calls, and after each tool result goes into history. So a tool cut off mid-run has its call in history and no result, as after a normal stop.

The line in `X/log` reads `the round <ids> was running when the agent was cut off: it waits …`, ending with whether it waits for the next message or stays parked.

## Inherited env is dropped

When an agent starts, it drops `AOS_AGENT_SELF`, `AOS_PROC_SELF`, `AOS_HOOK_EVENT`, and `AOS_KERNEL` from the env it inherited, and gives tools, hooks, and the llm only its own. A hook that runs a one-shot `S agent ask` therefore does not pass its own values on.
