This file is the "as-eca" branch of the eca spec: when an agent carries eca at level X, where eca's things are, what happens at stop, and which extensions the eca level carries.

# eca: as-eca

← [eca](readme.md)

`ext`, the list, "What to write in the source folder", and "The list is a record": see aos-spec/base/ext. Being stopped, "Callers still waiting at stop", "Messages unanswered at stop", "What X's level can add and remove", and "Which extensions the source carries": see aos-spec/agent. The CLI adapter, open, close, "Blocked while the screen is open", and "When the screen is gone": see main. Below, X is that agent's endpoint and S is its source.

## Which agent is an eca

An agent carries eca at level X. Whether it is an eca is its own declaration: it is one if its list names eca, and not otherwise. Nobody checks whether its llm (the one `X agent llm` prints) is a CLI adapter; if it is not, eca's features may not work, and the agent bears that risk (see "What X's level can add and remove" in aos-spec/agent).

- To start it as an eca, put eca in the source folder's top-level list (see "What to write in the source folder" in aos-spec/base/ext), just as for agent.
- While running, `X ext add eca` and `X ext rm eca` are also allowed.
- `X ext rm eca` while the screen is open does not close the screen: removing only changes the declaration. It returns exit code 0, and stdout carries one more line in English saying that the screen is still open and how to close it. After that `X eca close` returns a non-zero exit code, as every `X eca …` does on an agent that has not declared eca; the screen closes when the agent stops (see "When eca is stopped"), or after `X ext add eca` and then `X eca close`.
- If `llm set` changes it to something that is not a CLI adapter while running, it is still an eca and `X/eca/` stays; its features may stop working.
- Calling `X eca …` on an agent that has not declared eca returns a non-zero exit code, even if its llm is a CLI adapter.

## Where eca's things are

- Requests: only at X, with words starting with `eca`.
- `X/eca/.exec`: the bundled program that `aos exec X eca …` runs. It does `open -a` on the caller's side and passes eca's other words on unchanged as requests to X, except `help`, which it answers itself; see "open -a" in main.
- `X/eca/usage.jsonl`: see the branch [ledger.md](ledger.md).
- `X/eca/steps/`: see the branch [events.md](events.md).

## When eca is stopped

When eca is stopped (the cases in "Callers still waiting at stop" in aos-spec/agent: `ctl stop`, or the kernel letting it stop itself before killing it), close any open screen as with close in main, and keep the conversation.

- Stop and close even while answering; close's refusal does not apply. That round follows "Messages unanswered at stop" in aos-spec/agent: keep it and send it with the next message after starting again.
- Starting again does not automatically open the screen; use open yourself.
- For rounds stopped by "Blocked while the screen is open": if the screen is gone at restart, rerun them automatically per "When the screen is gone". If it is still there (it was not closed at stop, for example because eca was killed by SIGKILL), wait until it is gone, then rerun them per "When the screen is gone".

## Which eca extensions it carries

The eca level uses ext per aos-spec/base/ext: `X eca ext ls`, `X eca ext add <name>`, and `X eca ext rm <name>` list, add, and remove eca's own extensions. Each extension's spec states what else happens when it is added or removed.

- The eca level's own meta lists the extensions it carries from the start: by default, `S/eca/meta.json` (see "What to write in the source folder" in aos-spec/base/ext). Only listed extensions are carried. The agent level lists the agent's extensions (see "Which extensions the source carries" in aos-spec/agent).
- To carry eca from the start, put it in the top-level list; whether it is an eca is its own declaration (see "Which agent is an eca").
