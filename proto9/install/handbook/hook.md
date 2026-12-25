Hook: an agent X runs a program when an event happens, with the event as JSON on stdin. You ask X's root; on yourself X is `$AOS_AGENT_SELF`. The program is a full path; to send a request, register `$AOS_HOME/bin/aos req ...`.

# what

## hook

A program X runs when an event happens. A notify hook only hears of it; a blocking hook, `-b`, runs first and can stop the action.
Spec: `spec/proc/hook/main.md#/What a hook is`

## events

Built in: `received`, `done`, `tool`, `llm`, `llm_failed`, `parked`, `status`, `cancelled`, `started`, three `before_`.
Spec: `spec/agent/hook.md#/Built-in events`
Spec: `spec/agent/tokens.md#/The llm event`
Spec: `spec/agent/park.md#/Park when the llm returns 3`

## emit

Firing an event of your own name, its content on stdin. It only notifies; `before_` names and built-in names cannot be emitted.
Spec: `spec/agent/hook.md#/emit`

## claude code hooks

The hooks above never see Claude Code's own tools or turns. For an eca running Claude Code (with its `claude` extension, carried by default), the source S gives Claude Code hooks of its own in `S/eca/claude/hooks.json`: the value of `"hooks"` in a Claude Code settings file, so event names on top. It is read at each CLI start and joined with eca's own. The programs get `AOS_AGENT_SELF`.

```
{
  "SessionStart": [{"matcher": "startup|clear|compact",
    "hooks": [{"type": "command", "command": "cat \"$HOME/notes.md\""}]}],
  "Stop": [{"hooks": [{"type": "command",
    "command": "grep -q '\"stop_hook_active\": *true' || echo '{\"decision\": \"block\", \"reason\": \"Update your notes.\"}'"}]}]
}
```

- `SessionStart`: stdout goes into the conversation. The matcher `resume` exists too: off screen, a round that continues a conversation is one.
- `Stop`: that JSON (or exit 2, the reason on stderr) makes it go on. Let go when stdin has `"stop_hook_active": true`, or it blocks again and again (Claude Code gives up after 8 in a row).

Mind: off screen, the round's answer is what it says after the block, not before; word the reason so it repeats the answer.
Mind: a file that is not JSON, or not event -> list, keeps the CLI from starting; no file is fine.
Spec: `spec/agent/eca/claude/hook.md#/The CLI's own tools are blocked with the CLI's hooks`
Claude Code's own: https://code.claude.com/docs/en/hooks

# req

## hook ls

- See each event and how many hooks it has:
  `aos req X agent hook ls`
- See every hook:
  `aos req X agent hook ls -a`
- See the hooks of one event:
  `aos req X agent hook done ls`

Spec: `spec/proc/hook/main.md#/List the events`

## hook add

- Run a program after each answered round:
  `aos req X agent hook done add <program>`
- Give it a name and arguments:
  `aos req X agent hook done add --name note -- <program> [argv...]`
- Check each tool call first, and stop it on a non-zero exit:
  `aos req X agent hook before_tool add -b <program>`
- Retry when a model call fails:
  `aos req X agent hook llm_failed add <program>`

Mind: `-b` only goes on events starting `before_`. `spec/proc/hook/main.md#/Blocking hooks`
Mind: a hook has no `AOS_AGENT_SELF`; take `"agent"` from the event JSON. `spec/agent/from.md#/No --from, no from`
Spec: `spec/proc/hook/main.md#/Register: add`
Spec: `spec/agent/hook.md#/llm_failed`

## hook rm

- Take the hook named note off `done`:
  `aos req X agent hook done rm note`
- Stop the `[mail]` lines:
  `aos req X agent hook new_mail rm mail_notify`

Spec: `spec/proc/hook/main.md#/Remove: rm`

## emit

- Fire an event of your own:
  `echo '{"build": "green"}' | aos req X agent emit build_done`

Spec: `spec/agent/hook.md#/emit`

## more

- Change a tool call's arguments in a before_tool hook:
  the part `spec/agent/hook-tool.md#/A before_tool -b hook can change arguments`
- Run something on every start:
  the part `spec/agent/hook.md#/started`
- Hooks a new agent gets from its source:
  the page `doc/handbook/source.md`

Spec: `spec/agent/hook.md`

# works

## hook

What happens when an event fires, in the order it happens:

1. X builds the event JSON, always with `"agent"`, X's root. `spec/agent/hook.md#/Hooks are registered under agent`
2. Blocking hooks run one after another; the first non-zero exit, crash or timeout stops the action, and its stdout is the reason. `spec/proc/hook/main.md#/Several blocking hooks on one event`
3. A hook that cannot be run at all lets the action pass. `spec/proc/hook/main.md#/A hook cannot be called`
4. A blocked tool call returns the reason to the model; a blocked model call stops the round. `spec/agent/hook.md#/When blocked`
5. Notify hooks are queued in event order and run one at a time; X does not wait for them. `spec/proc/hook/main-detail.md#/Notify-only hooks`

Ours, not the spec's: `spec/proc/hook/impl.md`
