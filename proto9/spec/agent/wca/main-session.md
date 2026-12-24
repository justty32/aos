This file is the main block of the wca spec for matching conversations: a wca uses one conversation on W, usually sends only new messages, and switches and pastes everything on a mismatch. Old conversations are not kept, unless the adapter has `--keep`.

# wca: main (matching the conversation)

← [wca](readme.md)

history (`rm`, `set`, `summarize`, append), `system set`, "ctl cancel", "llm", `llm set`, from, `"round"`, and "Carry on from the instance": see aos-spec/agent. The compact extension: see "Writing the summary" in aos-spec/agent/compact. `send` (`--session`, `--new`, `--throwaway`, `--keep`), send's exit codes, `rm`, `ls`, and keep-or-delete: see aos-spec/webchat. The webchat adapter and the tool description: see [main.md](main.md). Below, X is the endpoint of a wca and W is the endpoint of the webchat proc it uses.

## One wca, one conversation

A wca uses one conversation on W. Each model call usually sends only new messages: the part of history after the messages already sent and answered. These are this round's messages, stopped messages not yet answered, tool results, and appended user messages. The page remembers the earlier conversation.

- If a message carries from, the adapter writes it before that message.
- Record which conversation is in use under `X/wca/` in the instance; the storage format is up to the implementation. This falls under "Carry on from the instance" in aos-spec/agent: after stopping and starting again, continue the same conversation.
- This record determines which conversation to continue. The adapter always explicitly gives `--session` or `--new`; it never asks W which conversation it is currently using. W's current-conversation record only determines which conversation W deletes after a switch.

### wca session

`X wca session`: print the current conversation on one line: W's endpoint TAB conversation id. If there is none yet, print nothing and return exit code 0. `-j`: print one JSON line `{"webchat", "session"}`.

## Switch when it does not match

On each call, the adapter compares system and history with the record of what was sent to that conversation. If they do not match, explicitly open a new conversation (`send --new`), paste everything once, and continue the new conversation from then on.

- They match if every sent message remains unchanged at the front of history, every page answer is unchanged too, system has not changed, and neither have W, the model, or the effort. The adapter records how far it has sent and what came back, once before sending and once after the answer.
- Record content cut before sending (see "Forced cutting from the front" in the branch [long.md](long.md)) as if sent in full: cutting is not a mismatch.
- Do not compare the tool list. A change does not switch conversations; send a new description per "When the tool description is sent". The aos side decides whether a tool can be called; the page remembering an old list cannot make a removed tool callable.
- If there is no conversation yet (the first model call), follow this rule too: open one and paste everything.
- How to compare is up to the implementation. Errors may only favor switching: when unsure, switch.

### Four reasons to switch

There are only four reasons to switch. This rule upholds "takes effect from its next model call" in "llm" and history in aos-spec/agent, and "as if this round never happened" in "ctl cancel".

- Something the page will not change: `X agent llm set` changed W, the model, or the effort. A page conversation keeps its model once opened.
- Something the page remembers but aos no longer has: history `rm`, `set`, `summarize` (including the compact extension replacing the conversation), `agent clear` (the next round opens a new conversation, and pastes the new history), or an appended assistant message; `system set`; `ctl cancel` dropping a round; or a message sent without an answer received (webchat's exit code 7, the adapter killed, or the agent stopped).
- The conversation is no longer usable: if it is gone from the page (webchat's exit code 4), switch and paste everything immediately without failing this model call. Pasting everything still has only half the limit; if it exceeds that, return 6 per "Forced compacting" in the branch [long.md](long.md). If the conversation is full (webchat's exit code 6), compact first, then switch per "Forced compacting".
- A person requests it: `X wca new`.

## Paste everything

Put system, the tool description, and the entire history (including this round's messages) into one message, in that order, so the new conversation has all the context from the start. Layout and entry markers are up to the implementation.

## wca new

`X wca new`: switch to a new conversation at the next model call (pasting everything per "Switch when it does not match"). Exit code 0 means the request is recorded; it does not wait for the call. This is for people whose conversation has become confused or who want it to reread the earlier conversation.

## Old conversations are not kept

After a switch, delete the old conversation from the page. W does this: once `send --new` gets an answer, W deletes this wca's previous conversation. wca does not call `rm` itself.

With `--keep` on the adapter, the adapter passes it on with every `send --new`, so W keeps what it would delete (see aos-spec/webchat):

- The old conversation stays on the page as `kept`; `--session` still reaches it, and this wca does not go back to it. So does a new one that got no answer.
- Kept ones count toward W's limit on conversations opened under a name. At the limit, W refuses a new one (exit code 5) until a person takes some off with `rm` or `forget`.
- Adding or removing `--keep` with `llm set` is no reason to switch.

Without `--keep`:

- If the new conversation gets no answer, W deletes the new one and keeps the old one. The next model call switches again; delete the old one only after a successful switch.
- W retries deletions it cannot do immediately. Conversations W knows it cannot delete (keep-or-delete is rm-by-hand) stay on the page and appear in `W webchat ls`. This is W's responsibility; wca ignores them and writes no warning.

## Model calls that are not a round

If stdin has no `"round"` (the compact extension's summary-writing call), open a separate conversation using the throwaway way (`send --throwaway`) and paste everything. Do not touch this wca's conversation. W deletes the throwaway conversation after the answer; keep it only if the adapter has `--keep`.
