This file is the spec of timer, an agent subdomain: run a program for the agent when its scheduled time arrives.

# timer: the timer spec

← [agent](../readme.md)

A hook fires on an event; a timer fires at a scheduled time. `X agent timer add` schedules a target to run at intervals, after a delay, or at a set time; `rm` and `ls` remove and list schedules. timer, part of the agent, runs each target when due. While the agent is stopped or asleep, the timer is stopped too; missed runs are made up or skipped according to the schedule. A source folder can also list timers in a file, applied again at each start.

Read this if you schedule work for an agent or build one.

## Why

An agent acts only when someone speaks to it or an event occurs. To make it do something daily or at intervals, something must call it by the clock. timer provides this within the agent.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Where it runs, hooking up to agent (settings, timers from the source, stop and start, when timer cannot run, the agent is gone), what `add`, `rm`, `ls` mean, due, missed, failure, log, busy agent, waking, who can use it |
| Details | [main-detail.md](main-detail.md) | Edge cases of some rules in main: time formats and the target of `add`, the file of timers from the source, what the columns of `ls` hold |
| Implementation | [impl.md](impl.md) | Not required by the spec: the timer proc, its start, stop and restart, its numbers, its log lines, where the list is kept |

Declaration: [decl.json](decl.json), the read-only checks that an agent fits this spec (the `help` of `add`, the exit code 2 of an `add` without `--`, the lines of `ls`); `test/`, the checks that add a timer and wait for it (`late.json`, `late.sh`), run only with `--test`.

Runnable files: none.
