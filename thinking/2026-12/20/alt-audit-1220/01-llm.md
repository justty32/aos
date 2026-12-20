Audit findings for item 1 (subtree llm): where proto9's llm code (lib/llm, lib/llm/kernel, the agent's llm and tool callers) breaks the English spec in proto9/spec/llm; continued in 01-llm-2.md.

# alt-audit-1220 / 01 — llm: code vs spec (part 1)

Scope read: spec/llm/{readme,main,media,image-gen,tooldef,impl}.md, spec/llm/kernel/{main,main-detail,key,tokens,hook,queue,as-llm,impl/main}.md; lib/llm/{oaicli,oailib,oaimedia,oaimask}.py, openai-text, openai-image, fake-llm, human-llm; lib/llm/kernel/{llmksend,llmkpart,llmkpick,llmkconf,llmkledger,llmkdom}.py; lib/agent/{agentextllm,agentround,agenttools,agentsrc}.py; lib/base/aosdata.py (read_tooldef); lib/base/req/aosserve.py (catch-all). No model or endpoint was called; the snippets ran oailib/oaicli/llmksend functions in-process with a stubbed `post`.

Count: HIGH 0, MED 6, LOW 7. Ranked by severity.

## MED-1 — llm kernel: a malformed HTTP 200 reply escapes as "internal error", writes no ledger line, and tells the notices the caller hung up

- Spec: `spec/llm/kernel/tokens.md:18` "Whenever an `llm call` ends (answered, unanswered, or disconnected by the caller), append one JSON line"; `spec/llm/kernel/main.md:164` "For L's own failures, start with `llm kernel <L's endpoint>: …`".
- Code: `lib/llm/kernel/llmksend.py:110-119` catches only `C.Failed`; `O.from_reply` (`lib/llm/oailib.py:91-98`) is called on line 119 outside that try. `oaicli.answer` (`lib/llm/oaicli.py:152-153`) returns `choices[0].message` even when it is `null` or a string.
- What happens: upstream returns `{"choices":[{"message":null}]}` (or a tool call whose `arguments` is a JSON object instead of a string, which `json.loads` rejects with TypeError, not ValueError) → `AttributeError`/`TypeError` propagates out of `LLMPart.call` (`lib/llm/kernel/llmkpart.py:181-261`); `self.book(...)` is never reached, so no ledger line; the `finally` fires `on_call_end` with the initial `end = [None, 'hup', '']` (`llmkpart.py:215`), so the notices count it as a caller hang-up; `aosserve.py:195-199` writes `internal error: AttributeError("'NoneType' object has no attribute 'get'")`, exit 1, without the `llm kernel <L>:` prefix.
- Confidence: verified by running a snippet (`SendMixin.ask_openai` with `oaicli.post` stubbed → `ESCAPES AttributeError`).

## MED-2 — direct llms crash on the same malformed replies and on malformed `tools`: exit 1 with nothing on stdout

- Spec: `spec/llm/main.md:58` "Non-zero means the call was not answered; the reason is on stdout."
- Code: `lib/llm/oaicli.py:293-296` (`answer` then `O.from_reply` with no guard); `lib/llm/oailib.py:76-77` (`td.get` on each tools item); `oailib.py:94` (`json.loads(f.get('arguments'))` catches only ValueError/RecursionError).
- What happens (snippet): `{"choices":[{"message":null}]}` → `AttributeError`; `tool_calls[0].function.arguments = {"a":1}` → `TypeError`; stdin `"tools": ["x"]` or `"tools": "abc"` → `AttributeError`. Each is an uncaught Python traceback on stderr, exit 1, stdout empty. The agent then records the reason only as `exit 1` (`lib/agent/agentround.py:180`).
- Confidence: verified by running a snippet.

## MED-3 — images in assistant messages are refused instead of passed to the model (openai-image and the kernel's image-taking "openai" models)

