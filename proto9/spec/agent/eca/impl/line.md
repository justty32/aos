This file is the "llm line" branch of the eca spec's implementation file: eca-llm's flags `--env` and `--merge-settings`, where they reach, and what is shown of them.

# eca: implementation (env and settings of the llm line)

← [implementation](readme.md)

Nothing here is required by the spec. Below, X is the endpoint of an eca. The merge of the settings file: see "The user's own settings are left alone" in aos-spec/agent/eca/claude/impl.

## CLI adapter

eca-llm's own flags stand after the CLI's name and before the CLI's flags:

- `--env NAME=VALUE` (also `--env=NAME=VALUE`), any number of times, for any CLI: env of the CLI alone. The last one of a name counts.
- `--merge-settings F` (also `--merge-settings=F`), Claude Code only: F is the absolute path of the person's settings file. Not together with the CLI's own `--settings`.

One of eca-llm's own flags written among the CLI's flags, behind the first of those, is refused: the CLI does not know it and would end at once. codex has an `--env <ENV_ID>` of its own: among its flags, only an `--env` whose word has a `=` is refused.

The env is given at every start of the CLI, off screen and in the screen; what aos sets itself is put on top. For a CLI that stays, a changed `--env` starts a new one. A `CLAUDE_CONFIG_DIR` or `HOME` given this way also says where the saved conversation is looked for.

`--env` is refused when:

- there is no `=`, or what stands before it is not a variable name;
- the value is `***`, which is what `X agent llm` prints in place of a value;
- aos sets the name itself: `AOS_*`, the names of a Claude Code session, `CLAUDE_CODE_DISABLE_CRON`, `CLAUDE_CODE_PLUGIN_DIRS`;
- the name decides what programs load or run: `LD_*`, `DYLD_*`, `BASH_FUNC_*`, `PATH`, `SHELL`, `IFS`, `ENV`, `BASH_ENV`, `SHELLOPTS`, `BASHOPTS`, `ZDOTDIR`, `NODE_OPTIONS`, `NODE_PATH`, `PYTHONPATH`, `PYTHONHOME`, `PYTHONSTARTUP`, `PERL5LIB`, `PERL5OPT`, `RUBYLIB`, `RUBYOPT`.

The messages never hold a value. A name aos sets or a name that loads programs can still be given to the whole proc, with `kernel exec --env`. A value starting with `~/` or `$` is not expanded: the CLI gets it as written, and each start writes a warning line in X/log.

A line with a refused flag, or with one in the wrong place: eca-llm exits 2, and `eca open` refuses with the same sentence, nothing opened.

`X agent llm` and the `cli:` line of `peek status` print each `--env` value of a line that runs eca-llm as `***`, also one among the CLI's own flags (codex's own, or a line that is refused when it is used); after a value with no `=` (`--env NAME VALUE`), the words up to the next flag too. So when the line is set again, give the values again.

`--env` is not for secrets: the values are kept in the agent's save file and show in process arguments.

## open

The screen's CLI gets the env of the line along with what tmux is handed (see "open" in [main.md](main.md)); a name given there is not unset. The person's settings file is checked before anything is changed or written (what is checked: "The user's own settings are left alone" in aos-spec/agent/eca/claude/impl). The refusals are looked at before `--wait` and the slot too; only a forked agent's recap still to be given is not.

## peek

`peek status` also prints, before `slot:`, each only when it applies:

- `env: NAME NAME`: the names, no values.
- `settings: F, merged under aos's own`.
- `guard: log` or `guard: block`, followed by `; off: <rules>` when rules are switched off, and by `; not attached: <why>` when the guard cannot go into a start of this line.
