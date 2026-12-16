This file is the branch "hook" of the webchat interface: hooks are registered under W's webchat domain name, the only event is `before_send`, a block gives exit code 5, and a hook that cannot be called lets the message through.

# webchat: hook

← [webchat](readme.md)

Hook, event, register, remove, list, notify-only, blocking: see aos-spec/base/hook. `send`, `--session`, `--new`, `--throwaway`, `--from`, the queue, wrong calls, send's exit codes: see main. Optional items: see the branch [optional.md](optional.md). Below, W is the endpoint of a webchat proc.

## Hooks are under W's webchat

Hooks are optional (see "Optional items"). They follow aos-spec/base/hook and are registered under W's domain name `webchat`:

```
W webchat hook <event> add [-b|--blockable] [-t|--timeout S] <target>
W webchat hook <event> rm <name>
W webchat hook <event> ls
W webchat hook ls [-a]
```

Registered hooks are stored under `W/webchat/`; how is implementation. When W stops and starts again, they stay registered.

## before_send

There is one event: `before_send`, fired once before a message enters the queue. A wrong call (exit code 2) gets 2 right away; the event is not fired.

- There is no emit.
- Registering on any event other than `before_send`: non-zero exit code, and stdout explains in English and lists the existing events.

## before_send event JSON

```
{"webchat": W's endpoint, "from": given name (- if not given), "session": conversation id, "chars": number of characters in this message}
```

The content of the message is not in it.

`"session"` has a value only when `--session` was written. In every other case (no flag, `--new`, `--throwaway`) it is null: the event fires before the message enters the queue, when it is not yet known which conversation the message will go to at its turn. A hook that tells callers apart reads `"from"`.

## Blocked by a hook

What a `-b` hook blocks is this `send`: exit code 5, and stdout says which hook blocked it, followed by its reason. The message is not sent, and this `send` does not count toward the limit on sends since W started.

On exit code 0, the stdout of a `-b` hook is not read.

## When W's hook cannot be called

Follow "A hook cannot be called" in aos-spec/base/hook: let the message through; it is not a block. W prints one line of warning in English to its own stderr, which goes into `W/log`.

## A hook only guards against mistakes

The name is self-given (`--from`): a different name gets past a hook that looks at names. This only guards against mistakes.
