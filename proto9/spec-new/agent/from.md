This file covers the branch "Speaker --from" of the agent spec: how speakers identify themselves, where that identity is recorded, and how it is passed on.

# agent: speaker --from

← [agent](readme.md)

"How absolute paths are recognized": see aos-spec/proc. env does not go with a request: see "Only argv and stdin go with a request" in aos-spec/base/req. say, ask, chat, listen, history, `AOS_AGENT_SELF`: see main. `received`, `before_received`, `"agent"` in event JSON: see the branch [hook.md](hook.md). `"round"`: see the branch [park.md](park.md). Below, X is an agent's endpoint.

## --from

say, ask, and chat accept `--from <endpoint>`: the speaker identifies who said the message; this is not checked. Only absolute paths are accepted, recognized per "How absolute paths are recognized" in aos-spec/proc. chat's `--from` applies to every message it reads.

Answers to say and ask still return through the call (and later `listen <id>`), not through from. from tells readers and anyone replying separately (for example by letter) who said the message.

## No --from, no from

Without `--from`, there is no from: neither the receiving agent nor the sending side fills it in for anyone. To identify the speaker to the other side, write `--from` yourself. Otherwise, the receiving side treats the message as having no from; this is not an error.

- env does not go with a request, so the receiving agent cannot see the speaker's env.
- An agent's tool (whose env has `AOS_AGENT_SELF`) speaking to another agent writes `--from "$AOS_AGENT_SELF"` itself if wanted.
- Hooks, the llm, and a person's shell have no `AOS_AGENT_SELF`. A hook that wants to identify itself takes `"agent"` from the event JSON and writes `--from` itself.

## Where from is recorded

- In the history entry's `"from"` field, also included in `history ls -j` and in history sent to the llm.
- In `"from"` in the event JSON of `received` and `before_received`.
- In `"from"` in the `"round"` item in the llm call.

Without from, omit the field; an llm that does not need it ignores it. `history ls` also prints from after the role.
