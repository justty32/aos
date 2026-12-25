This page explains how to update the installed tree and answers common questions after installation.

English | [繁體中文](03-update-and-faq.zh-TW.md)

← [Index](../README.md) | Covers: Updating, FAQ | Previous [02-model](02-model.md) | Next [04-files-and-texts](04-files-and-texts.md)

## Updating

```sh
aos-shutdown R && rm -rf "$AOS_HOME" && proto9/install/install "$AOS_HOME" && aos-boot R
```

Always reinstall at the same path (the tree records absolute paths into `$AOS_HOME`). Stop before reinstalling; if you do not, running processes use the old programs until the next restart. To roll back, check out the old commit and repeat.
Coming from an install of commit `6368acd42` or older: there `kernel srv` kept the links `R/kernel/srv/<role>`, and that kernel removes them when it stops; now the file `R/kernel/links.json` names them and nothing fills it in. Read what `aos-boot` prints at the first boot of the new install (it can tell only then): it gives the line to put there. Do that, run `aos-link R`, and check with `aos-link --check R`; without it nothing reaches these paths (an eca, for example, finds no eca kernel).
Old agents keep their old system prompts and tools. To get the new ones, start a new agent. To install only committed files: `git archive HEAD proto9 | tar -x -C <tmpdir>`, then run that copy's `install --commit <hash> "$AOS_HOME"`.

Developer note (for those updating from inside the repo): If the installer ends with `warning: … neither installed nor declared` (exit code 3), a tool set in `proto9/tool/` has not been classified. Follow the message and add it to `tool_installed` or `tool_not_installed` in `install`.
Then run `AGENTS/tools/waiting-reinstall` to list progress entries marked `等換版：` ("waiting for reinstall:"); the entry's `next` starts with `等換版：`. Update them one by one.

## FAQ

- **Does eca ask for permission?** No: `agent/llm` has `--dangerously-skip-permissions`. If you do not want that, use `aos req X agent llm set …` to change the flags.
- **Stuck the first time you open the screen?** Claude Code is asking whether you trust the folder. Attach and answer once; until then, messages from outside cannot get through.
- **`exec --ns` says bwrap is missing?** Shutting a proc in (`--ns`) needs bubblewrap: install your system's `bubblewrap` package. Nothing else needs it.
- **Where is the log?** Logging is off by default. Use `kernel exec --log log.txt …` (or `aos-boot --log log.txt R` at the top level) to write to its own `log.txt`.
- **Agents did not come back after a restart?** The registry `K/kernel/registry.json` is on by default. To turn it off, put `{"registry": "off"}` in `K/kernel/conf.json`. When it is off, agents are not woken.
- **Use another Claude account?** Run `aos req R kernel exec --name alt --env CLAUDE_CONFIG_DIR=$HOME/.claude-alt $AOS_HOME/src/kernel`, then start eca under alt.
- **Changed something in `src/`?** Reinstalling overwrites your changes. Copy it outside the tree, edit it there, and run `kernel exec` from there.
