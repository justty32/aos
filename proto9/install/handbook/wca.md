Wca: an agent whose model is one conversation on a web chat page, reached through a webchat W. Everything on the agent page works on it too; this page is the page side. X is the wca's root.

# what

## wca

An agent whose llm sends each call as one message to its own conversation on W and waits for the page's answer. Its conversation, mail, timer, hooks and tools stay on the aos side.
Spec: `spec/agent/wca/readme.md`

## conversation

One wca keeps one conversation on the page and sends only what is new. When that no longer matches, it opens a new one and pastes everything.
Spec: `spec/agent/wca/main-session.md#/One wca, one conversation`
Spec: `spec/agent/wca/main-session.md#/Switch when it does not match`

## tools

The page cannot call aos tools. The adapter pastes a description of them and reads calls back from the page's text.
Spec: `spec/agent/wca/main.md#/Tools`

## too long

When the text no longer fits, the wca compacts once and runs the round again; if it still does not fit, it cuts the oldest messages.
Spec: `spec/agent/wca/long.md#/Forced compacting`

## does not have

No token counts, no screen, no images, no aos-mcp. To look at the conversation, open the page in a browser.
Spec: `spec/agent/wca/scope.md#/What wca does not have`
Spec, no images: `spec/agent/wca/main.md#/webchat adapter`

## left alone

What a person types on the page, the site's own tools, and the site shortening the conversation are not seen by the agent.
Spec: `spec/agent/wca/scope.md#/What wca leaves alone`

# req

## session

- See which W and conversation X talks in:
  `aos req X wca session`
- Get it as JSON:
  `aos req X wca session -j`

Mind: it prints nothing before the first model call.
Spec: `spec/agent/wca/main-session.md#/wca session`

## new

- Start a new conversation from the next model call:
  `aos req X wca new`

Spec: `spec/agent/wca/main-session.md#/wca new`

## ext add wca

- Make a running agent a wca:
  `aos req X ext add wca`
- Have it talk through webchat W, a full path:
  `aos req X agent llm set "$AOS_HOME/bin/aos-webchat-llm" W`
- Pick the model the page shows:
  `aos req X agent llm set "$AOS_HOME/bin/aos-webchat-llm" W --model <name>`
- Leave old conversations on the page (W's limit counts them; take them off by hand):
  `aos req X agent llm set "$AOS_HOME/bin/aos-webchat-llm" W --keep`

Mind: it also needs the llm-self extension to find its conversation. `spec/agent/wca/main.md#/The adapter uses AOS_AGENT_SELF`
Spec: `spec/agent/wca/as-wca.md#/Which agent is a wca`
Spec: `spec/agent/wca/main.md#/webchat adapter`

# works

## round

How a round goes through the page, in the order it happens:

1. The agent calls its llm, the webchat adapter, which sends to W itself. `spec/agent/wca/main.md#/webchat adapter`
2. The adapter checks that what was sent before still matches history and system. `spec/agent/wca/main-session.md#/Switch when it does not match`
3. If it matches, only the new messages go; else a new conversation gets everything pasted. `spec/agent/wca/main-session.md#/Paste everything`
4. The adapter names this wca when sending, so only it goes on with that conversation. `spec/agent/wca/main.md#/Give a name when sending to W`
5. The page's text is read for tool calls; anything else is the answer. `spec/agent/wca/main.md#/How the page's text is read`
6. After a switch, W deletes the old conversation, unless the llm line has `--keep`. `spec/agent/wca/main-session.md#/Old conversations are not kept`

Ours, not the spec's: `spec/agent/wca/impl.md`

## too long

What happens when the text does not fit:

1. The adapter sends nothing and exits 6, and the round stops. `spec/agent/wca/long.md#/Forced compacting`
2. The wca compacts if it carries compact, then retries the round in a new conversation. `spec/agent/wca/long.md#/Forced compacting`
3. If it still does not fit, the oldest messages are cut from what is sent. `spec/agent/wca/long.md#/Forced cutting from the front`
4. Both leave a line in the log and a warning in status. `spec/agent/wca/long.md#/Tell people about compacting and cutting`
