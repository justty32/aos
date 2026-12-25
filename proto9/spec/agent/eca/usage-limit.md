This file is the "usage limit" branch of the eca spec: a round the CLI ends because the account's usage limit is used up: who is told, and going on by itself once after the reset.

# eca: at a usage limit

← [eca](readme.md)

A failed llm call, "No automatic retry", `ctl retry`, `ctl pause`, `ctl cancel`, `agent status`: see aos-spec/agent. `--from`: see the branch from in aos-spec/agent. Letters: see aos-spec/agent/mail. The CLI adapter: see [main.md](main.md). The user node: see aos-spec/agent/attention.

## At a usage limit

When the CLI says that a usage limit of its account is used up (Claude Code: `You've hit your 5-hour limit · resets 5:20pm (Asia/Taipei)`), the round stops as for any failed llm call and its messages are kept. Two things are added, only for this failure and only when X's llm is the CLI adapter: the senders are told, and the round goes on by itself once after the reset.

- A short throttle of the server is not a usage limit.
- An llm kernel's limits are not either: an agent on an llm kernel follows aos-spec/llm/kernel, and nothing here applies to it.

## Tell the senders

X sends one letter to each agent whose messages wait in the stopped round (the `--from` of the messages). It says that X stopped, the CLI's reason, when the limit resets, that the messages are kept, whether and when X goes on by itself (if not, why), and the call that makes it go on earlier (`X agent ctl retry`), for a limit that was reset by hand.

- Not to X itself and not to the user node. A message without `--from` has nobody to tell.
- Once a sender for one reset time, also when more of its messages come and stop, or X starts again. Another letter goes out only when the reset time, or whether X goes on by itself, is no longer what the last one said. So two agents on one account do not write to each other without end.
- A letter that cannot be delivered is not tried again; X's log says so.

## Go on by itself once

A little after the reset time X reruns the stopped round, as `X agent ctl retry` does. This is the only exception to "No automatic retry".

- Until then `X agent status` shows the time.
- One reset time is used once. If the round stops at a usage limit again, only another reset time sets a new time.
- What takes the round or halts X makes the time void: `ctl retry`, a new message (it takes the kept ones along), `ctl cancel`, `ctl pause`. If the round then stops at the limit again and that reset time was not used yet, the time is set again. `ctl cancel <id>` drops only that message; the others still go on.
- The time is kept over a restart. If it passed while X was down, X goes on once soon after its start.
- Agents on one account do not all start at the same moment.
- If the screen is open at that time, X waits until it is closed.
- No time is set, but the letter goes out, when no reset time can be read from the CLI's words, when it is switched off for this eca, or when the turn ran in the open screen: the CLI may wait there and go on with the work by itself, and a second try would do the work twice (see "The CLI ends the turn with an error" in aos-spec/agent/eca/eca-a2a).

How the reset time is read and how to switch this off are up to the implementation.
