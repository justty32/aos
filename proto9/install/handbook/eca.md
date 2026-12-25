Eca: an agent whose model is a CLI, such as Claude Code, in a screen a person can open. The agent page applies too. X is the eca's root.

# what

## eca

Its llm passes each call to a CLI. Conversation, mail, timer and hooks work as for any agent.
Spec: `spec/agent/eca/readme.md`

## screen

The CLI in a terminal that stays open, in the rounds' conversation. While open, a round through the llm fails, and runs again once it is gone.
Spec: `spec/agent/eca/main.md#/Same conversation`

## duties

Which jobs the CLI does and which aos does, carrying claude (every eca on Claude Code, unless taken off): notes, instructions, tools, hooks, compacting, timing.
Spec: `spec/agent/eca/claude/main.md#/Claude Code ecas carry claude by default`
Spec: `spec/agent/eca/claude/main.md#/The duty table`

## eca-a2a

An eca extension that puts messages into the open screen instead of failing the round. Letters still go into the mailbox.
A round put in and then cancelled or cut by the time limit gets one Escape in the screen while its turn runs.
Spec: `spec/agent/eca/eca-a2a/readme.md`
Spec: `spec/agent/eca/eca-a2a/interrupt.md#/A cancelled round stops its turn`

## left alone

The agent does not see what a person types in the screen, the CLI's own tools, or the CLI changing its conversation. Except: Escape on a round put into the screen drops it.
Spec: `spec/agent/eca/main.md#/Three things left alone`

## history

The CLI keeps the conversation: `agent history rm`, `set` and `summarize` are refused (exit 2); `ls`, `append` work. Use `agent compact`, or `agent ctl cancel` for a round not wanted.
`agent clear` starts a new CLI conversation, with no recap; refused while the screen is open.
Spec: `spec/agent/eca/main.md#/history rm, set and summarize are refused`
Spec: `spec/agent/eca/clear.md#/clear on an eca`

## guard

On Claude Code, `X/eca/guard/mode` (`off`, `log`, `block`; no file is off) switches eca's guard: a hook that judges each Bash step before it runs and, in `block`, stops three slips (deleting outside scratch, a heredoc into a repo, a bare `ls` whose output is read). It holds in the screen and off screen; judged steps go to `X/eca/guard/log.jsonl`. Switch one rule off in `X/eca/guard/conf.json`: `{"rules": {"no-bare-ls": false}}`. `block` refuses to start codex, pi and agy (no hook), and Claude Code whose llm line has its own `--settings` or an `--env`.
Spec: `spec/agent/eca/guard.md#/What it stops`
Spec: `spec/agent/eca/guard.md#/The mode`
Spec: `spec/agent/eca/guard.md#/When the guard cannot be attached`

## compact

Carrying claude, `agent compact` asks the CLI to compact (claude's `compact` item, on unless taken off), and fails while the screen is open. Else it works as for any agent. It fails without llm-self.
Spec: `spec/agent/eca/claude/compact.md#/compact is on by default`
Spec: `spec/agent/eca/claude/compact.md#/The compact item`
Spec: `spec/agent/eca/restart.md#/No compacting without AOS_AGENT_SELF`

## files

`X/eca/usage.jsonl` records the model's use and `X/eca/steps/` what hooks write. Carrying claude, `X/eca/claude/` holds what Claude Code is handed.
Spec: `spec/agent/eca/as-eca.md#/Where eca's things are`
Spec: `spec/agent/eca/claude/main.md#/Where claude's things are`

## usage limit

At a usage limit messages are kept, senders get a letter; X goes on once after the reset (see `agent status`). Reset by hand: `aos req X agent ctl retry`.
Spec: `spec/agent/eca/usage-limit.md#/Go on by itself once`

## slot

With `--eca-kernel K` in the llm line, each CLI takes a K slot: a round may wait, `eca open` be refused. `doc/handbook/eca-kernel.md`
Spec: `spec/agent/eca/main.md#/CLI adapter`

# req

## llm set

- Give the CLI env of its own, such as another account's folder:
  `aos req X agent llm set '$AOS_HOME/bin/aos-eca-llm' claude --env CLAUDE_CONFIG_DIR=/abs/dir --dangerously-skip-permissions`
- Merge your settings under aos's (aos's wins, both hooks run; a wrong type is refused, in guard `block` an unknown key too):
  `aos req X agent llm set '$AOS_HOME/bin/aos-eca-llm' claude --merge-settings /abs/s.json --dangerously-skip-permissions`

