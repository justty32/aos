This file is the "the llm time limit" branch of the eca spec: a CLI adapter call has a longer default limit of its own.

# eca: the llm time limit

← [eca](readme.md)

"llm timeout", "When the limit is hit", "Reminder when sent again", "Others asking the model use the same limit", and a failed llm call: see aos-spec/agent. The compact extension: see aos-spec/agent/compact. The CLI adapter: see main. Which agent is an eca: see the branch [as-eca.md](as-eca.md).

## The CLI adapter's limit

One call to eca's llm (the CLI adapter) has a default limit of its own, much longer than agent's default. In one call, the CLI completes a whole task itself (calling tools and editing files), often taking more than a few minutes.

- Whether it is an eca follows "Which agent is an eca" in the branch [as-eca.md](as-eca.md) (its own declaration, not whether the llm is a CLI adapter).
- To change the limit, follow "llm timeout" in aos-spec/agent (`X agent llm timeout`, `S/agent/llm-timeout`); an explicit setting takes priority.
- On timeout, follow "When the limit is hit" in aos-spec/agent: kill the CLI's entire process group, count it as a failed llm call, and write the log line. When sending again, prepend the reminder line (see "Reminder when sent again" in aos-spec/agent). The CLI may already have done part of the work in its conversation; the reminder tells it to check first. A round put into the open screen also stops its turn there: see aos-spec/agent/eca/eca-a2a/interrupt.
- The limit ends with the reply. How long a CLI may stay after it: see "What ends it" in [background.md](background.md).
- The limit is on the whole call: messages that join a running turn (see "Joining a running turn" in main) do not extend it.
- The time a call waits in the line of the eca kernel for a slot counts inside the limit (see "When no slot is free" in aos-spec/agent/eca/kernel).
- The compact call that writes a summary uses this limit too, per "Others asking the model use the same limit" in aos-spec/agent.
