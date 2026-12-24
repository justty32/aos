This file is the "guard" branch of the eca spec's implementation file: how the guard is attached at every start of Claude Code, and the files of each judged step.

# eca: implementation (the guard)

← [implementation](readme.md)

Nothing here is required by the spec: another eca may attach its guard another way and choose other numbers. The guard, its mode, every start of the CLI: see the branch guard of the spec. Below, X is the endpoint of an eca.

## Every start of the CLI

The guard (guard) on Claude Code: `eca-guard-hook X`, a `PreToolUse` hook with matcher `Bash`, its command `test -e X/eca/guard/mode && exec eca-guard-hook X || :` (no mode file: no program started).

- The screen: always in its settings file, after the steps' hook.
- A round off screen: only when the mode at that start says `log` or `block`. Carrying claude: in claude's settings file of that start, before claude's hooks. Not carrying claude: `X/eca/settings-guard.json` with the guard's hook alone, written again at each such start (a CLI that stays goes on using it). Mode `off` or no mode file, and not carrying claude: no `--settings` at all.
- With `--merge-settings` ([line.md](line.md)) the person's file is merged under these, so the guard's hook stays.
- Who is guarded: any agent running the CLI adapter on Claude Code with `AOS_AGENT_SELF`; the mode file is the switch, nothing else is asked.

## When the guard cannot be attached

- codex, pi and agy: mode `block` refuses each start (a round, compact's call, `open`; agy has no screen anyway); `log` writes its warning line at each start.
- `--env` on the llm line counts only in mode `block`; the message names the variables, never the values.
- With no `AOS_AGENT_SELF` the agent decides, for every CLI.
- These refusals come before a session id is kept, a slot is taken off screen, agy is started, or, in `open`, anything is written.

## Each judged step is one line

- The files: `X/eca/guard/mode`, `X/eca/guard/conf.json` (below), `X/eca/guard/log.jsonl` (past 8 MiB it becomes `log.1.jsonl`; the command kept to 512 characters, keys masked).
- `conf.json`, all keys optional: `{"scratch": ["~/aos/scratch/"], "repos": ["~/repo/"], "rules": {"no-bare-ls": false}}`. A rule is off only when named `false`. A rule name that does not exist, a `rules` that is no object, a value that is neither `true` nor `false`, or anything else wrong in the file: every default, all rules on, with `conf_error` in the line. It is read at each judged step.
- The default scratch folders: `~/aos/scratch/`, `/tmp/`, `$TMPDIR/`; the default repos: under `~/repo/`. `~` is `$HOME`, else the home in the hook's `transcript_path`.
- The hook's own cap is 1.8 s; stdin over 8 MiB passes. A broken guard's line has verdict `error`.
- A deny is printed as Claude Code's JSON (`permissionDecision: deny` with the sentence for the model), exit 0.