Mind: this replaces the whole llm line, so keep its other flags (`aos req X agent llm`); it shows env values as `***`, give them again. Not for secrets.
Spec: `spec/agent/eca/claude/main.md#/The user's own settings are left alone`
Spec: `spec/agent/eca/main.md#/CLI adapter`

## open

- Open the screen and print its name:
  `aos req X eca open`
- Wait up to a minute for a round outside the screen, then open:
  `aos req X eca open --wait 60`

Spec: `spec/agent/eca/main-screen.md#/open`
Spec: `spec/agent/eca/main-screen.md#/No open while running outside the screen`

## close

- Close the screen, keeping the conversation:
  `aos req X eca close`

Mind: refused while the CLI is answering.
Spec: `spec/agent/eca/main-screen.md#/close`
Spec, what runs again after: `spec/agent/eca/main-screen.md#/When the screen is gone`

## watch

- Follow it until this round is answered:
  `aos req X eca watch`

Spec: `spec/agent/eca/main-screen.md#/watch`

## peek

- See its state at once, without waiting in line:
  `aos req X eca peek status`
- See its use at once:
  `aos req X eca peek usage`

Mind: only these two. Any other CLI command goes in line as a message, `aos req X agent say /context`.
Spec: `spec/agent/eca/main-screen.md#/peek`

## ext ls

- See the eca extensions X carries:
  `aos req X eca ext ls`
- Take claude off (kept across restarts), from the next CLI start:
  `aos req X eca ext rm claude`
- Take it on again:
  `aos req X eca ext add claude`
- Compact with a summary call, not Claude Code's /compact:
  `aos req X eca claude ext rm compact`
- Back to /compact:
  `aos req X eca claude ext add compact`

Spec: `spec/agent/eca/as-eca.md#/Which eca extensions it carries`
Spec: `spec/agent/eca/claude/main.md#/Items at the claude level`

## ext add eca

- Make a running agent an eca:
  `aos req X ext add eca`

Mind: its llm must be a CLI adapter; nobody checks. `spec/agent/eca/main.md#/CLI adapter`
Spec: `spec/agent/eca/as-eca.md#/Which agent is an eca`

# exec

## open -a

- Open the screen and put your own terminal on it:
  `aos call X eca open -a`
- Wait first for a round outside the screen:
  `aos call X eca open -a --wait 60`

Mind: on a terminal only. Leave with Ctrl-] then d; `AOS_ECA_LEAVE_KEY=C-a` in your env changes the first key. On Claude Code a running round gives way to you (not with `--wait`); it runs again once you leave, or with eca-a2a after 10 min quiet: set `X/eca/conf.json` `{"quiet_s": 1800}` (`null`: never).
Spec: `spec/agent/eca/screen-relay.md#/What the caller does`
Spec: `spec/agent/eca/yield.md#/When the hold ends`
Spec: `spec/agent/eca/main-screen.md#/open -a`

## eca-usage

- Claude account use (spare eca):
  `aos-eca-usage X`

Mind: no `aos exec`; idle screen, nobody typing. `used_pct` used, `left_pct` left; `complete` false: read again.
Spec: `spec/agent/eca/eca-usage.md#/Calling eca-usage`

# works

## round

In order:

1. The agent calls its llm, a CLI adapter. `spec/agent/eca/main.md#/CLI adapter`
2. Screen open: the call fails at once. `spec/agent/eca/main.md#/Blocked while the screen is open`
3. Else the CLI gets it, in the same conversation. `spec/agent/eca/main.md#/Same conversation`
4. The CLI calls tools itself, the agent's through aos-mcp.
5. A message said meanwhile (not `--queue`, no images, not `/...`) joins the turn, or waits for the next round. `spec/agent/eca/main.md#/Joining a running turn`
6. The adapter answers when the CLI is done, within its time limit. `spec/agent/eca/timeout.md#/The CLI adapter's limit`
7. Its use is recorded. `spec/agent/eca/ledger.md#/usage.jsonl`

## screen

What happens around the screen:

1. `eca open` refuses while a model call runs outside the screen. `spec/agent/eca/main-screen.md#/No open while running outside the screen`
2. While it is open, rounds through the llm stop. `spec/agent/eca/main.md#/Blocked while the screen is open`
3. Once it is gone, they run again. `spec/agent/eca/main-screen.md#/When the screen is gone`
4. When the eca stops, the screen closes; the conversation is kept. `spec/agent/eca/as-eca.md#/When eca is stopped`
