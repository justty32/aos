This file is the entry of the eca spec's implementation file: the standard eca's own choices, which the spec does not require.

# eca: implementation

← [eca](../readme.md)

Nothing in this folder is required by the spec: another eca may keep its screen another way and choose other numbers. A section that fills in a rule has that rule's heading.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | `aos-eca-run` in front of each CLI and its refusal told apart, the screen as a tmux session (name, keys, env) and its slot handed to the pane, closing it and noticing it gone, peek's lines, how a message joins a running turn (`X/eca/interject/`), the default time limits, what it reads from Claude Code's replies, the `--fresh` flag |
| Branch | [line.md](line.md) | eca-llm's `--env` and `--merge-settings`, where the env reaches, what `X agent llm` and `peek` show of them; the CLI's temp folder (`TMPDIR`) and when it is cleaned |
| Branch | [screen-relay.md](screen-relay.md) | How `open -a` is relayed: which ecas, the agent's tmux client, the leave keys, buffers, the terminal's reset |
| Branch | [background.md](background.md) | The keeper that holds a CLI off screen, its files, when the CLI stays and ends, and the `background:` line of the status |
| Branch | [yield.md](yield.md) | Giving way to a person: `eca open --yield`, stopping the call, the slot, the quiet time, the reminder and the lines shown |
| Branch | [usage-limit.md](usage-limit.md) | A usage limit: the CLIs' words, how the reset time is read, the margin, switching it off, what is kept |
| Branch | [eca-usage.md](eca-usage.md) | How `eca-usage` asks `eca quota`, and how the agent reads an idle screen, sends `/usage`, and prints |
| Branch | [guard.md](guard.md) | How the guard is attached at every start of Claude Code, and the files of each judged step |

Runnable files: none. The implementation is the eca in `proto9/lib/agent/eca`.
