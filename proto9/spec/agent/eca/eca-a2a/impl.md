This file is the implementation file of the eca-a2a extension: which CLIs have an inbox here, how a message is wrapped for Claude Code's inbox, how long delivery may take, and how the switch is turned off.

# eca-a2a: implementation

← [eca-a2a](readme.md)

Nothing in this file is required by the spec: another implementation may support other CLIs, wrap messages another way, or choose another number.

## Put into the screen first

- Only Claude Code has an inbox here; codex and pi have none, so for them the switch is in effect off.
- The inbox is the socket Claude Code names in `CLAUDE_CODE_MESSAGING_SOCKET` in the env of its `SessionStart` hook. The screen's hooks are given with `--settings X/eca/a2a/settings.json`: `SessionStart`, `UserPromptSubmit`, `Stop`, and `StopFailure`, each running `eca-a2a-hook X`, with `"crossSessionInbound": "accept"`.

## Each message names its sender

Each message is one JSON line on the socket, `{"type": "user", "message": {"role": "user", "content": …}}`. The content is wrapped as `<cross-session-message from="aos-<12 hex digits>" from-name="<sender>">`, the text, one line saying aos put it in for its agent, and the closing tag.

- The 12 hex digits are new for each message. When `UserPromptSubmit` sees them, the message counts as taken in.
- The sender drops `"`, `<`, `>`, `&`, and control characters. Past 1024 characters only its tail is kept, after `...`. An empty one is `aos-notify`.

## Delivered

T defaults to 30 seconds. `eca-llm --a2a-wait S` changes it.

## The eca-a2a switch

- `eca-llm` takes its own flags after the CLI's name and before the CLI's flags. `--no-a2a` turns it off; `--a2a` turns it on; the last one written counts.
- When the CLI's own flags carry `--settings`, it is off: eca-llm neither merges nor replaces that file.
- For an eca that does not carry eca-a2a, the agent puts `--a2a-unlisted` after the CLI's name when it calls eca-llm; `X agent llm` still prints the line as set.
- `X eca peek status` says which, on its `a2a:` line.
