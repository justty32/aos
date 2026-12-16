This file is the "hook" branch of the webchat interface: registration under webchat, `before_send`, blocking with exit code 5, and letting messages through when a hook cannot run.

# webchat: hook

← [webchat](readme.md)

Hook, event, register, remove, list, notify-only, blocking: see aos-spec/proc/hook. `send`, `--session`, `--new`, `--throwaway`, `--from`, the queue, wrong calls, send's exit codes: see main. Optional items: see the branch [optional.md](optional.md). Below, W is the endpoint of a webchat proc.

## Hooks are under W's webchat

Hooks are optional (see "Optional items"). They follow aos-spec/proc/hook under W's domain name `webchat`:

```
W webchat hook <event> add [-b|--blockable] [-t|--timeout S] [--] <target> [argv...]
W webchat hook <event> rm <name>
W webchat hook <event> ls
W webchat hook ls [-a]
```

Store registrations under `W/webchat/`; storage is up to the implementation. Keep them across restarts.

## before_send

The only event is `before_send`, fired once before queueing a message. Reject invalid calls with 2 immediately, without firing it.

- There is no emit.
- For registration on any other event, return a non-zero exit code. Explain in English on stdout and list existing events.

## before_send event JSON

```
{"webchat": W's endpoint, "from": given name (- if not given), "session": conversation id, "chars": number of characters in this message}
```

Include no message content.

`"session"` has a value only with `--session`. Otherwise (no flag, `--new`, or `--throwaway`), it is null: before queueing, the destination conversation is not yet known. A hook distinguishing callers reads `"from"`.

## Blocked by a hook

A `-b` hook blocks this `send`: return 5, with stdout identifying the hook and giving its reason. Do not send the message or count this toward sends since W started.

Ignore stdout from a `-b` hook returning 0.

## When W's hook cannot be called

Follow "A hook cannot be called" in aos-spec/proc/hook: let the message through; this is not a block. Write one English warning line to W's stderr, which goes into `W/log`.

## A hook only guards against mistakes

Names are self-reported (`--from`); a different name bypasses a name-based hook. This guards only against mistakes.
