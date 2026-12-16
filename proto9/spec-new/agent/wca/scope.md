This file is the "what it leaves alone and does not have" branch of the wca spec: actions by people, site tools, and platform changes are left alone; usage, a screen, answer recovery, and aos-mcp are unavailable.

# wca: what it leaves alone and does not have

← [wca](readme.md)

status, history, events, `before_tool`, `tool`, and "tokens": see aos-spec/agent. "No automatic compacting": see aos-spec/agent/compact. aos-mcp: see aos-spec/agent/aos-mcp. open, close, watch, peek: see aos-spec/agent/eca. `send --session`: see the webchat interface (`proto9/iface/webchat`). `wca new`, "Switch when it does not match", and "Tools": see main. "Forced compacting": see the branch [long.md](long.md). Below, W is the endpoint of the webchat proc wca uses.

## What wca leaves alone

These three are left alone:

- A person typing in the conversation, regenerating answers, or editing earlier messages: these are not rounds. status, history, and events do not reflect them, and wca does not check. To start over, use `X wca new`. The same applies to messages others send into this conversation with `send --session`: wca does not know or check.
- The site's own tools (web search, deep research, canvas, memory…): they do not go through the agent, arguments are not checked, and `before_tool` and `tool` do not fire.
- The platform changing the conversation itself (shortening or summarizing it): history does not change with it. If the entire conversation disappears, switch per "Switch when it does not match" in main.

## What wca does not have

- Usage: the page gives no token counts, and the adapter's reply carries no usage. `X agent tokens` prints unknown per "tokens" in aos-spec/agent. Automatic compacting based on usage (see "No automatic compacting" in aos-spec/agent/compact) therefore never triggers. Compacting instead depends on W's character count (see "Forced compacting").
- A screen: no eca open, close, watch, or peek. To look, open the conversation in a browser yourself.
- Recovery of an answer sent but never received: do not recover it; switch per "Switch when it does not match" in main.
- The aos-mcp extension: wca cannot use it (see "Tools" in main).
