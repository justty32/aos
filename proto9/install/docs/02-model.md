The shipped llm is fake; this page shows how to connect a real model if you have an API endpoint or CLI.

English | [繁體中文](02-model.zh-TW.md)

← [Index](../README.md) | Covers: Connect a model first (the shipped llm is fake) | Previous [01-tree-and-run](01-tree-and-run.md) | Next [03-update-and-faq](03-update-and-faq.md)

## Connect a model first (the shipped llm is fake)

The shipped [`src/llm`](../../src/llm/llm/conf.json) is **fake**: it has only the fake model `fake`, does not use the network, and only replies `echo: <what-you-said>`; it does not have the `smart-good` model that `fsm-text` needs. To use a real model, **have at least one of these**:

| What you have | How to connect it | Files to edit |
|---|---|---|
| A reachable OpenAI-compatible API endpoint (with a key) | A: Start `src/fsm-text`, then change its llm (first line below); B: Create your own llm kernel, register `smart-good`, and pass `--env AOS_LLM_KERNEL=<its-root>` when starting the fsm | [fsm-text/agent/llm](../../src/fsm-text/agent/llm), [llm/conf.json](../../src/llm/llm/conf.json) |
| One of the CLIs that eca supports (installed and logged in): Claude Code, codex, pi, agy | For Claude Code, start `src/eca-claude` directly (second line under "Starting and stopping" in [01](01-tree-and-run.md)); for agy, start the `proto9/example/agy` example; for codex or pi, start `src/eca-claude` as in A, then run `agent llm set $AOS_HOME/bin/aos-eca-llm codex` (or `pi`) | [eca-claude/agent/llm](../../src/eca-claude/agent/llm), [example/agy/agent/llm](../../example/agy/agent/llm) |

```sh
# A: Start an fsm-text (it can start without AOS_LLM_KERNEL) and change its llm; keep the key file outside $AOS_HOME
aos req ~/aos/run/root kernel exec --name f1 --cwd <workdir> $AOS_HOME/src/fsm-text
aos req ~/aos/run/root/kernel/procs/f1 agent llm set $AOS_HOME/lib/llm/openai-text --url https://<host>/v1/chat/completions --model <upstream-model-name> --key-file <key-file>
# B: Create a folder L outside $AOS_HOME: copy the shipped llm folder (the .exec helper, the mapping in meta.json, and llm/conf.json), edit L/llm/conf.json, then run kernel exec L
cp -r $AOS_HOME/src/llm L
# Change L/llm/conf.json to the following line:
{"models": [{"name": "smart-good", "about": "…", "openai": {"url": "https://<host>/v1/chat/completions", "model": "<upstream-model-name>"}, "key_file": "<key-file>"}], "presets": []}
```

No model yet? To see one answer from the fake one (`fsm-text` asks for `smart-good`, which it does not have):

```sh
aos req ~/aos/run/root kernel exec --name llm $AOS_HOME/src/llm
aos req ~/aos/run/root kernel exec --name f1 --cwd <workdir> $AOS_HOME/src/fsm-text
aos req ~/aos/run/root/kernel/procs/f1 agent llm set $AOS_HOME/bin/aos req ~/aos/run/root/kernel/procs/llm llm call --model fake
aos req ~/aos/run/root/kernel/procs/f1 agent ask -t 20 hello   # prints: echo: hello
```

`agent llm set` changes that one agent. Agents you start later, also under it, begin with the llm of their source folder: set each one, or start them with `--env AOS_LLM_KERNEL=<its-root>` as in B.

Only you may read the key file (`chmod 600 <key-file>`). If anyone else can read it, it will not be used (in both A and B). If the endpoint needs no key, leave out `--key-file`: whatever the file holds is masked as `***` in every answer. In A, `agent llm set` does not check; the first `agent ask` checks and exits 3 if the check fails. `agent llm set` prints nothing on success (exit 0). Run `aos req ~/aos/run/root/kernel/procs/f1 agent ask -t 60 "Say OK in one word."` to ask something and check the connection.

A **small local model** (about 1 to 3 B, served by llama.cpp's `llama-server` or another server that keeps to a JSON schema) seldom calls a tool by itself. In A, use `$AOS_HOME/lib/llm/openai-step` in place of `openai-text`, with the same flags: it leads the model one small step at a time, and stops an answer at 400 tokens. If you stay with `openai-text`, add `--max-tokens 400`: with no limit, a small model may repeat itself until its context is full. `openai-text` sets no limit of its own, since a large model may need a long answer.

The `L/.exec` copied in B is a small program that reads `AOS_HOME`, not a link. You can put L anywhere, and it still works if the installation moves. Check the names with `llm models`. `fsm-image` needs `smart-and-can-see-image` with `"media": ["image"]`; `fsm-image-gen` needs `smart-and-can-draw-image` with `"media": ["image"]` and `"media_out": ["image"]` (spec: `llm/kernel/impl/main.md`).
