This file is the spec of timer, an agent subdomain: run a program for the agent when its scheduled time arrives.

# timer: the timer spec

← [agent](../readme.md)

A hook fires on an event; a timer fires at a scheduled time. `X agent timer add` schedules a target to run at intervals, after a delay, or at a set time; `rm` and `ls` remove and list schedules. The agent starts its own timer proc to run targets when due. While the agent is stopped or asleep, the timer is stopped too; missed runs are made up or skipped according to the schedule.

Read this if you schedule work for an agent or build one.

## Why

An agent acts only when someone speaks to it or an event occurs. To make it do something daily or at intervals, something must call it by the clock. timer provides this within the agent.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | The timer proc, hooking up to agent (settings, start and stop order, timer crashes, the agent is gone), `add`, `rm`, `ls`, due, missed, failure, log, busy agent, waking, who can use it |
| Details | [main-detail.md](main-detail.md) | Edge cases of some rules in main: time formats and the target of `add`, the columns of `ls` |

Runnable files: none.
