This file is the implementation file of the timer spec: the timer proc, how it is started, stopped and restarted, its numbers, its log lines, and where it keeps its list.

# timer: implementation

← [timer](readme.md)

Nothing in this file is required by the spec: another implementation may run timer differently and still answer every call the same way.

## Where timer accepts requests

The list is kept in `X/agent/timer/list.json`. Each timer there also records whether its last run could not be called; `ls -j` shows it as `"cannot_call"`.

## timer is carried on

- The agent reads the list once before it comes up, only to see that it can be read. The timer proc reads it again when it starts and is the only one that writes it.
- When the file goes bad while the agent runs and the timer proc is started again, the timer proc exits without writing it, and the reason, with the file's name, is a warning in status (see "When the timer proc crashes").

## The timer proc

The agent starts its own proc, `$AOS_HOME/lib/agent/timer/timerproc X S` (S, its source folder), to run timer. It is a child of the agent in a session of its own. The agent talks to it on its stdin and stdout, one JSON object a line, and forwards each `X agent timer …` request to it, putting its own end frame on the answer.

## No timers, no timer proc

An agent with nothing to time runs no timer proc. Callers see no difference but the missing proc.

- At its start, the agent starts the timer proc when the kept list holds a timer or `S/agent/timer/timers.json` is there, a broken one included (its warnings come from the timer proc).
- Otherwise the first `X agent timer …` request starts it and is answered once it is up. Requests that arrive together start one. `ls` (with or without `-j`) does not start it: while no timer proc runs and the kept list holds no timer, the agent answers it with no lines.
- The timer proc says it is idle when it has had no timer, no call running, no request except `ls`, and no list it could not write, all for 60 seconds. The agent then ends it, unless a request was handed over that the timer proc had not answered when it said so. X's log has a line for this. The next request starts it again.
- A start of the timer proc for a request does not apply `S/agent/timer/timers.json`: that file is applied when the agent starts, not when the timer proc comes back. So a one-time timer from it is not added a second time, and an edit waits for the next start of the agent, as it does while the timer proc runs.
- `X/agent/timer/list.json` is first written by the timer proc, so an agent that never had a timer has no such file.

## timer when agent stops and starts

- On start, the agent first becomes able to accept messages, then sends `started`, then starts the timer proc if there is something to time (see "No timers, no timer proc").
- A timer request that arrives before the timer proc is up waits in the agent for at most 15 seconds.
- On stop, the agent closes the timer proc's stdin; the proc kills the calls still running and exits.

## Timers from the source

- The timer proc applies `S/agent/timer/timers.json` after it reads its list and before it says it is up: at the start of the agent, and each time the agent starts it again after a crash, but not when it is started for a request.
- In `list.json` a timer from the file keeps its definition, with defaults filled in, under `"source"`; a timer added with `add` has no `"source"`.
- Its warnings go to `X/log` as well as to status.

## When the timer proc crashes

- If the timer proc ends without the agent having ended it, the agent starts it again.
- A start fails when the proc ends before it says it is up, or ends within 5 seconds.
- After three failed starts in a row, the agent stops trying and puts a warning in status.
- The count of failed starts begins again when the agent stops and starts again.

## When the agent is gone

The timer proc reads its stdin from the agent. When the agent is gone, that stdin ends, and the proc ends by itself.

## Due

The timer proc looks at the clock at least once a second.

## Missed

- A run that comes more than 5 seconds late while the timer proc is running counts as missed.
- While it keeps running, the timer proc cannot tell machine sleep from a clock set back; it only sees lateness.

## Failure

`"output"` of `timer_failed` holds the last 5 lines of the target's stdout. Only the last 64 KiB of the target's output is kept while it runs.

## timer's log

- The timer proc's stderr is the agent's stderr, recorded in `X/log`.
- Lines read `<time> timer: <one sentence>`.
- Only failures, skips, missed runs (made up or not), and the timer proc's own start and stop are logged, not successes.
