This is the front page of the aos repo: what aos is, its three parts, how to install and start it, and where to find things.

# aos

English | [繁體中文](README.zh-TW.md)

## What it is

aos is an agent system in the spirit of Plan 9: kernels, agents and tools live in one file tree, and you drive them with read, write and exec. It has three parts: concepts, interfaces and specs, and a base implementation. It's a toolkit for building your own agent framework. Parts that follow the same interfaces can be swapped, and what the specs do not say is allowed. The installer creates one tree at `$AOS_HOME` with commands, programs, ready-made source folders (`eca-claude`, `fsm-text`, `human`, `kernel`, and `llm`), the agents' handbook, and the specs.

## Three parts

- **Concepts:** Read about [objects, domains, and interfaces](proto9/spec/base/main.md) in the base spec; a [short overview in Chinese](spec/concept.md) is also available.
- **Interfaces and specs:** The [English master specs](proto9/spec/readme.md) have a "How to read" section to get you started, and the [handbook](proto9/install/handbook/readme.md) gives one short page per thing (written for agents, readable by people).
- **A base implementation:** Use the [programs](proto9/lib/README.md), [base tool pack](proto9/tool/README.md), [ready-made source folders](proto9/src/), and [installer](proto9/install/README.md) as a starting point.

## Install and start

In a clone of this repo, with `~/aos/home` empty or not yet created:

```sh
proto9/install/install ~/aos/home
export AOS_HOME=~/aos/home PATH=~/aos/home/bin:$PATH
aos-boot ~/aos/run/root
mkdir -p ~/aos/work
aos req ~/aos/run/root kernel exec --name eca-claude --cwd ~/aos/work "$AOS_HOME/src/eca-claude"
aos req ~/aos/run/root/kernel/procs/eca-claude agent ask -t 120 "Say OK in one word."
aos-shutdown ~/aos/run/root
```

The shipped `llm` is a stub that only echoes your input. To use `eca-claude`, install Claude Code and log in first. If you have an OpenAI-compatible endpoint, [start `fsm-text` and connect it to that endpoint](proto9/install/docs/02-model.md) instead.

[Full installation steps](proto9/install/README.md)

## Repo map

| Path | What's there |
| --- | --- |
| `proto9/` | Current work: `spec/`, `lib/`, `src/`, `tool/`, `install/`, `test/`, `example/`, and `blueprints/`. |
| `proto9/tool/blueprint/` | `aos-blueprint`: write a whole tree as one short Python script, then show, build or remove it. Not installed: run it from the repo (`proto9/tool/blueprint/aos-blueprint --help`); its other pages are in Chinese. |
| `spec/` | Concepts that don't belong to any one prototype. |
| `proto8/` | The previous prototype, frozen. |
| `thinking/` | Discussion notes in Chinese. |
| `AGENTS.md`, `CLAUDE.md`, `AGENTS/` | Workflow for the AI agents that develop aos; not needed to use aos. |

## License

The code and everything else in this repo are under the MIT license ([LICENSE](LICENSE)). The old GitHub Pages site in `docs/` was licensed under CC BY 4.0 ([LICENSE-docs](LICENSE-docs)); the site was deleted, but that license still applies to its versions in Git history.

## History

`proto9` is the ninth prototype. The previous prototype, with its C/C++ base layer and Python tools, is in `proto8/`; its code has not changed since December 4. The single-binary `aos-v1` from August and September is gone from the current tree but remains in Git history.

[Full notes (Chinese): AGENTS/notes/history/readme.md](AGENTS/notes/history/readme.md)
