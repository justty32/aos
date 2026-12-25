This file is the implementation file of the llm interface: the llms the standard implementation ships, the three that call an upstream directly, their flags, where images are written, the names the two test llms know, and `human-llm`, the llm of an agent a person runs.

# llm: implementation

← [llm](readme.md)

Nothing in this file is required by the spec: another implementation may ship other llms, choose other names, or accept other flags.

"argv: which model", "help", "stdin may carry other keys": see main. "Returned images are files written by the llm", "When drawing fails": see the branch image-gen. The programs are all in `$AOS_HOME/lib/llm/`.

## The three that call an upstream directly

All three are programs that call endpoints in the OpenAI API format. `openai` in their names means that format, not a service: what is behind depends only on the URL and key given by whoever starts them, and another service with the same format needs no program change.

| Program | Layer | Endpoint |
|---|---|---|
| `openai-text` | Plain text | chat completions |
| `openai-image` | Images in | chat completions |
| `openai-image-gen` | Images out, also images in | Responses, always with its image generation tool |

- `openai-text` has no code to read or convert images: with images in history it returns 2 per "stdin may carry other keys" in main.
- A service with only a chat completions endpoint works with the first two, not with the image generation one.
- No other kind of image generation endpoint is supported.

## Images are checked before they are sent

`openai-image` and `openai-image-gen` check each image as the image extension does (the limits in aos-spec/agent/image/impl: 5 MiB, 8 a message, 25 million pixels), and take at most 64 MiB of image files in one call. Otherwise: exit code 2, nothing sent.

## Flags of the direct programs

| Flag | What it is |
|---|---|
| `--url <endpoint>` | Required, no default. The whole endpoint URL; the program appends no path |
| `--model <name>` | Required; the upstream's real name |
| `--key-file <file>` | The key is in this file, readable only by its owner |
| `--key-env <variable name>` | The key is in this environment variable |
| `--fresh` | Send only this round's messages: every round is a new conversation |
| `--tell-cwd` | Add one line after the system text that names the folder the llm runs in, which is where its agent's tools run: for a model with no shell, which cannot find out. Off when not given. Added at each call, stored nowhere; a call without tools (compact's) gets none |
| `--effort`, `--temperature`, `--max-tokens`, `--timeout` | Thinking level, sampling, maximum output, maximum seconds to wait |
| `--response-format <file>` | `openai-text` and `openai-image` only. The file holds a JSON object, sent unchanged as `response_format`: with a JSON schema in it, an upstream that supports it can give no other form. A file that is missing or holds anything else: exit code 2, nothing sent |
| `--tool-choice <choice>` | `openai-text` and `openai-image` only. `auto`, `none`, `required`, or the name of one tool of the call. Any other word: exit code 2, nothing sent. A call without tools (compact's) is sent without it |

- Without either key flag, no key is sent. If the file is unreadable or open to others, or the variable is not set: exit code 2, without printing the key.
- In everything printed, replace strings equal to the key with `***`.
- The llm for a weak model ([weak-model.md](weak-model.md)) takes the same flags except the last two.
- Connecting may take at most 10 seconds, counted separately from `--timeout` (waiting for the answer).
- When the upstream reports "too fast": print its wait time if it gives one; otherwise, do not guess.

## help

Every program here answers `help` per "help" in main, before it checks any flag or reads stdin: the direct programs and the one for a weak model without `--url` or `--model`, `fake-llm`, `human-llm`, `eca-llm` (`eca-llm claude help`) and `webchat-llm` (`webchat-llm <W> help`). The list is that program's flags; the shared code is `llm/llmhelp.py`.

## argv: which model

- The three direct programs pass the `--model` name to the upstream unchanged; if the upstream does not know it, they return its error.
- The test llm `fake-llm` knows only `fake`, and `human-llm` only `human`: the name may be omitted; any other name returns exit code 2.

## Returned images are files written by the llm

`openai-image-gen` writes images under `aos-openai-media-<uid>/` in the system's temporary folder, first under a temporary name, then renamed. Each call deletes files older than one hour.

## When drawing fails

- If the upstream returns a URL instead of the image content, do not download it; the drawing failed.
- Do not add the image generation tool's usage to `in` and `out` in the reply's `"usage"`; put it unchanged under another key in `"usage"`.

## human-llm

`human-llm --mode ack|park [--desk <folder>]` is the llm of an agent that a person runs: no model, the person answers by mail. The shipped source `human` uses it.

- `ack` (the shipped default) answers a round at once with one fixed English line that is not an answer: an automatic acknowledgement from a human agent; the call is complete; a human reply, if any, comes separately by mail; the caller reports it and goes on, and waits for that reply only if told to. That a person ever replies is not promised. A round left from `park` is not answered this way, also when it is run again by a bare `agent ctl retry`: one with its answer on the desk gets that answer (moved to `done/` as in `park`), and one with a message in an entry on the desk is treated as in `park` (returns 3). With neither `--desk` nor `AOS_AGENT_SELF` there is no desk to look at and every round gets the line.
- `park` puts the round on a desk as `pending/<ids joined by +>.json` and returns 3, so the agent parks it. When `answer/<the same key>` is there, it prints that as the reply and moves it to `done/`. The desk defaults to `$AOS_AGENT_SELF/human-desk`, so the agent must carry llm-self. An `ask` to a parked agent then ends with exit code 3 ("ask when parked" in aos-spec/agent/park), never with the fixed line.
- The ids of a round become file names on the desk. When there is a desk to look at, an `id` that is missing or is not 1 to 64 characters of `A-Z a-z 0-9 _ - .`, not starting with `.`, is exit code 2. In `park`, ids that joined are longer than 240 bytes are exit code 1. Either way one line says why and nothing is written.
- A person sees, answers and drops what is parked, and switches the mode, with `me` ("me" in aos-spec/agent/attention/impl), whether the agent carries attention or not. Who answers writes `answer/<key>`, then calls `agent ctl retry`. A round takes one answer: a second one is refused as already answered, and an answer whose retry is refused is taken back. A round that is parked now can be answered whatever `done/` holds, which counts only for a round not parked.
- Dropping a round is `agent ctl cancel` for every message of it still waiting, then its entry leaves the desk; a refusal leaves the entry. For a round not listed as parked, the named message goes first and a refusal for another of them does not count. A round cancelled with a bare `agent ctl cancel` leaves its entry in `pending/`; `me` lists only rounds that are parked.
