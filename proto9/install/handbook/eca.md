Eca: an agent whose model is a CLI, such as Claude Code, in a screen a person can open. Everything on the agent page works on it too; this page is the screen and the CLI. X is the eca's root.

# what

## eca

An agent whose llm passes each call to a CLI that runs in a screen a person can attach to. Its conversation, mail, timer and hooks work as for any agent.
Spec: `iface/agent/eca/readme.md`

## screen

The CLI in a terminal that stays open, in the same conversation as the agent's rounds. While it is open, a round through the llm fails, and runs again once the screen is gone.
Spec: `iface/agent/eca/main.md#/Same conversation`

## duties

Which jobs the CLI does itself and which aos does, on an eca carrying claude (every eca on Claude Code, unless taken off): notes, instructions, tools, hooks, compacting, timing.
Spec: `iface/agent/eca/claude/main.md#/Claude Code ecas carry claude by default`
Spec: `iface/agent/eca/claude/main.md#/The duty table`
Spec: `iface/agent/eca/claude/main.md#/Which duty is done by whom`

## eca-a2a

An eca extension that puts messages into the open screen instead of failing the round. Letters still go into the mailbox either way.
A round put in and then cancelled or cut by the time limit gets one Escape in the screen while its turn runs.
Spec: `iface/agent/eca/eca-a2a/readme.md`
Spec: `iface/agent/eca/eca-a2a/interrupt.md#/A cancelled round stops its turn`
Spec: `iface/agent/eca/eca-a2a/interrupt.md#/A person stops the turn`

## left alone

What a person types in the screen, the CLI's own tools, and the CLI changing its own conversation are not seen by the agent. One exception: a person's Escape on the CLI's turn answering a round put into the screen drops that round (eca-a2a above).
Spec: `iface/agent/eca/main.md#/Three things left alone`

## history

Its CLI keeps the conversation, so `agent history rm`, `set` and `summarize` are refused (exit 2, nothing changed). Instead: `agent compact` for a summary of older entries, `agent ctl cancel` for a round not wanted. `ls` and `append` work as on any agent.
`agent clear` works here: the next round starts a new CLI conversation, with no recap; refused while the screen is open (`eca close` first).
Spec: `iface/agent/eca/main.md#/history rm, set and summarize are refused`
Spec: `iface/agent/eca/clear.md#/clear on an eca`

## guard

On Claude Code, `X/eca/guard/mode` (`off`, `log`, `block`; no file is off) switches eca's guard: a hook that judges each Bash step before it runs and, in `block`, stops three slips (deleting outside scratch, a heredoc into a repo, a bare `ls` whose output is read). It holds in the screen and in rounds off screen; judged steps go to `X/eca/guard/log.jsonl`. If the llm line has its own `--settings`, `block` refuses to start the CLI.
Spec: `iface/agent/eca/guard.md#/The mode`
Spec: `iface/agent/eca/guard.md#/When the guard cannot be attached`

## compact