- Spec: `spec/llm/image-gen.md:34-37` "An assistant message in history may carry `"media"` … The next call passes them to the model … If the vendor's format has no 'the model's own image', pass them in a message placed right after it … An llm that takes images but returns none passes them this way too." `spec/llm/media.md:31` refusal is only for when passing "is impossible".
- Code: `lib/llm/oailib.py:39-42` (`if e.get('media') and role != 'user': bad.append(... 'only a user message can')`); used by `openai-image` via `oaicli.py:278` and by the kernel via `lib/llm/kernel/llmksend.py:56` (`openai_msgs`).
- What happens: history `[user "draw", assistant "here" + media [png]]` to `openai-image` (or to a kernel model with `"openai"` and `"media": ["image"]`) → exit 2 "history message 2: an assistant message carries images (only a user message can)". Snippet confirmed the MediaError. The spec's prescribed path (a user message right after it carrying the images) is not implemented, so any conversation that ever had a model-drawn image is stuck on these llms.
- Confidence: verified by running a snippet.

## MED-4 — the kernel ignores `"media_out"`: `llm models` never says a model returns images

- Spec: `spec/llm/kernel/main.md:46` "Each model name records … whether it takes images and returns images (recorded separately; absent means no)"; `main.md:62-66` the third column / `"media_out"` lists kinds returned; impl `spec/llm/kernel/impl/main.md:19` `"media_out": ["image"]` in conf.json.
- Code: `lib/llm/kernel/llmkconf.py:144-147` (the stored record has no `media_out`), `llmkconf.py:187-188` (`models_text` hard-codes `-` in the third column), `llmkconf.py:193` (`models_json` hard-codes `'media_out': []`).
- What happens: conf entry `{"name":"smart-and-can-draw-image","llm":[...],"media":["image"],"media_out":["image"]}` → `llm models` prints `smart-and-can-draw-image\timage\t-\t…` and `-j` gives `"media_out": []`. A caller that reads the list to pick a drawing model never finds one.
- Confidence: verified by reading.

## MED-5 — a folder tool's description comes only from `tooldef.json`; `X tooldef` is never run

- Spec: `spec/llm/tooldef.md:11-13` "Run `X tooldef`; its stdout is the description … This comes first, whether X is a file or a folder. … Read [`X/tooldef.json`] only when `X tooldef` exits non-zero or prints nothing. When both give a description, `X tooldef` wins." Also `spec/agent/main/detail.md:76` "For a folder, `tooldef.json` is the fallback".
- Code: `lib/base/aosdata.py:119-126` (`read_tooldef`: a folder → open `tooldef.json`, no run); called for every tool the agent sends (`lib/agent/agentsrc.py:134-141`, `lib/agent/agenttools.py:49-58`, `agenttools.py:109-112`).
- What happens: a folder tool with an exec metatable whose `X tooldef` prints a valid description but which has no `tooldef.json` → `ValueError "…/tooldef.json: [Errno 2] …"` → "tool left out of the model call" and every model call of it fails with `error: …`. A folder with both gives the stale `tooldef.json` instead of the `X tooldef` output. (The spec allows skipping the run "at its own risk", but the agent spec names `tooldef.json` as the fallback only, and a folder without one is a valid tool.)
- Confidence: verified by reading.

## MED-6 — images or non-string content in a chat-completions reply are dropped or passed through malformed

- Spec: `spec/llm/image-gen.md:42` "If the model returned images, the llm either passes them on … or treats the whole call as not answered … It cannot return only the text and drop the images." `spec/llm/main.md:51` the reply is `{"text": "...", ...}`.
- Code: `lib/llm/oailib.py:98` `out = {'text': msg.get('content') or ''}`; nothing reads `message.images` or image parts. Used by openai-text, openai-image and the kernel's `"openai"` models.
- What happens (snippet): `message = {"content": "x", "images": [{"type":"image_url", …}]}` (the shape some OpenAI-format gateways use for image-output models) → `{"text": "x"}`, exit 0, images silently gone. `message.content = [{"type":"text","text":"hi"}]` → `{"text": [{"type":"text","text":"hi"}]}` exit 0; the agent then rejects it as "llm reply is not {text, calls} JSON" (`lib/agent/agentround.py:176-177`) though the llm said it answered.
- Confidence: verified by running a snippet (that real upstreams send these shapes is an assumption about the provider, not checked).
