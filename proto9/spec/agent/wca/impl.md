This file is the implementation file of the wca spec: how our adapter lays out what it pastes, how it describes tools and reads calls, the reminder after new messages, and the English lines it writes.

# wca: implementation

← [wca](readme.md)

Nothing in this file is required by the spec: another implementation may lay out the page's text, describe tools, and word its lines in other ways.

The adapter is `$AOS_HOME/bin/aos-webchat-llm`; the text side is `wcllmtext.py` in `$AOS_HOME/lib/agent/wca/`. Counts are in UTF-16 units, as W counts.

## Paste everything

A whole paste is these parts in order, separated by a blank line:

```
[aos]

[system]
<the system text>

[tools]
<the tool description, see "Tools">

<one block per history entry>

---
Above is a conversation. Reply to the last message above, as the assistant. Write the reply text only, without any [tag] lines.
```

- `[system]` is left out when the system text is empty; `[tools]` when there are no tools. With tools, the last line goes on: `To call an aos tool, end your reply with one ```aos-calls block, as agreed above.`
- Each entry starts with one line: `[user]`, `[user from <name>]`, `[assistant]`, or `[tool result <id> <name>]`. Its text follows.
- An assistant entry that called tools ends with `(called tools: <JSON list of {"name", "args"}>)`.
- Whoever writes a system text for a wca: it lands under `[system]`, before the tool description.

## Tools

The `[tools]` part says that aos runs the tools, that they are not in the page's own tool list, and how to call them. Then the list, in a ```` ```text ```` fence, one line per tool: `- <name>: <description>`, followed by ` args: <inputSchema as JSON>` when the tool has an inputSchema.

A call is a JSON list in the `aos-calls` fence:

```
[{"name": "<tool name>", "args": {"<arg>": "<value>"}}]
```

The form without a fence also counts; which replies are calls is in "How the page's text is read" in main.

- Calls are numbered `w1`, `w2`, …. A one-off ask with no conversation (no `AOS_AGENT_SELF`) starts at `w1` each time.
- A wca's numbers go on: each reply's first call is one past the last number recorded under `X/wca/`.

### When the tool description is sent

When a conversation goes on, what is sent is, in order:

```
<a new tool description, only when the list changed>

<one block per new history entry>

---
Reply to the last message above, as the assistant, going on from this conversation.
The aos tools are still there (<names>). To call an aos tool, end your reply with one ```aos-calls block, as agreed above.
```

- The last line is there only when the agent carries tools. The names are cut at 300 characters.
- A changed list starts with `The tools have changed: this list replaces any list given before.`; an emptied one says there are no tools now.

## Forced compacting

The instruction given to `compact -k 0`:

```
This summary is all a new conversation will see of the entries above, so write it in full, even though the system text asks for short replies: keep every fact, the exact words of short replies, and the latest messages in most detail, since the next message may refer to them.
```

The warning after status's second line says which of the three happened (see "agent status" in aos-spec/agent):

```
wca: a turn was over the page limit and was compacted (forced)
wca: a turn was over the page limit and forced compacting failed: <reason>
wca: a turn was over the page limit and there was nothing to compact
```

`<reason>` is the reply of `X agent compact` on one line, cut at 300 characters like any reason in the status lines. A compact refused because one was running already, and a compact that timed out before the model call, fall under the second text. `ctl retry` follows in all three. When the agent is stopping, no warning is written.

## Forced cutting from the front

The lines inserted at a cut:

```
[aos: <k> earlier messages cut to fit the page limit]
[aos: the middle of this message was cut to fit the page limit]
```

The first goes where the whole messages were cut, after a kept summary. The second goes between the kept beginning and end of the newest message.
