This file is the aos agent spec: how a running agent converses, is controlled, asks the model, uses tools, and registers hooks; how it starts again after a stop; how its source is laid out; and its extensions and subdomains.

# agent: agent spec

← [spec](../readme.md)

The agent domain name is `agent`. A running agent is a proc and accepts `X agent …` requests: `say`, `ask`, `listen`, `chat` to send messages and get answers; `ctl`, `status` to control it and see its state; `history`, `clear`, `system` to see and change the conversation; `llm`, `tools` to set the model and tools. When a kernel starts it again, it carries on from the instance.

The branches cover hooks and events, parking, the speaker, usage, the llm time limit, ext, and source. An agent by itself is text only: taking images is the image extension, and only an agent carrying it takes images. The agent's own extensions, timer, and mail are subdomains; each is a separate spec. So are eca (a CLI screen as the llm), wca (a web chat as the llm), and attention (a queue in front of the user).

See [fork.md](fork.md) for `aos-fork`, which copies an agent's saved state to a new proc. An agent can also fork itself with it, during its own round.

Read this if you build an agent, talk to one, or change its settings.

## Why

A model on its own only answers one question at a time. An agent keeps the model, conversation record, tools, and hooks in one running proc. People and other programs use one set of requests to talk to it and control it, and it can carry on after a stop and a start.

For the contents of this folder, see [index.md](index.md).
