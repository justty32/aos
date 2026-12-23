This file is the implementation file of the goal extension: where the hook and the tool that `goal set` registers are.

# goal: implementation

← [goal](readme.md)

Nothing in this file is required by the spec: another implementation may put them elsewhere.

## goal set

- The hook on `done` is `$AOS_HOME/lib/agent/goal/goal_remind`, named `goal_remind`.
- The tool is `$AOS_HOME/lib/agent/goal/goal_done`, named `goal_done`.

## The check

A check may run 20 seconds; then it is killed and has not passed. At most 500 characters of what it printed are given back.
