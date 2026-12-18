This file is the "as-wca" branch of the wca spec: when an agent carries wca at level X, where wca's things are, what happens at stop, and which extensions it carries and relies on.

# wca: as-wca

← [wca](readme.md)

`ext`, the list, "What to write in the source folder", "Remove now: rm", and "The list is a record": see aos-spec/base/ext. Being stopped, "Callers still waiting at stop", "Messages unanswered at stop", and "What X's level can add and remove": see aos-spec/agent. compact: see aos-spec/agent/compact. llm-self: see aos-spec/agent/llm-self. goal and `goal_done`: see aos-spec/agent/goal. "Where the default notify hook lives": see aos-spec/agent/mail. webchat's cancelling, `ls`, `rm`, `send --new`: see aos-spec/webchat. The webchat adapter, "The adapter uses AOS_AGENT_SELF", "One wca, one conversation", "Switch when it does not match", "Old conversations are not kept", "Tools", "When the tool description is sent", and "How the page's text is read": see main. "Forced compacting" and "Forced cutting from the front": see the branch [long.md](long.md). Below, X is that agent's endpoint, S is its source, and W is the endpoint of the webchat proc it uses.

## Which agent is a wca

An agent carries wca at level X. Whether it is a wca is its own declaration: it is one if its list names wca, and not otherwise. Nobody checks whether its llm is a webchat adapter or whether it carries the llm-self extension; if not, wca's features may not work, and the agent bears that risk (see "What X's level can add and remove" in aos-spec/agent).

- To start it as a wca, put wca in the source folder's top-level list (see "What to write in the source folder" in aos-spec/base/ext), just as for agent.
- While running, `X ext add wca` and `X ext rm wca` are also allowed.
- If the llm is changed or llm-self is removed while running, it is still a wca and `X/wca/` stays; its features may stop working.
- Calling `X wca …` on an agent that has not declared wca returns a non-zero exit code, even if its llm is a webchat adapter.

## Where wca's things are

- Requests: only at X, with words starting with `wca`: `X wca session`, `X wca new`, `X wca ext`.
- `X/wca/`: the record of which conversation on W it uses; see "One wca, one conversation" in main.
- `X/wca` is X's wca aspect folder, with neither `X/wca/.exec` nor `X/wca/.sock`: call wca by its words on X (see "Two spellings of one call" in aos-spec/base/ext).

## When wca is stopped

When wca stops (the cases in "Callers still waiting at stop" in aos-spec/agent), do not wait for the page to finish the current model call. Kill the adapter; W presses stop on the page for it (webchat's cancelling).

- Keep the round per "Messages unanswered at stop" in aos-spec/agent and send it with the next message after starting again. That call switches conversations per "Switch when it does not match" in main (the page's conversation contains part of an answer).
- Do not delete the page conversation because wca stopped. Delete it only after a switch, per "Old conversations are not kept" in main.
- If wca is permanently removed, its conversation stays on W (`W webchat ls` shows who opened it); a person deletes it with `rm`. If another wca later starts at the same endpoint, its first model call opens a new conversation. Once that gets an answer, W deletes the old one per `send --new`.

## Which wca extensions it carries

The wca level uses ext per aos-spec/base/ext: `X wca ext ls`, `X wca ext add <name>`, `X wca ext rm <name>`. wca has no extensions of its own yet: `ls` prints nothing; `add` and `rm` recognize no names.

- The wca level's own meta lists what it carries from the start: by default, `S/wca/meta.json` (see "What to write in the source folder" in aos-spec/base/ext). The agent level lists the agent's extensions.
- wca relies on two agent extensions: llm-self (see "The adapter uses AOS_AGENT_SELF" in main and "Which agent is a wca") and compact (see "Forced compacting"). Without compact, rerun without compacting per "Forced compacting" and cut per "Forced cutting from the front"; give a one-line warning at start.
- If llm-self is removed while running (see "Remove now: rm" in aos-spec/base/ext), it is still a wca, and the adapter may stop working (see "Which agent is a wca"). If compact is removed, continue as without it.
- The goal extension works on wca unchanged: `goal set` and `goal clear` change the tool list without switching conversations (see "When the tool description is sent" in main). A reminder is a new message, sent as new per "One wca, one conversation" in main. When the model says it is done, it calls `goal_done` in the format agreed in "How the page's text is read" in main.
- Letters work as usual too. If the source folder registers the notify hook on `new_mail` (see "Where the default notify hook lives" in aos-spec/agent/mail), an incoming letter becomes a say message with from, sent into the same conversation per "One wca, one conversation" in main. To send letters, carry the letter-sending tool and use "Tools" in main.
