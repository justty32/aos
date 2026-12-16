This file is the "what stays with aos" branch of the claude extension: letters between agents, goals, and timing still use aos's, and how Claude Code's own session messaging, subagents, agent teams, goal, and scheduling count on an eca; details at the end.

# claude: what stays with aos

← [claude](readme.md)

"Starting other procs", the llm time limit, and a round: see aos-spec/agent. Letters: see aos-spec/agent/mail. goal: see aos-spec/agent/goal. timer: see aos-spec/agent/timer. The kernel's `ls`: see aos-spec/proc/kernel. The CLI adapter, the screen, "Three things left alone", and "When eca is stopped": see aos-spec/agent/eca. The inbox, "Each message names its sender", and "Delivered": see aos-spec/agent/eca/eca-a2a. Starting the CLI, a round off screen, and "Agents still talk through aos": see main. Below, X is the endpoint of an eca carrying claude.

Session messaging: the Claude Code feature that lets the sessions one user has open pass messages to each other.

## Letters still go by aos letters

Letters between agents follow aos-spec/agent/mail. Session messaging is not a letter: the other side must be open at that moment; there is no status and no "reply to which letter"; nothing goes into a mailbox, and the receiving side keeps no record; an agent on another kind of CLI cannot receive it.

When the CLI uses session messaging by itself to reach other sessions, this spec leaves it alone: aos does not see it and does not guarantee delivery. For another agent to receive something, send a letter.

A message to a session on another machine passes through Anthropic's servers; aos letters do not leave this machine.

## The inbox is only for eca-a2a

On Claude Code, eca-a2a's inbox is the entry where session messaging receives messages.

- A screen with eca-a2a: the adapter sets it to accept.
- A round off screen, and a screen without eca-a2a: the adapter sets it to refuse. That run answers only what the agent hands it.
- The entry only checks for the same operating-system user, not who put the message in: other sessions can put messages into an open screen too. The sender's name is not proof of identity (see "Each message names its sender" in eca-a2a).
- The CLI has its own limits on incoming messages: an identical one within a short time is dropped as a repeat, too many at once are refused, and one that is too long is refused. For a dropped or refused message, wait T seconds per "Delivered" in eca-a2a; after that it could not be put in.

## Subagents and agent teams are not agents

Subagents, agent-team teammates, and background sessions that the CLI starts by itself during a round count as the CLI's own tools (see "Three things left alone" in aos-spec/agent/eca).

- They are not aos agents: no endpoint, no mailbox, and the kernel's `ls` does not show them.
- Their usage counts toward this round.
- When this round is killed or eca is stopped, they should end with it; for whether those running in other processes are cleaned up, see the details.

For an aos agent, ask the kernel to start one per "Starting other procs" in aos-spec/agent.

## Goals still use aos goal

`X agent goal` follows aos-spec/agent/goal; it does not become the CLI's own goal.

- The CLI's own goal (`X agent say /goal …`, or typed by a person in the screen) is the CLI's business: it runs entirely inside one round, the agent sees only one very long model call, `X agent goal` does not show it, and it is still killed at the llm time limit.
- Do not set the same goal on both sides: after the CLI's side finishes its round, the agent's goal reminds it once more. Nobody checks this.

## Timing still uses aos timer

Timed work follows aos-spec/agent/timer. The CLI's own scheduling fires only while that one CLI is running and idle:

- A round off screen: the adapter turns the CLI's scheduling off. The CLI ends as soon as that round is answered, so anything scheduled would never fire.
- While the screen is open it stays on, and this spec leaves it alone. A turn it starts is the CLI's own, not an agent round, like one a person types in the screen. Once the screen is closed nothing fires any more, and there is no catching up on what was missed.
- Timed tasks in the vendor's cloud run on other machines and do not belong to this agent.

## Details

### The inbox is only for eca-a2a

How: `"crossSessionInbound"` in the settings the adapter hands over, `"accept"` to accept and `"refuse"` to refuse.

### Subagents and agent teams are not agents

Agent-team teammates can each open a tmux pane on a separate tmux server, which eca does not reach when it closes the screen. When the adapter starts the CLI, it sets teammates to run in the same process (`"teammateMode": "in-process"`).

### Timing still uses aos timer

How it is turned off: `CLAUDE_CODE_DISABLE_CRON=1` in the env of a round off screen.
