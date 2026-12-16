This file covers the branch "Parking and rerunning" of the agent spec: which messages an llm call answers, parking a round when the llm returns 3, and rerunning, cancelling, and keeping parked rounds across restarts.

# agent: parking and rerunning

← [agent](readme.md)

"Exit code" and "stdin may carry other keys" of llm: see aos-spec/llm. Round, ask, chat, exit code 3, `ctl cancel`, `ctl retry`, failed llm call, "Stopped rounds and answers are saved too": see main. Built-in events: see the branch [hook.md](hook.md). Below, X is an agent's endpoint.

## round in the llm call

The llm call's stdin has one extra field, `"round": [{"id": "m42", "text": "…"}, …]`, identifying the messages this round answers (there may be several). An llm that does not need it ignores it.

## ids when answered

When a round is answered, its last assistant message in history also has `"ids": [id of a message this round answered, ...]`. This keeps answers matched to messages when several parked rounds finish out of order. An llm that does not need it ignores it.

## Park when the llm returns 3

llm exit code 3 (see "Exit code" in aos-spec/llm: accepted, no answer yet) parks this round.

- The agent returns to idle; the round's messages stay in history, and `listen` keeps waiting.
- Send no `llm_failed`; send the built-in event `parked` instead: `{"agent", "ids": [id of a message in this round, ...], "reason": the llm's stdout}`. emit cannot send it.
- The llm's exit code 3 has a fixed meaning; do not use it for other failures. If another failure uses 3, that round is parked, and only `ctl retry` can recover it.

## Parked rounds are not merged

Do not merge a parked round with later messages (unlike a failed llm call in main, which is sent with the next message). Later messages start a new round; only `ctl retry` reruns the parked round. Several rounds can be parked at once.

## ask when parked

ask (without `-k`) ends immediately with exit code 3. stdout gives the reason in English (the llm's stdout, unchanged) and says that the message is parked, will not be merged with the next one, and can be followed later with `listen <id>`. The last line is the message's id. This follows "ask on a failed llm call" in main, except that the message is not merged.

With `-k`, ask keeps waiting until answered or until `-t` times out.

## chat when parked

chat prints one line `(parked: <reason>)`, then reads the next message. The next message starts a new round, not merged with the parked one.

If chat ends with its last message in a parked round, treat it as a last message stuck in a round whose llm call failed, as in main: return exit code 3.

## Parked rounds count as stopped

A parked round counts as stopped: `ctl retry` reruns it, and `ctl cancel` (without an id) and `ctl cancel <id>` also cover it, sending `cancelled` as usual.

`ctl cancel` without an id cancels everything: the running round and every stopped and parked round.

## Parked rounds after starting again

After a stop and restart, parked rounds stay parked, are not merged into the next round, and remain accessible through `listen <id>`.

A parked round that `ctl retry` was rerunning when the agent was cut off stays parked after the restart.
