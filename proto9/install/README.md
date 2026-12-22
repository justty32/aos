The aos installer copies `proto9/lib` (programs), `proto9/src` (shipped source folders), and the tool pack into a `$AOS_HOME` tree using the install layout; use the installed `aos-boot` and `aos-shutdown` to start and stop it.

# proto9/install: Installer

English | [繁體中文](README.zh-TW.md)

← [proto9](../README.md) | Layout: [spec/base/home/](../spec/base/home/readme.md) | See Git history for development history

## How to install

```sh
proto9/install/install ~/aos/home                  # The destination must be missing or empty; otherwise exit 2 without changing anything
export AOS_HOME=~/aos/home PATH=~/aos/home/bin:$PATH   # Add this to your shell config; the installer leaves it alone
```

Run the installer by path; you do not have to be at the repo root.

Next: see [docs/01](docs/01-tree-and-run.md) for starting and stopping. The shipped llm is fake; see [docs/02](docs/02-model.md) to connect a real model (if you have an OpenAI-compatible endpoint, start fsm-text, then run `agent llm set`).

You can put the example's `~/aos` and root `~/aos/run/root` anywhere.

Everything is copied, so it still runs if you remove the repo after installing. `--commit <hash>` only records the source, in `doc/installed-from`.

## Other sections

> The guide exceeded 4 KB, so it was split at `##` headings. This file keeps the introduction and “How to install”; the other sections are reproduced verbatim in separate files in `docs/` (not installed in `$AOS_HOME`).

| File | Sections covered |
|---|---|
| [docs/01-tree-and-run](docs/01-tree-and-run.md) | What gets installed, starting and stopping |
| [docs/02-model](docs/02-model.md) | Connect a model first (the shipped llm is fake) |
| [docs/03-update-and-faq](docs/03-update-and-faq.md) | Updating, FAQ |
| [docs/04-files-and-texts](docs/04-files-and-texts.md) | Files in this folder and rules for editing these texts (in Chinese) |
| [docs/05-eca-kernel](docs/05-eca-kernel.md) | Starting the eca kernel (in Chinese) |

<a id="先接一個模型出廠的-llm-是假的"></a>
The one-line update command is in [docs/03-update-and-faq](docs/03-update-and-faq.md).
