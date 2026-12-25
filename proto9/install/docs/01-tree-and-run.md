This page shows what the installer puts in `$AOS_HOME` and how to start it, attach to the screen, mount it, and stop it.

English | [繁體中文](01-tree-and-run.zh-TW.md)

← [Index](../README.md) | Covers: What gets installed, starting and stopping | Next [02-model](02-model.md)

## What gets installed

```
bin/   aos aos-kernel aos-boot aos-shutdown aos-mount aos-unmount aos-mcp aos-eca-llm aos-eca-usage aos-eca-kernel aos-eca-run aos-llm-kernel aos-webchat aos-webchat-llm aos-layout-check aos-me aos-peer-setup aos-top aos-watch aos-ping aos-fork
lib/   Programs: base/, proc/, llm/, webchat/, agent/ (domains as specified, proto9/lib unchanged), aos_tool/, p9ft/, peer/ (port programs and eca-peer template, see proto9/tool/peer/README.md)
src/   eca-claude (eca for Claude Code), fsm-text (fsm without a shell, uses the llm kernel), fsm-image (like fsm-text, with the image extension and model name `smart-and-can-see-image`), fsm-image-gen (like fsm-image, with model name `smart-and-can-draw-image`, can draw images), human (you act as an agent), kernel, eca-kernel (eca kernel, one per computer, see [05](05-eca-kernel.md)), llm (llm kernel, fake model only, see "Connect a model first" in [02](02-model.md))
tool/  base/ (ten base tools), demo/
doc/   handbook/ (reference for agents, start at handbook/readme.md), agent.md (relative link to handbook/readme.md), installed-from
spec/ Full specs (proto9/spec unchanged, start at spec/readme.md)
```

The names in `bin/` are `aos` or start with `aos-`. The old transitional names (`kernel`, `eca-llm`, `eca-usage`, `llm-kernel`, `webchat`, `webchat-llm`, `layout-check`, `me`) are no longer in `bin/`.

`src/eca-claude/agent/system.md` is this folder's `system.md` followed by `eca-claude-system.md`. Keep only installed files in `$AOS_HOME`: put runtime files, keys, and your own settings outside it. Reinstalling overwrites the whole tree.

## Starting and stopping

```sh
aos-boot ~/aos/run/root        # Start the top-level kernel; the root must be outside $AOS_HOME. Create it if missing, along with all missing parent folders
aos req ~/aos/run/root kernel exec --name eca-claude --cwd ~/repo/aos $AOS_HOME/src/eca-claude   # First time: start eca
aos exec ~/aos/run/root/kernel/procs/eca-claude/eca open -a   # Attach to the screen; detach with Ctrl-] d
aos req ~/aos/run/root/kernel/procs/eca-claude agent ask -t 120 "Say OK in one word."   # Ask it something; eca uses agent ask like any other agent
aos req ~/aos/run/root kernel ls -l   # List what is running, its status, and where it was started from
aos-mount ~/aos/run/root       # Mount the flattened view at $XDG_RUNTIME_DIR/aos-mount/root-normal and print the path; unmount with aos-unmount <path>
aos-shutdown ~/aos/run/root    # Stop; running processes are marked sleeping and wake on the next aos-boot (the screen stays closed until you run eca open again)
```

Without `-a`, `eca open` opens the screen without attaching (it prints the `attach:` line). The first time you open the screen, Claude Code asks whether you trust the folder (Trust this folder?). Attach and answer once. If the screen is closed, `agent ask` works as usual. Only if the screen is open and the question is still unanswered does `agent ask` fail to deliver the message and exit 3; see [03 FAQ](03-update-and-faq.md).

All four commands can run without a path. For `aos-boot` and `aos-shutdown`, the default root is `~/aos/run/root`; for `aos-mount` it is `~/aos/run/root`, or `~/aos/run` when only that one is a kernel root. For `aos-mount` and `aos-unmount`, the default mount point is `~/aos/mnt` (with only a root path, `aos-mount` still mounts under `$XDG_RUNTIME_DIR`; with no path and `~/aos/mnt` already mounted, `aos-mount` reports an error and exits 1; for a different view, give a mount point yourself, for example `aos-mount --view agent ~/aos/run/root ~/aos/mnt-agent`). If the default root is missing, the command reports an error instead of creating it (give the path explicitly to create it). Only `aos-boot --log log.txt <root>` writes a log. The kernel gets the environment of the shell that ran the command. Both `aos-boot` and `aos-shutdown` have `--help`. If startup fails, boot relays the kernel's `error:` line. After shutdown, any processes still alive are listed by PID, not killed.
