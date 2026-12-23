This file is the "what stays with aos" branch of the claude extension: letters, goals, and timing still use aos; how CLI session messaging, subagents, agent teams, goals, and scheduling fit an eca.

# claude: what stays with aos

← [claude](readme.md)

"Starting other procs", the llm time limit, and a round: see aos-spec/agent. Letters: see aos-spec/agent/mail. goal: see aos-spec/agent/goal. timer: see aos-spec/agent/timer. The kernel's `ls`: see aos-spec/proc/kernel. The CLI adapter, the screen, "Three things left alone", and "When eca is stopped": see aos-spec/agent/eca. The inbox, "Each message names its sender", and "Delivered": see aos-spec/agent/eca/eca-a2a. Starting the CLI, a round off screen, and "Agents still talk through aos": see main. Below, X is the endpoint of an eca carrying claude.

Session messaging: the Claude Code feature for passing messages between sessions one user has open.

## Letters still go by aos letters

Letters between agents follow aos-spec/agent/mail. Session messaging is not a letter: the other side must be open at that moment, there is no status or reply reference, nothing enters a mailbox, and the receiving side keeps no record. An agent using another kind of CLI cannot receive it.

This spec leaves the CLI's own use of session messaging alone: aos does not see it or guarantee delivery. To reach another agent, send a letter.

A message to a session on another machine passes through Anthropic's servers; aos letters do not leave this machine.

## The inbox is only for eca-a2a

On Claude Code, eca-a2a's inbox is the entry that receives session messages.

- For a screen with eca-a2a, the adapter sets it to accept.
- For a round off screen or a screen without eca-a2a, the adapter sets it to refuse. That run answers only what the agent passes to it.
- The entry checks only for the same operating-system user, not who sent the message. Other sessions can put messages into an open screen too. The sender's name is not proof of identity (see "Each message names its sender" in eca-a2a).
- The CLI limits incoming messages: it drops identical messages received close together as duplicates, refuses too many at once, and refuses messages that are too long. A dropped or refused message is never taken in: its delivery fails per "Delivered" in eca-a2a.

## Subagents and agent teams are not agents

Subagents, agent-team teammates, and background sessions the CLI starts itself during a round count as its own tools (see "Three things left alone" in aos-spec/agent/eca).

- They are not aos agents: they have no endpoint or mailbox and do not appear in the kernel's `ls`.
- Their usage counts toward this round until it is answered, then to the CLI's own turns (`own` in the usage record of aos-spec/agent/eca).
- They may go on after the round is answered (see "A CLI that stays" in aos-spec/agent/eca/background). They should end when the round is killed or eca stops. For cleanup of those running in other processes, see the same heading in impl.md.

For an aos agent, ask the kernel to start one per "Starting other procs" in aos-spec/agent.

## Goals still use aos goal

`X agent goal` follows aos-spec/agent/goal; it does not become the CLI's own goal.

- The CLI's own goal (`X agent say /goal …`, or typed in the screen) is the CLI's business. It runs entirely within one round; the agent sees one long model call. `X agent goal` does not show it, and the llm time limit still kills it.
- Do not set the same goal on both sides: after the CLI finishes its round, the agent's goal reminds it again. Nobody checks this.

## Timing still uses aos timer

Timed work follows aos-spec/agent/timer. The CLI's own scheduling fires only while that CLI is running and idle:

- For a round off screen, the adapter turns CLI scheduling off. The CLI ends once the round is answered and its background work is done, so scheduled work would mostly never fire. A turn it takes when background work ends belongs to the CLI too.
- While the screen is open, scheduling stays on; this spec leaves it alone. A scheduled turn belongs to the CLI, not the agent, just like a person's turn in the screen. After the screen closes, nothing fires or makes up missed runs.
- Timed tasks in the vendor's cloud run on other machines and do not belong to this agent.
