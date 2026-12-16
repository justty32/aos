This file is the main block of the wca spec: wca's llm is a webchat adapter, which uses `AOS_AGENT_SELF` to identify its agent and reads tool calls from the page's text.

# wca: main

← [wca](readme.md)

"stdin", "stdout", and "Exit code" of an llm: see aos-spec/llm; `"media"` and "Do not drop images silently": see the branch media of aos-spec/llm. exec: see aos-spec/base. "Only argv and stdin go with a request": see aos-spec/base/req. "llm", `llm set`, `AOS_AGENT_SELF`, `tools`, "Calling a tool", "agent status", `before_tool`, `tool`, one-shot `agent ask`: see aos-spec/agent. The llm kernel: see aos-spec/llm/kernel. llm-self: see aos-spec/agent/llm-self. aos-mcp: see aos-spec/agent/aos-mcp. `goal set`, `goal clear`: see aos-spec/agent/goal. The webchat proc, `send` (`--session`, `--new`, `--throwaway`, `--keep`, `--from`), the queue, and hooks: see aos-spec/webchat. Pasting everything and switching conversations: see [main-session.md](main-session.md). Below, X is the endpoint of a wca and W is the endpoint of the webchat proc it uses.

## webchat adapter

wca's llm (the one `X agent llm` prints) is a webchat adapter (webchat-llm). It is called per "stdin", "stdout", and "Exit code" in aos-spec/llm, passes this call to one conversation on W (webchat's `send`), and replies only when the page has finished answering.

- `X agent llm` prints the adapter's path, W's absolute path, and the arguments (`--model`, `--effort`, `-t`, `--keep`). To change W, the model, or the effort, use `X agent llm set` with the same adapter and different arguments (see "llm" in aos-spec/agent).
- The adapter is a program (the agent runs it with exec). It sends requests directly to W, not through the llm kernel. W manages the queue for sending to the page; to restrict who can use it, register hooks on W.
- The adapter accepts no images (the webchat interface is plain text). If any message in stdin's history carries `"media"`, send nothing per "Do not drop images silently" in aos-spec/llm and return exit code 5 (retrying will not help), not 6 (do not trigger forced compacting). A wca has no use for the image extension (see aos-spec/agent/image); without it, images are refused at the door.

### Model and effort

Set the model and effort on that line: `--model <name>`, `--effort <level>`. Use the values shown on the page (some sites show effort in Chinese). If omitted, the adapter does not pass them, leaving the page's own defaults.

Changes take effect at the next model call, which switches conversations per "Switch when it does not match". Always treat effort as something that cannot change within a conversation.

### Give a name when sending to W

The adapter always gives a name when sending to W: set `--from` to this wca's endpoint. This ensures that only this wca continues its current conversation on W and lets W clean up its old conversation.

## The adapter uses AOS_AGENT_SELF

The adapter learns which agent it works for from `AOS_AGENT_SELF` in env (provided by the llm-self extension). It uses this to find this wca's conversation (see "One wca, one conversation").

### Without AOS_AGENT_SELF

Without `AOS_AGENT_SELF` (no llm-self extension, the source's one-shot `agent ask`, or the adapter behind the llm kernel), the adapter does not know which agent it works for. Behind the llm kernel, env does not pass through; see "Only argv and stdin go with a request" in aos-spec/base/req.

- Always use the throwaway way (`send --throwaway`) and paste everything; do not continue any existing conversation.
- W deletes the conversation after the answer. Keep it only if the adapter has `--keep` (as with `send --throwaway --keep`).
- This is another usable approach, not wca's main one. An agent used this way usually does not declare wca. If it does, it still counts as a wca, but those features do not work for it.

## Tools

The page cannot call aos tools (it cannot use aos-mcp). The adapter turns stdin's tools into a description, pastes it to the page, and agrees on a fixed text format for tool calls. The format is up to the implementation; the page is not guaranteed to follow it.

### When the tool description is sent

Send the description when pasting everything. If the tool list changes later (`tools add`, `rm`, the goal extension's `goal set`, `goal clear`…), do not switch conversations. Put a new description before the next message sent and state that the earlier description no longer applies.

### How the page's text is read

- Two forms count as tool calls: a reply containing an `aos-calls` fence; or, without a fence, a reply ending with a line `aos-calls` (case-insensitive) followed by a readable JSON array whose names are all in the current list. Anything else is the full answer, with no warning. The rules below about unknown names and unreadable content apply to the fenced form.
- The description explains both forms and tells the page not to use them when merely mentioning, explaining, quoting, or giving an example.
- With no text in the fixed format, the whole text is the final answer.
- If the format is readable, return `{"text", "calls"}`, with call ids assigned by the adapter. Return names absent from the current list too; the adapter does not block them. The agent cannot find the tool and returns the error as that call's result without failing the round. Invalid arguments follow "Calling a tool" in aos-spec/agent. The model can see the error, fix it, and call again.
- If the text clearly attempts a tool call but its content is unreadable (for example broken JSON), treat the whole text as the final answer and leave a one-line warning after status's second line (see "agent status" in aos-spec/agent). The adapter does not ask again itself.

### After the call, follow agent

Then follow agent unchanged: check inputSchema, run `before_tool`, execute the tool, and fire the `tool` event (see "Calling a tool" in aos-spec/agent). At the next model call, the adapter sends the tool results as a new message in the same conversation (see "One wca, one conversation").
