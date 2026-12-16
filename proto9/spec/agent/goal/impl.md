This file is the implementation file of the goal extension: where the hook and the tool that `goal set` registers are.

# goal: implementation

← [goal](readme.md)

Nothing in this file is required by the spec: another implementation may put them elsewhere.

## goal set

- The hook on `done` is `$AOS_HOME/lib/agent-1207/builtin/goal_remind`, named `goal_remind`.
- The tool is `$AOS_HOME/lib/agent-1207/builtin/goal_done`, named `goal_done`.
