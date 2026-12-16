This file is the "as-eca" branch of the eca spec: when an agent carries eca at level X, where eca's things are, what happens at stop, and which extensions the eca level carries.

# eca: as-eca

← [eca](readme.md)

`ext`, the list, "What to write in the source folder", and "The list is a record": see aos-spec/base/ext. Being stopped, "Callers still waiting at stop", "Messages unanswered at stop", "What X's level can add and remove", and "Which extensions the source carries": see aos-spec/agent. The CLI adapter, open, close, "Blocked while the screen is open", and "When the screen is gone": see main. Below, X is that agent's endpoint and S is its source.

## Which agent is an eca

An agent carries eca at level X. Whether it is an eca depends on what it actually does, not just the list (see "The list is a record" in aos-spec/base/ext). An agent whose llm (the one `X agent llm` prints) is a CLI adapter is an eca, even if the source folder's top-level list does not name eca. After it starts, record what it actually is.

- To start it as an eca, put eca in the source folder's top-level list (see "What to write in the source folder" in aos-spec/base/ext), just as for agent; the instance's list is a record.
- If the list names eca but the llm is not a CLI adapter, it is not an eca: do not record eca, and give a one-line warning. Calling `X eca …` on an agent that is not an eca returns a non-zero exit code.
- While running, `X ext add eca` and `X ext rm eca` are not allowed; see "What X's level can add and remove" in aos-spec/agent. To stop it being an eca, change the llm.

## Where eca's things are

- Requests: only at X, with words starting with `eca`.
- `X/eca/.exec`: the bundled program run by `open -a`; see "open -a" in main.
- `X/eca/usage.jsonl`: see the branch [ledger.md](ledger.md).
- `X/eca/steps/`: see the branch [events.md](events.md).

## When eca is stopped

When eca is stopped (the cases in "Callers still waiting at stop" in aos-spec/agent: `ctl stop`, or the kernel letting it stop itself before killing it), close any open screen as with close in main: kill the entire tmux server and keep the conversation.

- Stop and close even while answering; close's refusal does not apply. That round follows "Messages unanswered at stop" in aos-spec/agent: keep it and send it with the next message after starting again.
- Starting again does not automatically open the screen; use open yourself.
- For rounds stopped by "Blocked while the screen is open": if the screen is gone at restart, rerun them automatically per "When the screen is gone". If it is still there (it was not closed at stop, for example because eca was killed by SIGKILL), wait until it is gone, then rerun them per "When the screen is gone".

## Which eca extensions it carries

The eca level uses ext per aos-spec/base/ext: `X eca ext ls`, `X eca ext add <name>`, and `X eca ext rm <name>` list, add, and remove eca's own extensions. Each extension's spec states what else happens when it is added or removed.

- The eca level's own meta lists the extensions it carries from the start: by default, `S/eca/meta.json` (see "What to write in the source folder" in aos-spec/base/ext). Only listed extensions are carried. The agent level lists the agent's extensions (see "Which extensions the source carries" in aos-spec/agent).
- To carry eca from the start, put it in the top-level list; whether it is an eca depends on what it actually does (see "Which agent is an eca").
