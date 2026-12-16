This file is the implementation file of the claude extension: which flags, settings, env, and hook events of Claude Code the standard adapter uses for each rule; each section's heading is that rule's heading.

# claude: implementation

← [claude](readme.md)

Nothing in this file is required by the spec: it says how the standard adapter (eca-llm) gets Claude Code to do what the rules ask. Another adapter, or another version of the CLI, may do it differently.

## The user's own settings are left alone

- The user's config folder: the one env `CLAUDE_CONFIG_DIR` names, or `~/.claude` when unset. The login data is in it too; the adapter neither reads nor copies it.
- How the adapter hands over settings: `--settings <a file in the instance>`. For the same key it overrides the user's and the project's settings files; list-type keys (for example hooks) are merged.
- "Carry their own settings file" means the llm line has `--settings`.

## system is appended

- How: `--append-system-prompt`.
- Claude Code records the first system prompt on the conversation and reuses it. When the adapter sees that system differs from what it handed over last time, it tells the CLI to read it again for that start (`--system-prompt-snapshot off`).

## Auto memory is off by default

How: `"autoMemoryEnabled": false` in the settings the adapter hands over.

## The memory item

How: `"autoMemoryEnabled": true` in the settings the adapter hands over, and `"autoMemoryDirectory"` set to the absolute path of `X/eca/claude/memory`. Create the folder first if it is missing.

## Skills come from the source

How they are handed over is up to the implementation. Example: the adapter writes a plugin folder under `X/eca/claude/` for this start only and hands it over with `--plugin-dir`; skills handed over this way carry the plugin's name in front of their own.

## The CLI's own tools are blocked with the CLI's hooks

- How they are handed over: written into `"hooks"` in the settings the adapter hands over.
- How to block and how to change arguments follow Claude Code's hooks: the event before a tool call is `PreToolUse`.
- `claude -p` ends without waiting for hooks that are still running: at the end of a round off screen, a slow hook may be cut off.

## Three CLI events become aos events

The matching Claude Code hook events: `eca_session` is `SessionStart`; `eca_stop` is `Stop` and `StopFailure`; `eca_compacted` is `PostCompact`.

## The compact item

- How to ask the CLI to compact: start the CLI once off screen on the same conversation and hand it `/compact <instructions>`.
- The summary comes from the CLI's `PostCompact` hook.

## The conversation's content is on the CLI's side

- Where the transcript is: `projects/<project>/<the conversation's id>.jsonl` under the config folder; by default `<project>` comes from cwd.
- The adapter can keep all of one agent's transcripts under the same `<project>`, whatever the cwd (env `CLAUDE_CODE_PROJECT_DIR_NAME`); whether it does is up to the implementation.
- How long old transcripts are kept is the user's setting `cleanupPeriodDays`.

## A new conversation when it cannot be continued

Continuing a conversation after only the signed-in account changed: `--allow-account-switch`.

## The inbox is only for eca-a2a

How: `"crossSessionInbound"` in the settings the adapter hands over, `"accept"` to accept and `"refuse"` to refuse.

## Subagents and agent teams are not agents

Agent-team teammates can each open a tmux pane on a separate tmux server, which eca does not reach when it closes the screen. When the adapter starts the CLI, it sets teammates to run in the same process (`"teammateMode": "in-process"`).

## Timing still uses aos timer

How it is turned off: `CLAUDE_CODE_DISABLE_CRON=1` in the env of a round off screen.
