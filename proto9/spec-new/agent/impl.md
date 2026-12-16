This file is the implementation file of the agent spec: the standard agent's default time limits.

# agent: implementation

← [agent](readme.md)

Nothing in this file is required by the spec: another implementation may choose other numbers.

## llm timeout

The default limit on one model call is 300 seconds.

## ask waits too long

Without `-t`, `ask` waits at most 600 seconds.
