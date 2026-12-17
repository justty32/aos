Hook: an agent X runs a program when an event happens, with the event as JSON on stdin. You ask X's root; on yourself X is `$AOS_AGENT_SELF`. The program is a full path; to send a request, register `$AOS_HOME/bin/aos req ...`.

# what

## hook

A program X runs when an event happens. A notify hook only hears of it; a blocking hook, `-b`, runs first and can stop the action.
Spec: `iface/proc/hook/main.md#/What a hook is`

## events

Built in: `received`, `done`, `tool`, `llm`, `llm_failed`, `parked`, `status`, `cancelled`, `started`, three `before_`.
Spec: `iface/agent/hook.md#/Built-in events`
Spec: `iface/agent/tokens.md#/The llm event`
Spec: `iface/agent/park.md#/Park when the llm returns 3`

## emit

Firing an event of your own name, its content on stdin. It only notifies; `before_` names and built-in names cannot be emitted.
Spec: `iface/agent/hook.md#/emit`

# req

## hook ls

- See each event and how many hooks it has:
  `aos req X agent hook ls`
- See every hook:
  `aos req X agent hook ls -a`
- See the hooks of one event:
  `aos req X agent hook done ls`

Spec: `iface/proc/hook/main.md#/List the events`

## hook add

- Run a program after each answered round:
  `aos req X agent hook done add <program>`
- Give it a name and arguments:
  `aos req X agent hook done add --name note -- <program> [argv...]`
- Check each tool call first, and stop it on a non-zero exit:
  `aos req X agent hook before_tool add -b <program>`
- Retry when a model call fails:
  `aos req X agent hook llm_failed add <program>`

Mind: `-b` only goes on events starting `before_`. `iface/proc/hook/main.md#/Blocking hooks`
Mind: a hook has no `AOS_AGENT_SELF`; take `"agent"` from the event JSON. `iface/agent/from.md#/No --from, no from`
Spec: `iface/proc/hook/main.md#/Register: add`
Spec: `iface/agent/hook.md#/llm_failed`

## hook rm

- Take the hook named note off `done`:
  `aos req X agent hook done rm note`
- Stop the `[mail]` lines:
  `aos req X agent hook new_mail rm mail_notify`

Spec: `iface/proc/hook/main.md#/Remove: rm`

## emit

- Fire an event of your own:
  `echo '{"build": "green"}' | aos req X agent emit build_done`

Spec: `iface/agent/hook.md#/emit`

## more

- Change a tool call's arguments in a before_tool hook:
  the part `iface/agent/hook-tool.md#/A before_tool -b hook can change arguments`
- Run something on every start:
  the part `iface/agent/hook.md#/started`
- Hooks a new agent gets from its source:
  the page `doc/handbook/source.md`

Spec: `iface/agent/hook.md`

# works

## hook

What happens when an event fires, in the order it happens:

1. X builds the event JSON, always with `"agent"`, X's root. `iface/agent/hook.md#/Hooks are registered under agent`
2. Blocking hooks run one after another; the first non-zero exit, crash or timeout stops the action, and its stdout is the reason. `iface/proc/hook/main.md#/Several blocking hooks on one event`
3. A hook that cannot be run at all lets the action pass. `iface/proc/hook/main.md#/A hook cannot be called`
4. A blocked tool call returns the reason to the model; a blocked model call stops the round. `iface/agent/hook.md#/When blocked`
5. Notify hooks are queued in event order and run one at a time; X does not wait for them. `iface/proc/hook/main-detail.md#/Notify-only hooks`

Ours, not the spec's: `iface/proc/hook/impl.md`
