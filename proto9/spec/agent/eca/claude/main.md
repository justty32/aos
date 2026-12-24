This file is the main block of the claude extension: being an extension, responsibilities, and the table of who does each job.

# claude: main

← [claude](readme.md)

`ext`, the source folder's meta, and the list in the instance: see aos-spec/base/ext. log: see aos-spec/proc. "Carry on from the instance" and "Starting other procs": see aos-spec/agent. The CLI adapter, the screen, open, "Same conversation", "Three things left alone", "Which agent is an eca", and `X eca ext`: see aos-spec/agent/eca. Below, X is the endpoint of an eca and S is its source; the CLI means Claude Code.

Starting the CLI: each time the CLI adapter runs the CLI, either to answer a round off screen or to open the screen. A round off screen: one CLI run started through the llm while the screen is closed.

## As an extension

### Who can add claude

An eca can carry claude at the eca level (`X eca ext`); there is no other precondition. Carrying it declares that its CLI is Claude Code; nobody checks this. If it is not, the features in this spec may not work, and the agent bears that risk (as in eca's "Which agent is an eca").

An eca on Claude Code: an eca whose llm, as run now (its `$AOS_…` words replaced), is the CLI adapter run with Claude Code. Nobody checks that the program really is Claude Code.

An eca without claude follows eca, not these rules, even if its CLI is Claude Code; compacting too.

### Claude Code ecas carry claude by default

An eca on Claude Code carries claude without listing it in `"ext"`, unless claude was taken off. `X eca ext ls` lists it. Other ecas carry claude only when it is listed.

This is the exception to "Only what is listed is carried" (see "What to write in the source folder" in aos-spec/base/ext). The instance's `"ext"` does not record a claude carried by default: an object can have a domain without a record of it (see "The list is a record" in aos-spec/base/ext).

- Taken off: `X eca ext rm claude`. It is recorded as taken off (`"ext-deleted"` in the eca level's list, aos-spec/base/ext) and stays off across restarts and llm changes.
- `X eca ext add claude` carries it again; from then on it is listed. On an eca carrying it by default and never taking it off, it changes nothing and records nothing (it says claude is carried already).
- Whether it carries claude is worked out when the agent calls its llm, at the call's start: a round off screen, the screen's opening, `X agent compact`. A hook changing a list during that call takes effect at the next one.

### Adding and removing claude

- To carry it from the start, list `claude` in `"ext"` in the source folder's eca-level meta (by default `S/eca/meta.json`). An eca on Claude Code needs no listing (see "Claude Code ecas carry claude by default").
- While running, `X eca ext add claude` and `X eca ext rm claude` add and remove it immediately, taking effect at the next CLI start. Do not reopen an open screen; its CLI keeps the settings it started with.
- On removal, keep `X/eca/claude/`; adding claude again carries on with it.

### Items at the claude level

The claude level uses ext per aos-spec/base/ext: `X eca claude ext ls`, `X eca claude ext add <name>`, `X eca claude ext rm <name>`. The claude-level meta (by default `S/eca/claude/meta.json`) lists what it carries from the start; only listed items are carried, except `compact`, which is carried unless it was taken off (see "compact is on by default" in compact.md).

There are two items: `memory` (see the branch [memory.md](memory.md)) and `compact` (see the branch [compact.md](compact.md)). Adding or removing one takes effect at the next CLI start.

### Where claude's things are

- Requests: only `X eca claude ext …`.
- In the source: `S/eca/claude/meta.json`, `S/eca/claude/skills/` (see the branch [skills.md](skills.md)), `S/eca/claude/hooks.json` (see the branch [hook.md](hook.md)).
- In the instance: `X/eca/claude/`. For `memory/`, see the branch [memory.md](memory.md). Files the adapter writes at CLI start also go here; their names are up to the implementation.

### claude when X stops and starts again

claude stays carried. `X/eca/claude/memory/` and this level's list follow "Carry on from the instance" in aos-spec/agent. Whether the conversation can be continued: see the branch [session.md](session.md).

## Who is in charge of what

### aos declares, the CLI does

For a job handed to the CLI, the agent's side defines what to do: the source S, the instance X, and aos requests. At each CLI start, the adapter uses these to write the settings the CLI needs.

Do not configure it by editing the generated files: the next CLI start overwrites such edits.

### The user's own settings are left alone

The adapter uses only flags and env for this CLI start and files in this agent's instance. It does not write to the user's Claude Code config folder, the project's `.claude/`, or instruction files under cwd.

- The CLI still loads the user's and project's settings. These belong to the user and project; this spec leaves them alone. When both sides set the same thing, Claude Code's rules decide which wins.
- If flags on the llm line specify a settings file, the adapter does not add its own. Features this spec implements through that file may then not work, and the agent bears that risk.
- The line may instead name a settings file to merge under aos's own: aos's wins, the hooks of both run. The CLI does not start on a file that turns aos's hooks off, gives a key aos knows a wrong type, or has env while the guard blocks. What aos cannot check is refused in `block`, else warned of.

### What is handed over stays in the instance

Store anything handed to the CLI under `X/eca/claude/` as plain text files whenever it can be kept in the instance. People and other programs can read it, and it can be carried over when the CLI changes. For content that can only stay on the CLI's side (the conversation), see the branch [session.md](session.md).

### Say so when it cannot be done

When the CLI cannot do a job handed to it (this version lacks the feature, settings disable it, or it is not Claude Code):

- If someone requested it (for example `X agent compact`), return a non-zero exit code and explain in English on stdout.
- If it is part of starting the CLI (for example providing skills or setting the memory location), write one English warning line to `X/log` and start the CLI anyway. If a branch says to block, follow the branch.

Do not treat it as done. Leave failures the adapter cannot detect alone; the agent bears that risk.

### Agents still talk through aos

Agents communicate, send letters, and start other agents through aos as usual: say, ask, letters, the kernel. Other sessions the CLI finds itself, and subagents and agent teams it starts itself, are not aos agents. See the branch [keep.md](keep.md).

## The duty table

### Which duty is done by whom

| Duty | On an eca carrying claude | See |
|---|---|---|
| Notes across rounds | Without `memory`: the agent writes files itself, and the CLI's auto memory is off. With it: the CLI's auto memory, kept in the instance | memory.md |
| Project instructions | The CLI reads them based on cwd; left alone | memory.md |
| system | aos's, appended after the CLI's default | memory.md |
| The agent's tools | aos's, through aos-mcp | skills.md |
| How-to instructions | Skills, from the source | skills.md |
| Blocking and watching the CLI's own tools | The CLI's hooks, from the source | hook.md |
| The agent's events and hooks | aos's; three CLI events also become aos events | hook.md |
| Compacting | By default the CLI compacts (`compact`, on unless taken off). Taken off: per aos-spec/agent/compact | compact.md |
| Same conversation, starting again | aos records which conversation; its content is on the CLI's side | session.md |
| Taking messages while the screen is open | eca-a2a; the inbox is the CLI's session messaging | keep.md |
| Letters between agents | aos letters | keep.md |
| Goals | aos goal | keep.md |
| Timing | aos timer; the CLI's scheduling is off in a round off screen | keep.md |
