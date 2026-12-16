This file covers the branch "The llm time limit" of the agent spec: limiting each model call, setting the limit, killing on timeout, and adding a reminder when sent again; details are at the end.

# agent: the llm time limit

← [agent](readme.md)

Calling the llm, failed llm call, no automatic retry, ask, chat, `ctl retry`, `ctl cancel`, "Carry on from the instance", "Stopped rounds and answers are saved too": see main. `llm_failed`, `before_llm`: see the branch [hook.md](hook.md). `"round"`: see the branch [park.md](park.md). File lookup for `S/agent/`: see the branch [source.md](source.md). Below, X is an agent's endpoint and S is its source.

## llm timeout

The limit on one model call (calling the llm in main) is 300 seconds by default.

- `X agent llm timeout`: print the current limit in seconds and whether it is set or the default.
- `X agent llm timeout <seconds>`: set the limit (a number greater than 0). `X agent llm timeout default`: return to the default. Invalid input returns a non-zero exit code and prints usage on stdout.
- A set value follows "Carry on from the instance" in main: it remains after a restart.

## Where the limit comes from

- The source folder can provide a value in `S/agent/llm-timeout`: one line containing seconds, found per the branch [source.md](source.md). Ignore an unreadable value and put a one-line warning in status.
- Other specs can give their agents a different default.
- A set value (`X agent llm timeout <seconds>` or one from the source) takes priority over the default. If both exist, `X agent llm timeout` wins: the source gives the value at start, and the command overrides it.

## When the limit is hit

If the llm has not replied by the limit, kill it and every process it started. Treat this as a failed llm call in main. The round stops, the messages stay and are sent with the next message, and there is no automatic retry.

- Write one line in `X/log` saying so (for an example, see details).
- `exit` of `llm_failed` is 124, and the event JSON also has `"timeout"`: the limit in seconds at that time. Include it only when killed by the limit; the llm returning 124 itself is not a timeout.
- ask and chat follow failed llm call in main: ask ends immediately with exit code 3 and the reason `llm failed: timed out after <seconds> s …`.

## Reminder when sent again

When messages stopped this way are sent to the llm again (with the next message or by `ctl retry`), put one line of English reminder before the round's first message (text in details). The killed call may have done part of the work (for example a CLI already changed files), and receiving the same messages makes the llm start over.

- Add it only to the copy being sent: the `"round"` item and the corresponding history entry in stdin. Do not change history itself: the reminder is not anyone's message.
- Add it only to rounds cut off by the limit, not rounds stopped for other reasons (the llm returning non-zero, a block by `before_llm`, the agent being stopped).
- Stop adding it once the round is answered or cancelled by `ctl cancel`. If the round is sent again and fails again, add it next time too: the work done before the kill is still unchecked.
- Save this reminder state with the stopped rounds so it survives a restart.

## Others asking the model use the same limit

When an agent's extension asks the model on its behalf (for example compact asking for a summary), the same limit applies. On timeout, kill the call, write the log line, and send `llm_failed` with `"timeout"`. This call is not a round and has nothing to send again, so add no reminder. Whether it counts as a failure follows that extension's spec.

## Details

### When the limit is hit

An example line in `X/log`:

```
llm timed out after 300 s (round m3 m4): killed
```

### Reminder when sent again

The text (N is the limit at the time of the kill):

```
(the last try at this was cut off after N s; check what is already done before doing it again)
```