Carrying claude, `agent compact` asks the CLI to compact (claude's `compact` item, on unless taken off), and fails while the screen is open. Taken off, or without claude, compact works as for any agent. Either way it fails when the agent does not carry llm-self: the CLI would not have the history.
Spec: `iface/agent/eca/claude/compact.md#/compact is on by default`
Spec: `iface/agent/eca/claude/compact.md#/The compact item`
Spec: `iface/agent/eca/restart.md#/No compacting without AOS_AGENT_SELF`

## files

`X/eca/usage.jsonl` records the model's use and `X/eca/steps/` what hooks write. Carrying claude, `X/eca/claude/` holds what Claude Code is handed.
Spec: `iface/agent/eca/as-eca.md#/Where eca's things are`
Spec: `iface/agent/eca/claude/main.md#/Where claude's things are`

## slot

With `--eca-kernel K` in the llm line, each CLI first takes a K slot; a round may wait and `eca open` be refused. See `doc/handbook/eca-kernel.md`.
Spec: `iface/agent/eca/main.md#/CLI adapter`

# req

## open

- Open the screen and print its name:
  `aos req X eca open`
- Wait up to a minute for a round outside the screen, then open:
  `aos req X eca open --wait 60`

Mind: while the screen is open, rounds through the llm fail; they run again once it is closed. `iface/agent/eca/main.md#/Blocked while the screen is open`
Spec: `iface/agent/eca/main-screen.md#/open`
Spec: `iface/agent/eca/main-screen.md#/No open while running outside the screen`

## close

- Close the screen, keeping the conversation:
  `aos req X eca close`

Mind: it is refused while the CLI is answering.
Spec: `iface/agent/eca/main-screen.md#/close`
Spec, what runs again after: `iface/agent/eca/main-screen.md#/When the screen is gone`

## watch

- Follow what it does until this round is answered:
  `aos req X eca watch`

Spec: `iface/agent/eca/main-screen.md#/watch`

## peek

- See its state at once, without waiting in line:
  `aos req X eca peek status`
- See its use at once:
  `aos req X eca peek usage`

Mind: only these two. Any other CLI command goes in line as a message, `aos req X agent say /context`.
Spec: `iface/agent/eca/main-screen.md#/peek`

## ext ls

- See the eca extensions X carries:
  `aos req X eca ext ls`
- Take claude off (a plain eca, kept across restarts), from the next CLI start; on Claude Code it is carried by default:
  `aos req X eca ext rm claude`
- Take it on again:
  `aos req X eca ext add claude`
- Compact with a summary call, as any agent, instead of Claude Code's own /compact:
  `aos req X eca claude ext rm compact`
- Let Claude Code do the compacting again (the default):
  `aos req X eca claude ext add compact`

Spec: `iface/agent/eca/as-eca.md#/Which eca extensions it carries`
Spec: `iface/agent/eca/claude/main.md#/Claude Code ecas carry claude by default`
Spec: `iface/agent/eca/claude/main.md#/Items at the claude level`

## ext add eca

- Make a running agent an eca:
  `aos req X ext add eca`

Mind: its llm must be a CLI adapter; nobody checks. `iface/agent/eca/main.md#/CLI adapter`
Spec: `iface/agent/eca/as-eca.md#/Which agent is an eca`

# exec

## open -a

- Open the screen and put your own terminal on it:
  `aos exec X eca open -a`
- Wait first for a round outside the screen:
  `aos exec X eca open -a --wait 60`

Mind: only on a terminal, so it is run, not asked. Without `-a` it is a request, `aos req X eca open`.
Spec: `iface/agent/eca/main-screen.md#/open -a`

## eca-usage

- See the Claude Code account's use, on a spare eca:
  `aos-eca-usage X`

Mind: a plain command, not `aos exec`; only on an idle open screen that nobody types in.
Spec: `iface/agent/eca/eca-usage.md#/Calling eca-usage`

# works

## round

How a round goes through the CLI, in the order it happens:

1. The agent calls its llm, which on an eca is a CLI adapter. `iface/agent/eca/main.md#/CLI adapter`
2. If the screen is open, the call fails at once and the round stops. `iface/agent/eca/main.md#/Blocked while the screen is open`
3. Otherwise the adapter passes it to the CLI, in the same conversation. `iface/agent/eca/main.md#/Same conversation`
4. The CLI calls tools itself, and the agent's tools through aos-mcp. `iface/agent/eca/main.md#/CLI adapter`
5. A message said meanwhile (not `--queue`, no images, not `/...`) joins this turn and shares its answer; one the CLI does not take in waits for the next round. `iface/agent/eca/main.md#/Joining a running turn`
6. The adapter answers when the CLI is done, within its own time limit. `iface/agent/eca/timeout.md#/The CLI adapter's limit`
7. The use the CLI reports is recorded. `iface/agent/eca/ledger.md#/usage.jsonl`

Ours, not the spec's: `iface/agent/eca/impl/readme.md`

## screen

What happens around the screen:

1. `open` refuses while a model call runs outside the screen. `iface/agent/eca/main-screen.md#/No open while running outside the screen`
2. `open` prints the screen's name, and `open -a` attaches your terminal. `iface/agent/eca/main-screen.md#/open -a`
3. While it is open, rounds through the llm stop. `iface/agent/eca/main.md#/Blocked while the screen is open`
4. Once it is gone, the rounds it stopped run again. `iface/agent/eca/main-screen.md#/When the screen is gone`
5. When the eca stops, its screen closes and the conversation is kept. `iface/agent/eca/as-eca.md#/When eca is stopped`
