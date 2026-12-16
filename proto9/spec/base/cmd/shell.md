This file covers the "special mode" split off from the branch "the aos command" of the base spec: typing just `aos` enters an interactive sub-zsh, where words such as ls and rm first check for a metatable.

# base: special mode of the aos command

← [cmd](readme.md)

Subcommands, "How arguments are split", and "Find and run": see [main.md](main.md); `aos which`: see [which.md](which.md); metatable: see main of base. The sub-zsh is the interactive zsh started when you type just `aos`.

## Entering and leaving special mode

- With no arguments and both stdin and stdout connected to terminals, `aos` starts an interactive sub-zsh. Leave with `exit` or Ctrl-D; the exit code is that zsh's.
- With no arguments and either stdin or stdout not connected to a terminal, report a usage error, print usage, and exit with code 2.
- Typing `aos` with no arguments again inside (with stdin and stdout connected to terminals) does not go one level deeper: print one English line and exit with code 0. `aos` with arguments works as usual.

## Settings read in special mode

- The sub-zsh reads the user's own zsh settings as usual (`.zshenv`, `.zshrc`; follows `ZDOTDIR` if it was already set), then applies the behavior defined in this file.
- It changes none of the user's settings files and keeps no separate history (history follows the user's own settings).

## Target and prompt

- For ls and stat with no path, the target is the current folder (`$PWD`); the target follows wherever you cd. With a path given, look up that path (see "How arguments are split" and "Find and run").
- Add a prefix to the prompt so you can see you are inside: `[aos <last two levels>]`. When the current folder has any metatable (`aos which --any .`), add a `*`: `[aos* <last two levels>]`.

## Overridden words

- Seven words are overridden: `ls`, `rm`, `mv`, `mkdir`, `touch`, `stat`, `exec`; two words are added: `req` (which is `aos req`) and `call` (which is `aos call`).
- When one of these seven words is typed, first check with `aos which` whether this call would go through a metatable. If so, use `aos <word> …`; otherwise, run the user's original word (their own alias, a function of the same name, or an external command; for `exec`, zsh's built-in `exec`).
- There is no switch to choose which wins on a name clash: when a metatable would be used, `aos` always wins.
- To use the original: `command ls`, `builtin exec`.
- Not overridden: `cat` (files have no metatable, so overriding it does nothing); `read`, `write` (`read` is a zsh built-in used by scripts and the prompt); `cd` (the base operations have no cd); `which`.

## No forwarding, no completion for sock

- Typing an unknown word does not forward it to the folder; zsh's usual command-not-found behavior applies.
- To send a request to this folder, type `req . …`; to run it, type `exec . …`. To let `aos` look and choose, type `call . …`.
- Tab uses zsh's usual completion. It sends nothing to any sock and runs no one's program.
