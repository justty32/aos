This file is the "as-eca" branch of the eca spec: declaring eca at level X, its files, what it declares a call costs, stopping, and eca-level extensions.

# eca: as-eca

← [eca](readme.md)

`ext`, the list, "What to write in the source folder", and "The list is a record": see aos-spec/base/ext. Being stopped, "Callers still waiting at stop", "Messages unanswered at stop", "What X's level can add and remove", and "Which extensions the source carries": see aos-spec/agent. The CLI adapter, open, close, "Blocked while the screen is open", and "When the screen is gone": see main. Below, X is that agent's endpoint and S is its source.

## Which agent is an eca

An agent carries eca at level X by declaration: it is an eca if its list names eca, and not otherwise. The declaration decides whether `X eca …` is accepted; whether X really has the eca domain still follows its actual behavior (see "Objects have domains" in aos-spec/base). Nobody checks whether its llm (printed by `X agent llm`) is a CLI adapter. If not, eca features may fail; the agent bears that risk (see "What X's level can add and remove" in aos-spec/agent).

- To start as an eca, list eca in the source folder's top-level list (see "What to write in the source folder" in aos-spec/base/ext), just as for agent.
- While running, `X ext add eca` and `X ext rm eca` are also allowed.
- Removing eca with `X ext rm eca` changes only the declaration; it does not close an open screen. Return 0 and add an English stdout line saying the screen remains open and how to close it. After removal, `X eca close` fails like every `X eca …` call on an undeclared eca. The screen closes when the agent stops (see "When eca is stopped"), or after adding eca back with `X ext add eca` and calling `X eca close`.
- Changing the llm away from a CLI adapter with `llm set` does not remove eca or `X/eca/`; features may stop working.
- `X eca …` returns non-zero on an agent without the eca declaration, even if its llm is a CLI adapter.

## Where eca's things are

- Requests: only at X, with words starting with `eca`. There is no `X/eca/.sock`.
- `X/eca/.exec`: the bundled program run by `aos exec X eca …`. It handles `open -a` on the caller's side. Other eca words become unchanged requests to X, except `help`, which it answers itself; see "open -a" in main.
- `X/eca` is X's eca aspect folder, so `aos exec X/eca …` is the same call as `aos exec X eca …` (see "Two spellings of one call" in aos-spec/base/ext). After `X ext rm eca`, `X/eca/.exec` stays; it asks X first, and X refuses.
- `X/eca/usage.jsonl`: see the branch [ledger.md](ledger.md).
- `X/eca/steps/`: see the branch [events.md](events.md).
- `X/eca/guard/`: see the branch [guard.md](guard.md).

## What eca declares a call costs

X's declaration (`X/.decl/`, see "How a running object writes" in aos-spec/base/decl) gives a `"cost"` (see "One cost" in aos-spec/base/cost) to the calls that may start a CLI. The kind `slot` is how many slots of the eca kernel the call holds (see aos-spec/agent/eca/kernel). It is declared with or without `AOS_ECA_KERNEL`.

- `req eca open`: `{"slot": 1, "mem": null}`: the screen's CLI holds one slot while it runs; its memory is not said. Its `"exit"` gives 1 as `not opened: no screen for this llm, a model call running without it, or no slot free`.
- On an eca, `req agent say` and `req agent ask`: `{"slot": [0, 1], "sec": [0, <the llm time limit>]}`: a round may start the CLI, which then holds one slot, or be answered without it, within the llm time limit in seconds (see the branch [timeout.md](timeout.md)).

## When eca is stopped

When eca stops (the cases in "Callers still waiting at stop" in aos-spec/agent: `ctl stop`, or the kernel letting it stop itself before killing it), close any open screen as with close in main. Keep the conversation.

- Stop and close even while answering; close's refusal does not apply. Keep the round per "Messages unanswered at stop" in aos-spec/agent and send it with the next message after restart.
- Its CLIs end with it, so the slots of the eca kernel they hold come back by themselves; nothing is told to the eca kernel (see "How long a slot is held" in aos-spec/agent/eca/kernel).
- Do not automatically open the screen on restart; use open yourself.
- For rounds stopped by "Blocked while the screen is open", rerun automatically at restart if the screen is gone, per "When the screen is gone". If it remains (for example eca was killed by SIGKILL before closing it), wait until it is gone, then rerun per that rule.

## Which eca extensions it carries

The eca level uses ext per aos-spec/base/ext: `X eca ext ls`, `X eca ext add <name>`, and `X eca ext rm <name>` list, add, and remove its extensions. Each extension's spec states what else happens when it is added or removed.

- The eca level's meta lists extensions to carry from the start: by default `S/eca/meta.json` (see "What to write in the source folder" in aos-spec/base/ext). Carry only listed extensions, except claude on an eca on Claude Code (see "Claude Code ecas carry claude by default" in aos-spec/agent/eca/claude). The agent level lists agent extensions (see "Which extensions the source carries" in aos-spec/agent).
- To carry eca from the start, put it in the top-level list; eca is a declaration (see "Which agent is an eca").
