This file is the "usage limit" branch of the eca spec's implementation file: the CLIs' words, how the reset time is read, the margin, the switch, and what is kept.

# eca: implementation (usage limit)

← [implementation](readme.md)

Nothing here is required by the spec. The rules: see [usage-limit.md](../usage-limit.md).

## The CLIs' words

No CLI gives eca-llm a field for the reset time; it is in the text of the failure. These forms are read, wherever the text comes from:

| Words | Where from | Read as |
|---|---|---|
| `resets 5:20pm (Asia/Taipei)`, `resets 4am` | Claude Code | the next such time of day in that zone; no zone: this computer's |
| `resets Dec 26, 4pm`, `resets Mon 12:00am` | Claude Code, a limit days away | that day; a date without a year is the next one |
| `try again at 3:45 PM`, `try again at Dec 29th, 2026 3:45 PM` | Codex | the same |
| `Try again in ~90 min.` | pi with a ChatGPT account | from now |
| `reset after 3h12m5s`, `resets in 3h12m` | agy | from now |

- A text counts as a usage limit when it says `hit your … limit`, `usage limit` (or session, weekly, 5-hour, spend limit), `quota reached`, `quota will reset`, or `exhausted your capacity` or `quota`. `not your usage limit` does not count.
- A time of day at most 5 minutes ago is the one just passed, not tomorrow's.
- An unknown zone, a date that does not exist, and a time more than 32 days away count as not readable.
- Two reset times at most 120 seconds apart are the same one. So is a time of day that reads as exactly one day after the one just used.

## When it goes on

- 60 seconds after the reset time, plus up to 60 more: a number made from X's path, so an agent keeps its own. A time that passed while X was down: up to 60 seconds after the start.
- A thread of the agent waits, only while a time is set, and looks at the clock at least every 30 seconds, so a computer that slept is late by no more than that. No timer proc is started, and `agent timer ls` does not show it.
- An open screen is looked at every 5 seconds until it is gone.
- `agent status`, in the `waiting:` line: `they go to the model by themselves at 2026-12-25 17:21 +0800, with the next message, or agent ctl retry`. X's log gets a line when the time is set and when the round goes on.

## Switch it off

`X/eca/conf.json`: `{"resume_at_reset": false}`. No file or no key: on. A file that is not a JSON object, or another value: on, and one warning line in X's log at each stop. It is read when a round stops and again when the time comes. The letters go out either way.

## What is kept

In `X/agent/save.json`: the time as `"wake"` of the stopped round, and `"limit"`: `{"at": the reset time, "tried": the one last used, "told": {sender: [reset time, time to go on or null]}}`, until the CLI answers again. A fork does not get `limit`.
