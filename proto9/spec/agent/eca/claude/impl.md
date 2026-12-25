This file records how the standard claude adapter uses Claude Code flags, settings, env, and hooks; each section uses the corresponding rule's heading.

# claude: implementation

← [claude](readme.md)

Nothing here is required by the spec. This file describes how the standard adapter (eca-llm) implements the rules in Claude Code. Other adapters or CLI versions may differ.

## Claude Code ecas carry claude by default

- An eca on Claude Code: its llm line, with its `$AOS_…` words replaced (as set when they cannot be replaced now), is `eca-llm claude`.
- Taken off: `"claude"` is in `"ext-deleted"` of `X/eca/meta.json`.
- The agent works this out when it calls eca-llm and tells it with flags of eca-llm's own that the agent puts after the CLI's name: `--claude-carried` (it carries claude) and `--cli-compact` (this call runs `/compact`; only from `X agent compact`). eca-llm reads no list to decide; without the flags it is a plain eca. Only the agent gives them: ones written into the llm line by hand are dropped. eca-llm run without `AOS_AGENT_SELF` ignores `--claude-carried`; given `--cli-compact` then, it returns exit code 1 and starts no CLI. They are not in eca-llm's usage line, like `--a2a-unlisted`.

## The user's own settings are left alone

- Use the config folder named by `CLAUDE_CONFIG_DIR` in env, or `~/.claude` if unset. It also holds login data, which the adapter neither reads nor copies.
- Pass settings with `--settings <a file in the instance>`. These override matching keys in user and project settings; list keys (for example hooks) are merged.
- "Carry their own settings file" means the llm line has `--settings`. That stays as it is without the flag below.
- `--merge-settings F` (eca-llm's flag) is the merge: F is read at each start and laid under the settings aos writes, in every settings file of a start (off screen, the screen's, the guard's alone). Objects merge key by key; lists are joined, aos's first, so both sides' hooks run; for any other value aos's stays, and one warning line in X/log names the keys. When aos has no settings for a start (no claude carried and no guard), F itself is passed.
- The CLI is not started when F cannot be read, is no JSON object or is nested more than 100 deep; `disableAllHooks` is true; its `env` sets a name `--env` refuses (aos-spec/agent/eca/impl/line); a key aos knows has a wrong type (below); or the guard's mode is `block` and it has any `env`. `open` checks this before anything is changed or written.
- One known key of a wrong type makes Claude Code drop the whole `--settings` file without a word, aos's hooks too. So in every mode these are checked (table `KNOWN` in `ecaclaudemerge.py`), and the refusal names the dotted key and what is wanted: `model` (a non-empty string); `language`, `outputStyle` (strings); `includeCoAuthoredBy`, `autoMemoryEnabled`, `alwaysThinkingEnabled` (true or false); `cleanupPeriodDays` (a whole number, 1 or more, at most 2^53 - 1); `env` (string values); `permissions` (an object; `allow`, `deny`, `ask`, `additionalDirectories` lists of strings; `defaultMode` a string); `hooks` (event -> list of groups; a group's `matcher` a string if there, its `hooks` a list of objects; a `command` hook a non-empty `command` and, if there, a `timeout` over 0, at most 2^53 - 1).
- Any other top-level key, `permissions` name, hook type or key of a hook, and a `defaultMode` other than `default`, `acceptEdits`, `plan`, `bypassPermissions`, `dontAsk`, cannot be checked: in `block` the CLI is not started and they are named; in `log` and `off` the file is taken and one warning line in X/log names them.
- A changed F restarts a CLI that stays.

## system is appended

- Use `--append-system-prompt`.
- Claude Code records the system prompt at the conversation's first request and sends that record on every later request and resume, whatever text a later start passes, until the conversation is compacted. A start with `--system-prompt-snapshot off` renders it fresh and records nothing.
- So the adapter keeps what the conversation recorded. While system differs from it, every start passes `--system-prompt-snapshot off`. When the adapter does not know what was recorded (the conversation began before it kept that, or a person switched to it in the screen), that counts as different. After a compaction, the next start's system is taken as the recorded one.

## Auto memory is off by default

Set `"autoMemoryEnabled": false` in the supplied settings.

## The memory item

Set `"autoMemoryEnabled": true` and `"autoMemoryDirectory"` to the absolute path of `X/eca/claude/memory` in the supplied settings. Create the folder first if missing.

## Skills come from the source

How to supply skills is up to the implementation. For example, write a plugin folder under `X/eca/claude/` for this start only and pass it with `--plugin-dir`. Such skills have the plugin name prefixed to their own names.

## The CLI's own tools are blocked with the CLI's hooks

- Put hooks in `"hooks"` in the supplied settings.
- Blocking and argument changes follow Claude Code's hooks. The event before a tool call is `PreToolUse`.
- `claude -p` exits without waiting for running hooks. A slow hook may be cut off at the end of a round off screen.

## Three CLI events become aos events

Map Claude Code hooks as follows: `SessionStart` to `eca_session`, `Stop` and `StopFailure` to `eca_stop`, and `PostCompact` to `eca_compacted`.

## The compact item

- Start the CLI once off screen in the same conversation and pass `/compact <instructions>`.
- Get the summary from its `PostCompact` hook.
- Taken off: `"compact"` is in `"ext-deleted"` of `X/eca/claude/meta.json`. An `"ext"` there that lists it counts as on.
- Whether the CLI compacts is told to eca-llm with `--cli-compact` (see "Claude Code ecas carry claude by default" above).

## The conversation's content is on the CLI's side

- The transcript is `projects/<project>/<the conversation's id>.jsonl` under the config folder. By default, `<project>` comes from cwd.
- The adapter may use `CLAUDE_CODE_PROJECT_DIR_NAME` in env to keep all an agent's transcripts under one `<project>`, regardless of cwd. This is up to the implementation.
- The user's `cleanupPeriodDays` setting controls transcript retention.

## A new conversation when it cannot be continued

Use `--allow-account-switch` to continue after only the signed-in account changes.

## The inbox is only for eca-a2a

Set `"crossSessionInbound"` in the supplied settings to `"accept"` or `"refuse"`.

## Subagents and agent teams are not agents

Agent-team teammates may open tmux panes on separate tmux servers that eca cannot close with the screen. At CLI start, set `"teammateMode": "in-process"` to keep teammates in the same process.

## Timing still uses aos timer

Set `CLAUDE_CODE_DISABLE_CRON=1` in env for a round off screen.
