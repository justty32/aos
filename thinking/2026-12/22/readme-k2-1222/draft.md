This file is the draft public README for aos.

# aos

aos is an agent system in the spirit of Plan 9: kernels, agents, and tools live in one file tree, and you drive them with read, write, and exec. It is a toolkit for building your own agent framework. It has three parts: concepts, interfaces and specs, and a base implementation.

## Three parts

- **Concepts:** The [base spec](spec/base/main.md) explains objects, domains, and interfaces. An object is a file or folder; a domain describes what it can do.
- **Interfaces and specs:** Start with [How to read](spec/readme.md#how-to-read) for the rules, or the [agents' handbook](install/handbook/readme.md) for short explanations and commands.
- **Base implementation:** The [programs](lib/), [tool packs](tool/), [ready-made source folders](src/), and [installer](install/) give you a starting point. Parts that follow the same interfaces can be swapped.

## Requirements

Use Linux with Bash and Python 3. For real model replies, use either an OpenAI-compatible endpoint you can reach or Claude Code, installed and logged in. To attach to a Claude Code screen, use a terminal with `tmux` installed.

## Install and start

From the repository root, run the commands below. The installer also works from another directory if you give its full path. The install destination must be new or empty and must not contain spaces. Use a separate directory for the running tree.

```sh
install/install ~/aos/home
export AOS_HOME="$HOME/aos/home"
export PATH="$AOS_HOME/bin:$PATH"
K="$HOME/aos/run/root"
aos-boot "$K"
mkdir -p "$HOME/aos/work"
```

The shipped model kernel in `src/llm/` has only a fake model. It does not use the network; it echoes your input. Choose one of the following ways to get real replies.

### Connect an OpenAI-compatible endpoint

Replace the example URL, model name, and key-file path with your own. Use the full chat completions URL. Keep the key file outside `$AOS_HOME` and make it readable only by you.

```sh
API_URL='https://your-host.example/v1/chat/completions'
MODEL='your-model-name'
KEY_FILE="$HOME/aos/model.key"
chmod 600 "$KEY_FILE"
aos req "$K" kernel exec --name f1 --cwd "$HOME/aos/work" "$AOS_HOME/src/fsm-text"
AGENT="$K/kernel/procs/f1"
aos req "$AGENT" agent llm set "$AOS_HOME/lib/llm/openai-text" \
  --url "$API_URL" --model "$MODEL" --key-file "$KEY_FILE"
aos req "$AGENT" agent ask -t 60 'Say OK in one word.'
```

`agent llm set` prints nothing on success. The `agent ask` call checks that the connection works.

### Use Claude Code

Install Claude Code and log in before starting. The shipped `eca-claude` source skips Claude Code permission prompts by default; use a work folder you trust.

```sh
aos req "$K" kernel exec --name eca-claude --cwd "$HOME/aos/work" "$AOS_HOME/src/eca-claude"
AGENT="$K/kernel/procs/eca-claude"
aos exec "$AGENT" eca open -a
```

The first time you open the screen, answer Claude Code's folder trust prompt in the attached terminal. Until you answer, an open screen can block `agent ask`. Detach with `Ctrl-]` followed by `d`, then close the screen and try a request:

```sh
aos req "$AGENT" eca close
aos req "$AGENT" agent ask -t 120 'Say OK in one word.'
```

When you are done, stop the tree with `aos-shutdown "$K"`. See the [installation guide](install/README.md) for more.

## First steps

- List the processes and their status with `aos req "$K" kernel ls -l`.
- Ask your running agent to do something with `aos req "$AGENT" agent ask 'What can you do?'`.
- Use [mail](install/handbook/mail.md) to send messages between agents without adding them to their conversations.
- Read the [handbook](install/handbook/readme.md) for commands and the spec rules behind them.
- Write your own [source folder](install/handbook/source.md#your-own), the definition a kernel starts an agent from. Start from scratch or copy a shipped source outside `$AOS_HOME`.

## Repo map

| Path | What's there |
| --- | --- |
| [`spec/`](spec/readme.md) | Interfaces and specs. |
| [`lib/`](lib/) | Programs and shared code, organized by domain. |
| [`src/`](src/) | Source folders shipped with the installer. |
| [`tool/`](tool/) | The base tool pack and other utilities. |
| [`install/`](install/) | Installer, setup guides, and handbook. |
| [`test/`](test/) | Regression tests and spec checks. |
| [`example/`](example/) | Example source folders and tools. |
| [`blueprints/`](blueprints/) | Python examples that describe a tree. |

## Status

This is an experimental prototype, and interfaces may change. The English specs are the source of truth.

## License

MIT. See [LICENSE](LICENSE).
