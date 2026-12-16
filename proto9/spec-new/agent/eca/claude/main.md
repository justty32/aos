This file is the main block of the claude extension: being an extension, who is in charge of what, and the table of which duty is done by whom.

# claude: main

← [claude](readme.md)

`ext`, the source folder's meta, and the list in the instance: see aos-spec/base/ext. log: see aos-spec/proc. "Carry on from the instance" and "Starting other procs": see aos-spec/agent. The CLI adapter, the screen, open, "Same conversation", "Three things left alone", "Which agent is an eca", and `X eca ext`: see aos-spec/agent/eca. Below, X is the endpoint of an eca and S is its source; the CLI means Claude Code.

Starting the CLI: each time the CLI adapter runs the CLI, both to answer a round off screen and to open the screen. A round off screen: one run of the CLI started through the llm while the screen is closed.

## As an extension

### Who can add claude

An eca can carry claude at the eca level (`X eca ext`); there is no other precondition. Carrying it declares that its CLI is Claude Code; nobody checks that it really is. If it is not, the features in this spec may not work, and the agent bears that risk (as in eca's "Which agent is an eca").

An eca that does not carry claude does not use these rules, even if its CLI is Claude Code; it follows eca.

### Adding and removing claude

- To carry it from the start, list `claude` in `"ext"` in the source folder's eca-level meta (by default `S/eca/meta.json`).
- While running, `X eca ext add claude` and `X eca ext rm claude` add and remove it immediately: it counts from the next start of the CLI. Do not reopen an open screen; the CLI in it stays as it was started.
- On removal, keep `X/eca/claude/`; adding claude again carries on with it.

### Items at the claude level

The claude level connects ext per aos-spec/base/ext: `X eca claude ext ls`, `X eca claude ext add <name>`, `X eca claude ext rm <name>`. What it carries from the start is in the claude-level meta (by default `S/eca/claude/meta.json`); only listed items are carried.

There are two items: `memory` (see the branch [memory.md](memory.md)) and `compact` (see the branch [compact.md](compact.md)). Adding or removing one counts from the next start of the CLI.

### Where claude's things are

- Requests: only `X eca claude ext …`.
- In the source: `S/eca/claude/meta.json`, `S/eca/claude/skills/` (see the branch [skills.md](skills.md)), `S/eca/claude/hooks.json` (see the branch [hook.md](hook.md)).
- In the instance: `X/eca/claude/`. For `memory/`, see the branch [memory.md](memory.md). Files the adapter writes when it starts the CLI also go here; their names are up to the implementation.

### claude when X stops and starts again

It simply stays carried. `X/eca/claude/memory/` and this level's list follow "Carry on from the instance" in aos-spec/agent. Whether the conversation can be continued: see the branch [session.md](session.md).

## Who is in charge of what

### aos declares, the CLI does

For a duty handed to the CLI, what it must do is written on the agent's side: the source S, the instance X, and aos requests. The settings the CLI needs are written by the adapter from these, each time it starts the CLI.

The written files are not where to configure: a person's edit to one is overwritten at the next start of the CLI.

### The user's own settings are left alone

The adapter uses only the flags and env of this start of the CLI, and files in this agent's instance. It does not write the user's Claude Code config folder, nor the project's `.claude/` or instruction files under cwd.

- The CLI still loads the user's own settings and the project's settings: those belong to the user and the project, and this spec leaves them alone. When both sides set the same thing, Claude Code's rules decide which wins.
- If the flags on the llm line carry their own settings file, the adapter does not add its own. What this spec does through the settings file may then not work, and the agent bears that risk.

### What is handed over stays in the instance

Anything handed to the CLI to store goes under `X/eca/claude/` when it can be kept in the instance, as plain text files: people and other programs can read it, and it can go along when the CLI is changed. For what can only be kept on the CLI's side (the content of the conversation), see the branch [session.md](session.md).

### Say so when it cannot be done

When the CLI cannot do a handed-over duty (this version lacks the feature, its settings turned it off, or it is not Claude Code at all):

- If someone called for it (for example `X agent compact`): return a non-zero exit code and explain in English on stdout.
- If it goes along with starting the CLI (for example attaching skills, or setting where memory goes): write one English warning line to `X/log` and start the CLI anyway. Where a branch says to block, follow the branch.

Do not treat it as done. What the adapter cannot detect is left alone, and the agent bears that risk.

### Agents still talk through aos

Agents talk to each other, send letters, and start other agents through aos as before: say, ask, letters, the kernel. Other sessions the CLI finds by itself, and subagents and agent teams it starts by itself, are not aos agents. See the branch [keep.md](keep.md).

## The duty table

### Which duty is done by whom

| Duty | On an eca carrying claude | See |
|---|---|---|
| Notes across rounds | Without `memory`: the agent writes files itself, and the CLI's auto memory is off. With it: the CLI's auto memory, kept in the instance | memory.md |
| Project instructions | The CLI reads them by cwd itself; left alone | memory.md |
| system | aos's, appended after the CLI's default | memory.md |
| The agent's tools | aos's, through aos-mcp | skills.md |
| How-to instructions | Skills, from the source | skills.md |
| Blocking and watching the CLI's own tools | The CLI's hooks, from the source | hook.md |
| The agent's events and hooks | aos's; three CLI events also become aos events | hook.md |
| Compacting | Without `compact`: per aos-spec/agent/compact. With it: the CLI compacts | compact.md |
| Same conversation, starting again | aos records which conversation; its content is on the CLI's side | session.md |
| Taking messages while the screen is open | eca-a2a; the inbox is the CLI's session messaging | keep.md |
| Letters between agents | aos letters | keep.md |
| Goals | aos goal | keep.md |
| Timing | aos timer; the CLI's scheduling is off in a round off screen | keep.md |

## Details

### The user's own settings are left alone

- The user's config folder: the one env `CLAUDE_CONFIG_DIR` names, or `~/.claude` when unset. The login data is in it too; the adapter neither reads nor copies it.
- How the adapter hands over settings: `--settings <a file in the instance>`. For the same key it overrides the user's and the project's settings files; list-type keys (for example hooks) are merged.
- "Carry their own settings file" means the llm line has `--settings`.
